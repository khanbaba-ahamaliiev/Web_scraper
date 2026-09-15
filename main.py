import sys
import asyncio
import argparse
import logging
from crawl import crawl_site_async, PageData
from reports import (
    write_json_report,
    write_markdown_report,
    write_csv_report
)


logger = logging.getLogger(__name__)

def write_report(page_data: dict[str, PageData], report_format: str) -> None:
    if report_format == "json":
        write_json_report(page_data)
    elif report_format == "csv":
        write_csv_report(page_data)
    elif report_format == "md":
        write_markdown_report(page_data)
    else:
        logger.error("Invalid report format: %s", report_format)
        sys.exit(1)


async def main()->None:
    parser = argparse.ArgumentParser(description="Async Web Crawler")
    parser.add_argument("base_url", help="Starting URL to crawl")
    parser.add_argument("--max_concurrency", type=int,default=5, help="Max concurrent requests")
    parser.add_argument("--max_pages", type=int,default=20, help="Max pages to crawl")
    parser.add_argument("--report_format", choices=["json", "csv", "md"], default="json", help="Report format")


    args = parser.parse_args()

    base_url = args.base_url
    max_concurrency = args.max_concurrency
    max_pages = args.max_pages
    report_format = args.report_format

    logger.info("starting async crawl of: %s", base_url)

    page_data = await crawl_site_async(base_url, max_concurrency, max_pages)

    logger.info("Crawling complete. Found %d pages.", len(page_data))

    write_report(page_data, report_format)

    sys.exit(0)

def run() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%H:%M:%S"
    )
    asyncio.run(main())


if __name__ == '__main__':
    run()
