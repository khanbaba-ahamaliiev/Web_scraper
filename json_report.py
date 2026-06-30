import json
from crawl import PageData


def write_json_report(page_data: dict[str, PageData], filename="report.json") ->None:
    if not page_data:
        print("No data to write to JSON")
        return

    pages = sorted(page_data.values(), key=lambda p: p['url'])

    with open(filename, "w", encoding="utf-8") as f:
        json.dump(pages, f, indent=4)

    print(f"Report written to {filename}")


