"""Validate or merge an explicitly provided catalog snapshot without network scraping."""
import argparse
import json
from pathlib import Path
from recommender import CATALOG_PATH, load_catalog


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, help='Additional authorized JSON catalog snapshot')
    parser.add_argument('--output', type=Path, help='Destination for merged catalog (original file is unchanged unless explicitly selected)')
    args = parser.parse_args()
    catalog = load_catalog()
    if args.input:
        additions = load_catalog(args.input)
        by_url = {item['url']: item for item in catalog}
        for item in additions:
            old = by_url.get(item['url'], {})
            by_url[item['url']] = {**item, **{key: value for key, value in old.items() if value not in (None, '', [])}}
        catalog = list(by_url.values())
        if not args.output:
            parser.error('--output is required when importing a snapshot')
    if args.output:
        args.output.write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f'Validated {len(catalog)} catalog entries. Product availability and metadata are not checked online.')


if __name__ == '__main__':
    main()
