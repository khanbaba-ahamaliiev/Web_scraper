import csv
import json
import logging
from crawl import PageData


logger = logging.getLogger(__name__)

def write_json_report(page_data: dict[str, PageData], filename="report.json") ->None:
    if not page_data:
        logger.warning("No data to write to JSON")
        return

    pages = sorted(page_data.values(), key=lambda p: p['url'])

    with open(filename, "w", encoding="utf-8") as f:
        json.dump(pages, f, indent=4)

    logger.info("JSON report written to %s", filename)

def write_csv_report(page_data: dict[str, PageData], filename: str = "report.csv") -> None:
    with open(filename, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["url", "heading", "first_paragraph", "outgoing_links", "image_urls"], extrasaction="ignore")
        writer.writeheader()
        writer.writerows(page_data.values())

def write_markdown_report(page_data: dict[str, PageData], filename: str = "report.md") -> None:
    with open(filename, "w", encoding="utf-8") as f:
        for page in page_data.values():
            f.write(f"## {page['heading'] or 'No heading'}\n\n")
            f.write(f"**URL:** {page['url']}\n\n")

            if page['first_paragraph']:
                f.write(f"{page['first_paragraph']}\n\n")

            links = page['outgoing_links']
            f.write("**Outgoing links:**\n\n")
            if links:
                f.write("".join(f"- {link}\n" for link in links))
            else:
                f.write("— no links\n")
            f.write("\n")

            images = page['image_urls']
            f.write("**Images:**\n\n")
            if images:
                f.write("".join(f"- {img}\n" for img in images))
            else:
                f.write("— no images\n")
            f.write("\n---\n\n")



