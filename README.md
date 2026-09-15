# Web Scraper

An asynchronous web crawler written in Python that collects page headings, first paragraphs, outgoing links, and image URLs from a website, then exports the results to **JSON**, **CSV**, or **Markdown**.

## Features

- **Async crawling** — powered by `aiohttp` and `asyncio` for high-performance concurrent requests
- **robots.txt compliance** — respects crawl rules via `urllib.robotparser`
- **Configurable concurrency** — control the number of parallel requests with `--max_concurrency`
- **Page limit** — stop crawling after a set number of pages with `--max_pages`
- **Domain scoping** — only crawls pages within the same domain as the starting URL
- **Multiple export formats** — JSON, CSV, or Markdown output
- **Structured data** — extracts heading, first paragraph, links, and images per page
- **Smart paragraph extraction** — prioritises `<main>` content before falling back to the full document
- **Unit tested** — 17 tests covering all core extraction and normalisation utilities

## Requirements

- Python >= 3.11
- [`aiohttp`](https://docs.aiohttp.org/) >= 3.9
- [`beautifulsoup4`](https://www.crummy.com/software/BeautifulSoup/) >= 4.12

Dev dependencies (for running tests):
- `pytest` >= 8.0
- `pytest-asyncio` >= 0.23

## Installation

**1. Clone the repository and create a virtual environment:**

```powershell
git clone https://github.com/khanbaba-ahamaliiev/Web_scraper.git
cd Web_scraper

python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**2. Install dependencies:**

```powershell
# From requirements.txt (pinned versions)
pip install -r requirements.txt

# Or install the package directly (resolves versions automatically)
pip install .

# With dev extras (includes pytest)
pip install ".[dev]"
```

## Usage

```
python main.py <base_url> [--max_concurrency N] [--max_pages N] [--report_format {json,csv,md}]
```

### Arguments

| Argument | Default | Description |
|---|---|---|
| `base_url` | *(required)* | Starting URL to crawl (e.g. `https://example.com`) |
| `--max_concurrency` | `5` | Max number of concurrent HTTP requests |
| `--max_pages` | `20` | Max number of pages to crawl |
| `--report_format` | `json` | Output format: `json`, `csv`, or `md` |

### Examples

```powershell
# Crawl with default settings, output to JSON
python main.py https://example.com

# Crawl up to 50 pages with 10 concurrent requests, save as CSV
python main.py https://example.com --max_concurrency 10 --max_pages 50 --report_format csv

# Save as Markdown
python main.py https://example.com --report_format md
```

If installed as a package (`pip install .`), you can also run it as a command:

```powershell
web-scraper https://example.com --max_pages 50 --report_format json
```

## Output

Each crawled page produces a record with the following fields:

| Field | Description |
|---|---|
| `url` | Absolute URL of the page |
| `heading` | Text of the first `<h1>` (falls back to `<h2>`) |
| `first_paragraph` | First non-empty `<p>` (prefers `<main>` content) |
| `outgoing_links` | List of all absolute URLs found in `<a>` tags |
| `image_urls` | List of all absolute `src` values from `<img>` tags |

Output files are written to the working directory:

| Format | File |
|---|---|
| JSON | `report.json` |
| CSV | `report.csv` |
| Markdown | `report.md` |

## Running Tests

Tests use the standard `unittest` module and can also be run with `pytest`:

```powershell
# Using unittest directly
python -m unittest test_crawl.py -v

# Using pytest (requires dev dependencies)
pytest test_crawl.py -v
```

The test suite covers:
- URL normalisation (protocol stripping, trailing slash, case folding)
- Link extraction (absolute and relative URLs)
- Heading extraction (`h1`, `h2` fallback, whitespace stripping)
- Paragraph extraction (`<main>` priority, empty-page edge cases)
- Image extraction (absolute and relative `src`)
- `extract_page_data` integration (full record assembly)

## Project Structure

```
Web_scraper/
├── crawl.py          # AsyncCrawler class and HTML extraction helpers
├── reports.py        # Report writers: JSON, CSV, Markdown
├── main.py           # CLI entry point and argument parsing
├── test_crawl.py     # Unit tests (unittest)
├── pyproject.toml    # Package metadata and dependencies
├── requirements.txt  # Pinned dependency versions
└── robots.txt        # Local robots.txt used during development
```

## License

MIT
