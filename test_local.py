"""
Local test script - simulates the evaluator without needing the deployed service.
Tests schema compliance, catalog-only URLs, and behavior patterns.
"""
import json
import sys
import os

# Add parent dir so we can import main
sys.path.insert(0, os.path.dirname(__file__))

# We need to mock the catalog loading for tests
import main

# Load catalog synchronously for testing
base = main.load_base_catalog()
main.CATALOG = base
main.VALID_URLS = {item["url"] for item in base}
main.VALID_URLS.update(item["url"].rstrip("/") for item in base)
main.CATALOG_BY_NAME = {item["name"].lower(): item for item in base}
main.CATALOG_TEXT = main.build_catalog_text(base)

print(f"Test catalog loaded: {len(main.CATALOG)} items")
print(f"System prompt length: {len(main.get_system_prompt())} chars")

# Test validate_recommendations
test_recs = [
    {"name": "OPQ32r", "url": "https://www.shl.com/products/product-catalog/view/opq32r/", "test_type": "P"},
    {"name": "FAKE", "url": "https://www.shl.com/FAKE", "test_type": "K"},
    {"name": "Java 8 (New)", "url": "https://www.shl.com/products/product-catalog/view/java-8-new/", "test_type": "K"},
]
valid = main.validate_recommendations(test_recs)
print(f"\nValidation test: {len(valid)}/3 recs are valid (expect 2)")
for r in valid:
    print(f"  ✓ {r.name} | {r.url}")

# Test parse_response
test_json = '{"reply": "Hello", "recommendations": [], "end_of_conversation": false}'
parsed = main.parse_response(test_json)
assert parsed["reply"] == "Hello"
assert parsed["recommendations"] == []
print("\n✅ parse_response: OK")

# Test with malformed JSON
test_bad = 'Some text before {"reply": "test", "recommendations": [], "end_of_conversation": false} after'
parsed2 = main.parse_response(test_bad)
assert parsed2["reply"] == "test"
print("✅ parse_response fallback: OK")

print("\n✅ All local tests passed!")
print("\nTo test the API, set ANTHROPIC_API_KEY and run:")
print("  uvicorn main:app --reload --port 8000")
print("  curl http://localhost:8000/health")
print('  curl -X POST http://localhost:8000/chat -H "Content-Type: application/json" \\')
print('    -d \'{"messages": [{"role": "user", "content": "I need an assessment"}]}\'')
