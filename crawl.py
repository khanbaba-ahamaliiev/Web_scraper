from urllib.parse import urlparse, urljoin
from bs4 import BeautifulSoup, Tag
from typing import TypedDict
import asyncio
import aiohttp


class PageData(TypedDict):
    url: str
    heading: str
    first_paragraph: str
    outgoing_links: list[str]
    image_urls: list[str]


def normalize_url(url: str) -> str:
    parsed_url = urlparse(url)
    full_path = f"{parsed_url.netloc}{parsed_url.path}".rstrip("/")
    return full_path.lower()


def get_heading_from_html(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    h_tag = soup.find('h1') or soup.find('h2')

    return h_tag.get_text(strip=True) if isinstance(h_tag, Tag) else ""


def get_first_paragraph_from_html(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    main_tag = soup.find('main')

    if isinstance(main_tag, Tag):
        p_tag = main_tag.find('p')
    else:
        p_tag = None

    if not p_tag:
        p_tag = soup.find('p')

    return p_tag.get_text(strip=True) if isinstance(p_tag, Tag) else ""


def get_urls_from_html(html: str, base_url: str) -> list[str]:
    soup = BeautifulSoup(html, "html.parser")
    urls = []

    for a_tag in soup.findAll('a'):
        href = a_tag.get('href')
        if href is not None:
            absolute_url = urljoin(base_url, href)
            urls.append(absolute_url)

    return urls


def get_images_from_html(html: str, base_url: str) -> list[str]:
    soup = BeautifulSoup(html, "html.parser")
    images = []

    for img_tag in soup.findAll('img'):
        src = img_tag.get('src')
        if src is not None:
            absolute_url = urljoin(base_url, src)
            images.append(absolute_url)

    return images


def extract_page_data(html: str, page_url: str) -> PageData:

    return {
        'url': page_url,
        'heading': get_heading_from_html(html),
        'first_paragraph': get_first_paragraph_from_html(html),
        'outgoing_links': get_urls_from_html(html, page_url),
        'image_urls': get_images_from_html(html, page_url)
    }




class AsyncCrawler:
    def __init__(self, base_url: str, max_concurrency: int, max_pages:int) -> None:
        self._base_url = base_url
        self._max_concurrency: int = max_concurrency
        self._max_pages: int = max_pages

        self._base_domain = urlparse(base_url).netloc
        self._page_data: dict [str, PageData] = {}
        self._lock = asyncio.Lock()
        self._semaphore = asyncio.Semaphore(self._max_concurrency)
        self._session: aiohttp.ClientSession | None = None
        self._should_stop = False
        self._all_tasks: set[asyncio.Task[None]] = set()

    async def __aenter__(self):
        self._session = aiohttp.ClientSession()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self._session.close()

    async def add_page_visit(self, normalized_url: str) -> bool:
        async with self._lock:
            if self._should_stop:
                return False
            if normalized_url in self._page_data:
                return False

            if len(self._page_data) >= self._max_pages:
                self._should_stop = True
                print("Reached maximum number of pages to crawl.")
                for task in self._all_tasks:
                    if not task.done():
                        task.cancel()
                return False
            return True

    async def get_html(self, url: str) -> str | None:
        try:
            assert self._session is not None
            async with self._session.get(url) as response:

                if response.status >= 400:
                    print(f"Error: HTTP {response.status} for {url}")
                    return None

                content_type = response.headers.get("content-type", "")

                if "text/html" not in content_type:
                    print(f"Error: Non-HTML content {content_type} for {url}")
                    return None

                return await response.text()
        except Exception as e:
            print(f"Error fetching {url}: {e}")
            return None


    async def crawl_page(self, current_url: str) -> None:
        if self._should_stop:
            return

        current_url_obj = urlparse(current_url)
        if current_url_obj.netloc != self._base_domain:
            return

        normalized_url = normalize_url(current_url)

        is_new = await self.add_page_visit(normalized_url)
        if not is_new:
            return

        async with self._semaphore:
            print(
                f"Crawling {current_url} (Active: {self._max_concurrency - self._semaphore._value})"
            )

            html = await self.get_html(current_url)
            if html is None:
                async with self._lock:
                    self._page_data.pop(normalized_url, None)
                return

            page_info = extract_page_data(html, current_url)
            self._page_data[normalized_url] = page_info

            next_urls = get_urls_from_html(html, self._base_url)

        if self._should_stop:
            return

        tasks: list[asyncio.Task] = []
        for next_url in next_urls:
            task = asyncio.create_task(self.crawl_page(next_url))
            tasks.append(task)
            self._all_tasks.add(task)

        if tasks:
            try:
                await asyncio.gather(*tasks, return_exceptions=True)
            finally:
                for task in tasks:
                    self._all_tasks.discard(task)

    async def crawl(self) -> dict[str,PageData]:
        await self.crawl_page(self._base_url)
        return self._page_data

async def crawl_site_async(
        base_url: str,
        max_concurrency: int,
        max_pages: int
) -> dict[str, PageData]:
    async with AsyncCrawler(base_url, max_concurrency, max_pages) as crawler:
        return await crawler.crawl()
