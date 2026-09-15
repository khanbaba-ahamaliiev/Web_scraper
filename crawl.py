from urllib.parse import urlparse, urljoin
from bs4 import BeautifulSoup, Tag
from typing import TypedDict
from urllib.robotparser import RobotFileParser
import logging
import asyncio
import aiohttp


class PageData(TypedDict):
    url: str
    heading: str
    first_paragraph: str
    outgoing_links: list[str]
    image_urls: list[str]


logger = logging.getLogger(__name__)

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

    candidates = main_tag.find_all('p') if isinstance(main_tag, Tag) else []
    if not candidates:
        candidates = soup.find_all('p')

    for p_tag in candidates:
        if isinstance(p_tag, Tag):
            text = p_tag.get_text(strip=True)
            if text:
                return text

    return ""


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
    USER_AGENT = (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )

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
        self._robot_parser = RobotFileParser()

    async def __aenter__(self):
        timeout = aiohttp.ClientTimeout(total=10)

        headers = {"User-Agent": self.USER_AGENT}

        self._session = aiohttp.ClientSession(timeout=timeout, headers=headers)

        await self._load_robots()

        return self

    async def _load_robots(self) -> None:
        parsed = urlparse(self._base_url)
        robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
        self._robot_parser.set_url(robots_url)
        try:
            async with self._session.get(robots_url) as resp:
                text = await resp.text()
            self._robot_parser.parse(text.splitlines())
            logger.info("Loaded robots.txt from %s", robots_url)
        except Exception as e:
            logger.warning("Could not load robots.txt: %s", e)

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
                logger.info("Reached maximum number of pages to crawl.")
                for task in self._all_tasks:
                    if not task.done():
                        task.cancel()
                return False
            return True

    async def get_html(self, url: str) -> str | None:
        try:
            if self._session is None:
                raise RuntimeError("Session not initialized")

            async with self._session.get(url) as response:
                if response.status >= 400:
                    logger.warning("HTTP %s for %s", response.status, url)
                    return None

                content_type = response.headers.get("content-type", "")

                if "text/html" not in content_type:
                    logger.warning("Non-HTML content: %s for %s", content_type, url)
                    return None

                return await response.text()
        except Exception as e:
            logger.error("Error fetching %s: %s", url, e, exc_info=True)
            return None


    async def crawl_page(self, current_url: str) -> None:
        if self._should_stop:
            return

        current_url_obj = urlparse(current_url)
        if current_url_obj.netloc != self._base_domain:
            return

        if not self._robot_parser.can_fetch(self.USER_AGENT, current_url):
            logger.info("Blocked by robots.txt: %s", current_url)
            return


        normalized_url = normalize_url(current_url)

        is_new = await self.add_page_visit(normalized_url)
        if not is_new:
            return

        async with self._semaphore:
            logger.debug(
                "Crawling %s (Active: %d)",
                current_url,
                self._max_concurrency - len(self._all_tasks),
            )

            html = await self.get_html(current_url)
            if html is None:
                async with self._lock:
                    self._page_data.pop(normalized_url, None)
                return

            page_info = extract_page_data(html, current_url)
            async with self._lock:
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
