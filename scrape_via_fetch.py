"""
This script documents what we scraped from web_fetch calls.
The actual catalog is embedded directly in catalog.json.
We captured pages via the Claude web_fetch tool since direct HTTP 
requests get 403 from shl.com.
"""
print("Catalog is already in catalog.json")
print("To extend: run web_fetch on each page and parse the markdown table")
