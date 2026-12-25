"""FastAPI entry point for the independent assessment-catalog advisor."""
import json
import logging
import os
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, field_validator

from recommender import TYPES, build_context, load_catalog, norm, recommendation, respond

ROOT = Path(__file__).resolve().parent
CATALOG = load_catalog()
MAX_TURNS = 8
logger = logging.getLogger(__name__)
app = FastAPI(title='Assessment Advisor', version='2.0.0', description='Independent, catalog-grounded assessment discovery. No candidate scoring.')
app.mount('/assets', StaticFiles(directory=ROOT / 'assets'), name='assets')


@app.middleware('http')
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['Referrer-Policy'] = 'no-referrer'
    response.headers['X-Frame-Options'] = 'DENY'
    if request.url.path not in ('/docs', '/redoc'):
        response.headers['Content-Security-Policy'] = "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
    if request.url.path == '/chat':
        response.headers['Cache-Control'] = 'no-store'
    return response


class Message(BaseModel):
    model_config = ConfigDict(extra='forbid')
    role: Literal['user', 'assistant']
    content: str = Field(min_length=1, max_length=4000)

    @field_validator('content')
    @classmethod
    def clean(cls, value):
        value = value.strip()
        if not value:
            raise ValueError('Message cannot be blank')
        return value


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    messages: list[Message] = Field(max_length=MAX_TURNS * 2)


class Recommendation(BaseModel):
    name: str
    url: str
    test_type: str
    description: str = ''
    remote_testing: bool | None = None
    adaptive_irt: bool | None = None
    job_levels: list[str] = Field(default_factory=list)
    reason: str = ''


class ChatResponse(BaseModel):
    reply: str
    recommendations: list[Recommendation]
    end_of_conversation: bool
    mode: Literal['catalog', 'claude'] = 'catalog'


def claude_configured():
    return bool(os.getenv('ENABLE_CLAUDE') == '1' and os.getenv('ANTHROPIC_API_KEY') and os.getenv('ANTHROPIC_MODEL'))


def claude_rerank(recs, ctx):
    """Optional bounded reranking; send structured role tags, never free-text messages."""
    import anthropic
    client = anthropic.Anthropic(api_key=os.environ['ANTHROPIC_API_KEY'], timeout=8.0, max_retries=0)
    data = {'job_families': sorted(ctx.families), 'skills': sorted(ctx.skills), 'job_level': ctx.level,
            'assessment_types': sorted(ctx.include), 'options': [{'name': r['name'], 'test_type': r['test_type'], 'reason': r['reason']} for r in recs]}
    message = client.messages.create(model=os.environ['ANTHROPIC_MODEL'], max_tokens=350,
        system='Order the provided assessment options by relevance to the supplied role tags. Return ONLY a JSON array containing every supplied exact name once. Do not add or remove any options. Do not evaluate applicants.',
        messages=[{'role': 'user', 'content': json.dumps(data)}])
    raw = ''.join(block.text for block in message.content if getattr(block, 'type', None) == 'text')
    names = json.loads(raw)
    by_name = {r['name']: r for r in recs}
    if not isinstance(names, list) or not all(isinstance(name, str) for name in names) or len(names) != len(recs) or set(names) != set(by_name):
        raise ValueError('Provider did not return a valid catalog permutation')
    return [by_name[name] for name in names]


def apply_optional_rerank(result, turns):
    # Only rerank a locally grounded shortlist, not comparisons or clarifications.
    if not claude_configured() or len(result['recommendations']) < 2 or not result['reply'].startswith(('Suggested shortlist', 'Updated shortlist')):
        return result
    try:
        return {**result, 'recommendations': claude_rerank(result['recommendations'], build_context(turns, CATALOG)), 'mode': 'claude'}
    except Exception:
        # Avoid leaking API keys, provider error bodies, or request contents.
        logger.warning('Optional assessment reranking unavailable; using local catalog order.')
        return result


@app.get('/')
def root():
    return FileResponse(ROOT / 'index.html')


@app.get('/health')
def health():
    return {'status': 'ok', 'catalog_count': len(CATALOG), 'mode': 'catalog', 'claude_configured': claude_configured()}


@app.get('/catalog/count')
def catalog_count():
    return {'count': len(CATALOG)}


@app.get('/catalog')
def catalog(q: str = Query('', max_length=120), test_type: str | None = Query(None, max_length=1),
            remote: bool = False, limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0)):
    if test_type and test_type not in TYPES:
        raise HTTPException(422, 'Unknown assessment type')
    query = norm(q)
    tokens = query.split()
    results = []
    for item in CATALOG:
        if test_type and test_type not in item['test_type'].split():
            continue
        if remote and item.get('remote_testing') is not True:
            continue
        name = norm(item['name'])
        searchable = norm(' '.join([item['name'], item.get('description', ''), *item.get('job_families', []), *item.get('job_levels', [])]))
        if any(token not in searchable for token in tokens):
            continue
        score = 2 * bool(query and query in name) + sum(token in name for token in tokens)
        results.append((score, item))
    results.sort(key=lambda entry: (-entry[0], entry[1]['name'].casefold()))
    return {'total': len(results), 'offset': offset, 'limit': limit,
            'items': [recommendation(item) for _, item in results[offset:offset+limit]]}


@app.post('/chat', response_model=ChatResponse)
def chat(request: ChatRequest):
    messages = request.messages
    if not messages:
        return ChatResponse(reply='What job role or skills do you want to assess?', recommendations=[], end_of_conversation=False)
    if messages[0].role != 'user' or messages[-1].role != 'user':
        raise HTTPException(422, 'The conversation must begin and end with a user message.')
    turns = [message.content for message in messages if message.role == 'user']
    if len(turns) > MAX_TURNS:
        raise HTTPException(422, 'Conversation limit reached. Start a new conversation.')
    result = apply_optional_rerank(respond(turns, CATALOG), turns)
    if len(turns) == MAX_TURNS:
        result['end_of_conversation'] = True
        result['reply'] += '\n\nConversation limit reached. Start a new conversation for additional queries.'
    return result
