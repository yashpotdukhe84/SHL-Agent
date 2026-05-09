"""
Runtime catalog scraper for SHL product catalog.
Fetches all Individual Test Solutions from shl.com and merges with base catalog.
"""
import re
import json
import asyncio
import httpx
from pathlib import Path

BASE_CATALOG = Path(__file__).parent / "catalog.json"

async def fetch_page(client: httpx.AsyncClient, start: int) -> list[dict]:
    """Fetch one page of individual test solutions."""
    url = f"https://www.shl.com/products/product-catalog/?start={start}&type=1"
    try:
        resp = await client.get(url, timeout=15.0)
        if resp.status_code != 200:
            return []
        text = resp.text
        # Parse table rows matching individual test solutions
        pattern = r'\[([^\]]+)\]\((https://www\.shl\.com/products/product-catalog/view/[^"]+?)\)[^|]*\|[^\|]*\|[^\|]*\|\s*([A-Z\s]+?)\s*\|'
        items = []
        for m in re.finditer(pattern, text):
            name = m.group(1).strip()
            url = m.group(2).strip().rstrip('/')  + '/'
            test_type = m.group(3).strip()
            if name and url and test_type:
                items.append({"name": name, "url": url, "test_type": test_type})
        return items
    except Exception as e:
        print(f"  Error fetching page {start}: {e}")
        return []


async def scrape_catalog() -> list[dict]:
    """Scrape all 32 pages of individual test solutions."""
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.5",
        "Accept-Encoding": "gzip, deflate, br",
        "Referer": "https://www.shl.com/products/",
    }
    all_items = []
    seen_urls = set()
    
    async with httpx.AsyncClient(headers=headers, follow_redirects=True) as client:
        # Fetch all 32 pages (384 items max, 12/page)
        tasks = [fetch_page(client, i * 12) for i in range(33)]
        results = await asyncio.gather(*tasks)
        for items in results:
            for item in items:
                if item['url'] not in seen_urls:
                    seen_urls.add(item['url'])
                    all_items.append(item)
    
    return all_items


def load_catalog() -> list[dict]:
    """Load catalog from file."""
    with open(BASE_CATALOG) as f:
        return json.load(f)


def merge_catalog(base: list[dict], scraped: list[dict]) -> list[dict]:
    """Merge scraped items into base, preserving descriptions."""
    base_by_url = {item['url']: item for item in base}
    for item in scraped:
        if item['url'] not in base_by_url:
            base_by_url[item['url']] = item
        else:
            # Update test_type if we have better info from scrape
            if item['test_type'] and not base_by_url[item['url']].get('test_type'):
                base_by_url[item['url']]['test_type'] = item['test_type']
    return list(base_by_url.values())


async def get_full_catalog() -> list[dict]:
    """Get catalog: try live scrape, fallback to base file."""
    base = load_catalog()
    try:
        print("Attempting live catalog scrape...")
        scraped = await asyncio.wait_for(scrape_catalog(), timeout=25.0)
        if scraped:
            print(f"Scraped {len(scraped)} items from live catalog")
            merged = merge_catalog(base, scraped)
            print(f"Merged catalog: {len(merged)} items")
            return merged
    except Exception as e:
        print(f"Live scrape failed ({e}), using base catalog")
    return base


if __name__ == "__main__":
    catalog = asyncio.run(get_full_catalog())
    print(f"Final catalog: {len(catalog)} items")
    # Save for inspection
    with open("/tmp/catalog_test.json", "w") as f:
        json.dump(catalog, f, indent=2)
