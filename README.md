# SHL Assessment Agent — Deployment Guide

## Quick Deploy (Render.com — Free)

1. Push this folder to a GitHub repo
2. Go to https://render.com → New Web Service → Connect repo
3. Settings:
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `uvicorn main:app --host 0.0.0.0 --port $PORT`
   - **Environment Variable**: `ANTHROPIC_API_KEY` = your key
4. Deploy → your URL will be `https://your-app.onrender.com`

## Quick Deploy (Railway.app)

```bash
railway login
railway init
railway add
railway up
railway variables set ANTHROPIC_API_KEY=sk-ant-...
```

## Local Development

```bash
cd shl_agent
pip install -r requirements.txt
export ANTHROPIC_API_KEY=sk-ant-...
uvicorn main:app --reload --port 8000
```

## Test Endpoints

```bash
# Health check
curl http://localhost:8000/health

# Vague query (should clarify, no recommendations)
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"messages": [{"role": "user", "content": "I need an assessment"}]}'

# Specific role (should recommend)
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"messages": [
    {"role": "user", "content": "Hiring a mid-level Java developer who works with stakeholders"}
  ]}'

# Multi-turn with refinement
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"messages": [
    {"role": "user", "content": "Hiring a Java developer"},
    {"role": "assistant", "content": "{\"reply\": \"What level?\", \"recommendations\": [], \"end_of_conversation\": false}"},
    {"role": "user", "content": "Mid-level, 4 years experience. Please add a personality test."}
  ]}'
```

## API Schema

### POST /chat
```json
{
  "messages": [
    {"role": "user", "content": "..."},
    {"role": "assistant", "content": "..."}
  ]
}
```

### Response
```json
{
  "reply": "Here are 5 assessments for a mid-level Java developer...",
  "recommendations": [
    {"name": "Java 8 (New)", "url": "https://www.shl.com/products/product-catalog/view/java-8-new/", "test_type": "K"},
    {"name": "OPQ32r", "url": "https://www.shl.com/products/product-catalog/view/opq32r/", "test_type": "P"}
  ],
  "end_of_conversation": false
}
```
