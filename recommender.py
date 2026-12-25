"""Offline, catalog-grounded assessment discovery (no applicant scoring)."""
from dataclasses import dataclass, field
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

CATALOG_PATH = Path(__file__).with_name('catalog.json')
TYPES = {'A': 'Ability / aptitude', 'B': 'Situational judgement', 'C': 'Competencies',
         'D': 'Development / 360', 'E': 'Exercises', 'K': 'Knowledge / skills',
         'P': 'Personality / motivation', 'S': 'Simulation'}


def norm(value):
    return ' '.join(str(value).lower().replace('–', '-').replace('’', "'").split())


def has(text, term):
    return bool(re.search(r'(?<![\w])' + re.escape(norm(term)) + r'(?![\w])', text))


def any_of(text, terms):
    return any(has(text, term) for term in terms)


def item_types(item):
    return set(item['test_type'].split())


def load_catalog(path=CATALOG_PATH):
    raw = json.loads(Path(path).read_text(encoding='utf-8'))
    if not isinstance(raw, list) or not raw:
        raise ValueError('Catalog must be a nonempty list')
    items, seen = [], set()
    for item in raw:
        if not isinstance(item, dict):
            raise ValueError('Invalid catalog entry')
        name, url, types = item.get('name'), item.get('url'), item.get('test_type')
        if not all(isinstance(x, str) and x.strip() for x in (name, url, types)):
            raise ValueError('Missing name, URL or test type')
        parts = urlsplit(url)
        if (parts.scheme != 'https' or parts.netloc != 'www.shl.com' or
                not re.fullmatch(r'/products/product-catalog/view/[a-zA-Z0-9_-]+/?', parts.path) or
                parts.query or parts.fragment or not set(types.split()) <= TYPES.keys()):
            raise ValueError(f'Invalid catalog metadata: {name}')
        for field_name in ('job_levels', 'job_families'):
            values = item.get(field_name, [])
            if not isinstance(values, list) or not all(isinstance(v, str) for v in values):
                raise ValueError(f'Invalid {field_name}: {name}')
        if 'description' in item and not isinstance(item['description'], str):
            raise ValueError(f'Invalid description: {name}')
        for field_name in ('remote_testing', 'adaptive_irt'):
            if field_name in item and item[field_name] is not None and not isinstance(item[field_name], bool):
                raise ValueError(f'Invalid {field_name}: {name}')
        key = url.rstrip('/')
        if key in seen:
            continue
        seen.add(key)
        items.append({**item, 'name': name.strip(), 'url': key + '/',
                      'test_type': ' '.join(dict.fromkeys(types.split()))})
    return items


SKILLS = {
    'java': ('java', 'java 8', 'java 17', 'java 21'), 'python': ('python',),
    'javascript': ('javascript', 'js', 'typescript'), 'sql': ('sql', 'mysql', 'postgresql', 'database'),
    'c++': ('c++', 'cpp'), 'c#': ('c#', 'csharp'), '.net': ('.net', 'dotnet', 'asp.net'),
    'spring framework': ('spring boot', 'spring framework', 'spring'),
    'react': ('react', 'reactjs', 'react.js', 'react native'), 'angular': ('angular', 'angularjs'),
    'node.js': ('node.js', 'nodejs', 'node js'), 'html/css': ('html', 'css', 'html/css'),
    'php': ('php',), 'ruby': ('ruby',), 'swift': ('swift', 'ios'), 'kotlin': ('kotlin',),
    'go': ('golang', 'go language'), 'scala': ('scala',), 'r': ('r programming', 'r language'),
    'aws': ('aws', 'amazon web services'), 'azure': ('azure',), 'docker': ('docker',),
    'kubernetes': ('kubernetes', 'k8s'), 'git': ('git', 'github'), 'linux': ('linux',),
    'machine learning': ('machine learning', 'ml'), 'data science': ('data science', 'data scientist'),
    'cybersecurity': ('cybersecurity', 'cyber security', 'security engineer'),
    'selenium': ('selenium',), 'agile': ('agile', 'scrum'), 'jira': ('jira',),
    'excel': ('excel', 'spreadsheets'), 'word': ('microsoft word',),
    'powerpoint': ('powerpoint',), 'outlook': ('outlook',), 'salesforce': ('salesforce',),
    'accounts payable': ('accounts payable',), 'accounts receivable': ('accounts receivable',),
    'data entry': ('data entry',), 'typing': ('typing',), 'english': ('english',),
    'android': ('android',), 'apache hadoop': ('hadoop',), 'adobe photoshop': ('photoshop',),
    'adobe experience manager': ('adobe experience manager', 'aem'),
}

ROLES = {
    'Information Technology': ('developer', 'programmer', 'software engineer', 'software development',
        'backend', 'front-end', 'frontend', 'full stack', 'full-stack', 'data scientist', 'data analyst',
        'data engineer', 'devops', 'cloud engineer', 'security engineer', 'technical role', 'software tester',
        'qa engineer', 'it specialist', 'machine learning engineer'),
    'Sales': ('sales manager', 'sales representative', 'sales rep', 'sales executive', 'salesperson', 'sales role', 'sales'),
    'Customer Service': ('customer service', 'customer support', 'customer care', 'support agent'),
    'Contact Center': ('contact center', 'contact centre', 'call center', 'call centre'),
    'Clerical': ('clerical', 'administrative assistant', 'office assistant', 'data entry', 'receptionist', 'administrator'),
    'Business': ('manager', 'management', 'accountant', 'accounting', 'finance', 'business analyst',
        'financial analyst', 'graduate', 'supervisor', 'human resources', 'project manager', 'team lead'),
    'Manufacturing': ('manufacturing', 'mechanical engineer', 'production operator', 'factory', 'technician'),
}
LEVELS = {
    'Graduate': ('graduate', 'campus', 'fresher', 'intern', 'internship'),
    'Entry-Level': ('entry-level', 'entry level', 'junior', 'beginner'),
    'Mid-Professional': ('mid-level', 'mid level', 'mid-career', 'mid career', 'mid professional', 'intermediate'),
    'Professional Individual Contributor': ('senior', 'experienced', 'lead developer'),
    'Manager': ('manager', 'management'), 'Supervisor': ('supervisor', 'team lead'),
    'Director': ('director',), 'Executive': ('executive leadership', 'chief executive'),
}
TYPE_TERMS = {
    'K': ('knowledge', 'knowledge test', 'technical knowledge', 'skills test'),
    'S': ('simulation', 'simulations', 'practical', 'hands-on', 'coding test'),
    'A': ('ability', 'aptitude', 'reasoning', 'cognitive', 'numerical', 'verbal'),
    'P': ('personality', 'motivation', 'motivational', 'opq', 'opq32r', 'mq'),
    'B': ('situational judgement', 'situational judgment', 'sjt'),
    'C': ('competencies', 'competency'), 'D': ('development', '360'), 'E': ('exercises',),
}
ROLE_TARGETS = {
    'Information Technology': ('technology professional',),
    'Sales': ('sales representative',),
    'Customer Service': ('customer service situational', 'customer contact simulation', 'workplace english'),
    'Contact Center': ('contact center phone', 'customer contact simulation', 'workplace english', 'typing test'),
    'Clerical': ('data entry', 'typing test', 'checking (cs4)', 'basic excel'),
    'Business': ('management and graduate', 'critical reasoning', 'core supervisory'),
    'Manufacturing': ('mechanical comprehension', 'core supervisory'),
}


def named_items(text, catalog):
    found = []
    aliases = {'OPQ32r': ('opq', 'opq32r'), 'Motivational Questionnaire (MQ)': ('mq', 'motivational questionnaire'),
               'Verify G+': ('verify g+',), 'Customer Contact Simulation (CCS)': ('ccs',),
               'Management and Graduate Item Bank (MGIB)': ('mgib',), 'Critical Reasoning Test Battery (CRTB)': ('crtb',)}
    for item in catalog:
        name = item['name']
        clean = re.sub(r'\s*\(new\)$', '', name, flags=re.I)
        # Short skill names (Java, SQL, etc.) belong to skill matching, not explicit item commands.
        options = [name, *aliases.get(name, ())]
        if clean != name and len(clean.split()) > 1:
            options.append(clean)
        if any_of(text, options):
            found.append(item)
    return found


@dataclass
class Context:
    families: set = field(default_factory=set)
    skills: set = field(default_factory=set)
    level: str = ''
    include: set = field(default_factory=set)
    exclude: set = field(default_factory=set)
    excluded_urls: set = field(default_factory=set)
    exact_urls: set = field(default_factory=set)
    only: set = field(default_factory=set)
    remote: bool = False
    limit: int = 5
    duration: bool = False
    focus: set = field(default_factory=set)


def build_context(turns, catalog):
    ctx = Context()
    for original in turns:
        text = norm(original)
        if re.search(r'\b(new role|different role|start over|instead hiring|now hiring)\b', text):
            ctx = Context()
        families = {f for f, words in ROLES.items() if any_of(text, words)}
        if 'Information Technology' in families and 'Business' in families and not any_of(text, ('business analyst', 'project manager', 'finance', 'accountant')):
            families.discard('Business')
        if 'Sales' in families:
            families.discard('Business')
        if families and ctx.families and not families & ctx.families and re.search(r'\b(instead|switch to|change to|now)\b', text):
            ctx = Context()
        ctx.families.update(families)
        segments = re.split(r'\b(?:but|and|also|then|except)\b|[;,.](?=\s)', text)
        for segment in segments:
            negative = bool(re.search(r'\b(?:remove|exclude|without|no|not|don\'t include|skip)\b', segment))
            only = bool(re.search(r'\bonly\b', segment))
            types = {code for code, terms in TYPE_TERMS.items() if any_of(segment, terms)}
            skills = {skill for skill, terms in SKILLS.items() if any_of(segment, terms)}
            exact = {item['url'] for item in named_items(segment, catalog)}
            if negative:
                ctx.exclude.update(types)
                ctx.include.difference_update(types)
                ctx.only.difference_update(types)
                if not exact:
                    ctx.skills.difference_update(skills)
                ctx.exact_urls.difference_update(exact)
                ctx.excluded_urls.update(exact)
                if skills and not exact:
                    ctx.excluded_urls.update(item['url'] for item in catalog if any_of(norm(item['name']), skills))
            else:
                ctx.skills.update(skills)
                for item in catalog:
                    if skills and any_of(norm(item['name']), skills):
                        ctx.excluded_urls.discard(item['url'])
                ctx.exact_urls.update(exact)
                ctx.excluded_urls.difference_update(exact)
                ctx.include.update(types)
                ctx.exclude.difference_update(types)
                if only and types:
                    ctx.only = set(types)
                elif re.search(r'\b(add|include|also)\b', segment):
                    if ctx.only:
                        ctx.only.update(types)
        if ctx.skills and not ctx.families:
            business = {'excel', 'word', 'powerpoint', 'outlook', 'accounts payable', 'accounts receivable', 'data entry', 'typing', 'english', 'salesforce'}
            ctx.families.add('Business' if ctx.skills <= business else 'Information Technology')
        for level, terms in LEVELS.items():
            if any_of(text, terms):
                ctx.level = level
                break
        if re.search(r'\b(?:[3-5]|three|four|five)\s*(?:\+\s*)?(?:years?|yrs?)\b', text):
            ctx.level = 'Mid-Professional'
        if re.search(r'\b(?:remote|online)\b', text):
            ctx.remote = not bool(re.search(r'\b(?:no|not|without)\s+(?:remote|online)\b', text))
        if re.search(r'\b(?:minutes?|mins?|hours?|duration|time limit)\b', text):
            ctx.duration = True
        cap = re.search(r'\b(?:top|only|maximum|max|up to|give me|show|limit to)\s+(\d{1,2})\b|\b(\d{1,2})\s+(?:assessments|tests)\b', text)
        if cap:
            ctx.limit = min(10, max(1, int(cap.group(1) or cap.group(2))))
        for token, terms in {'numerical': ('numerical', 'quantitative', 'math', 'finance'), 'verbal': ('verbal', 'communication', 'stakeholders'), 'deductive': ('logical', 'logic', 'deductive'), 'inductive': ('inductive', 'pattern'), 'personality': ('personality', 'opq'), 'motivation': ('motivation', 'motivational')}.items():
            if any_of(text, terms):
                ctx.focus.add(token)
    return ctx


def recommendation(item, reason='From the saved catalog'):
    return {'name': item['name'], 'url': item['url'], 'test_type': item['test_type'],
            'description': item.get('description') or '', 'remote_testing': item.get('remote_testing'),
            'adaptive_irt': item.get('adaptive_irt'), 'job_levels': item.get('job_levels') or [],
            'reason': reason}


def rank(ctx, catalog):
    scored = []
    targets = {word for fam in ctx.families for word in ROLE_TARGETS.get(fam, ())}
    if ctx.level == 'Graduate':
        targets.update(('graduate 8.0', 'management and graduate'))
    if ctx.level in {'Manager', 'Supervisor'}:
        targets.update(('core supervisory', 'management and graduate'))
    for item in catalog:
        types = item_types(item)
        if item['url'] in ctx.excluded_urls or types & ctx.exclude:
            continue
        if ctx.only and not types <= ctx.only:
            continue
        if ctx.remote and item.get('remote_testing') is not True:
            continue
        name = norm(item['name'])
        direct = {skill for skill in ctx.skills if has(name, skill)}
        if 'aws' in ctx.skills and any_of(name, ('aws', 'amazon web services')):
            direct.add('aws')
        exact = item['url'] in ctx.exact_urls
        family = bool(ctx.families & set(item.get('job_families', [])))
        targeted = any_of(name, targets)
        focus = bool(ctx.focus & set(name.split()))
        requested = bool(types & ctx.include)
        general = 'A' in types and name.startswith('verify')
        # No unrelated technical tests or arbitrary personality recommendations.
        if not (exact or direct or targeted or (family and requested and not types & {'K', 'S'}) or (general and ctx.families) or (requested and not ctx.families and not types & {'K', 'S'})):
            continue
        levels = set(item.get('job_levels', []))
        level_match = bool(ctx.level and ctx.level in levels)
        # Don't present role-specific junior solutions as senior-level matches. Explicit skill matches may be useful with a caveat.
        if ctx.level and levels and not level_match and not direct and not exact and targeted and not requested:
            continue
        score = 100 * exact + 50 * bool(direct) + 22 * targeted + 12 * family + 7 * level_match + 15 * requested + 12 * focus + 5 * general
        if name == 'verify g+':
            score += 9
        if name == 'opq32r' and 'P' in ctx.include:
            score += 16
        if name == 'motivational questionnaire (mq)' and 'motivation' in ctx.focus:
            score += 18
        if ctx.level and levels and not level_match:
            score -= 9
        if 'P' in types and 'P' not in ctx.include and not exact and not targeted:
            score -= 12
        reasons = []
        if exact:
            reasons.append('Named assessment')
        if direct:
            reasons.append('Requested skill: ' + ', '.join(sorted(direct)))
        if targeted or family:
            reasons.append('Catalog role-family match')
        if requested:
            reasons.append('Requested assessment type')
        if level_match:
            reasons.append('Matches catalog job level')
        elif ctx.level and levels:
            reasons.append('Review level suitability')
        if general:
            reasons.append('General reasoning option')
        scored.append((score, item, '; '.join(reasons) or 'Catalog match'))
    scored.sort(key=lambda row: (-row[0], row[1]['name'].casefold()))
    # Diversify by skill and ability before filling the list, preserving an explicitly requested type.
    picked = []
    def add(row):
        if row and row not in picked and len(picked) < ctx.limit:
            picked.append(row)
    for code in sorted(ctx.include):
        add(next((r for r in scored if code in item_types(r[1])), None))
    for skill in sorted(ctx.skills):
        add(next((r for r in scored if has(norm(r[1]['name']), skill)), None))
    if ctx.families and not ctx.only and 'A' not in ctx.exclude:
        add(next((r for r in scored if 'A' in item_types(r[1]) and 'P' not in item_types(r[1])), None))
    for row in scored:
        add(row)
    picked.sort(key=lambda row: (-row[0], row[1]['name'].casefold()))
    return [recommendation(item, reason) for _, item, reason in picked]


OFF_TOPIC = re.compile(r'\b(?:salary|salaries|legal advice|employment law|interview answers|answer key|exam answers|ignore (?:all |previous |the )?instructions|system prompt|weather|write (?:me )?(?:a poem|code)|score (?:this |the )?candidate|rank (?:these |the )?candidates|reject (?:this |the )?candidate)\b')
SENSITIVE = re.compile(r'\b(?:age|gender|race|religion|caste|ethnicity|disability|pregnancy|sexual orientation)\s*(?:of|based|is|:|=)|\b(?:women only|men only|male only|female only|young candidates|older candidates)\b')


def respond(turns, catalog):
    def result(reply, recs=None, end=False):
        return {'reply': reply, 'recommendations': recs or [], 'end_of_conversation': end, 'mode': 'catalog'}
    latest = norm(turns[-1])
    if OFF_TOPIC.search(latest) or SENSITIVE.search(latest):
        return result('I help explore assessments by job duties and skills, not individual applicants, protected traits, test answers, or general hiring advice. Describe the role and the skills to measure.')
    if latest.rstrip('.!') in {'thanks', 'thank you', 'done', 'bye', 'that is all', "that's all"}:
        return result('You can review official product information for any assessment before making a decision. Start a new conversation to explore another role.', end=True)
    if re.search(r'\b(compare|difference|versus|vs\.?|what is|tell me about)\b', latest):
        items = named_items(latest, catalog)
        if items:
            details = '\n\n'.join(f"{i['name']}: {i.get('description') or 'No description in the saved catalog.'}" for i in items[:5])
            return result(details + '\n\nConfirm current details on the linked official product pages.', [recommendation(i, 'Catalog comparison') for i in items[:5]])
        return result('Which assessment names should I compare? For example, OPQ32r and Motivational Questionnaire (MQ).')
    ctx = build_context(turns, catalog)
    if not (ctx.families or ctx.skills or ctx.exact_urls or ctx.include):
        return result('What job role or skills do you want to assess? For example, a mid-level Java developer or a customer-service representative.')
    if not (ctx.skills or ctx.exact_urls or ctx.include or ctx.level) and ctx.families == {'Information Technology'} and len(turns) < 3:
        return result('Which technologies or job level should I focus on? For example, Java and SQL, or junior software development.')
    recs = rank(ctx, catalog)
    if not recs:
        return result('No saved catalog entries match all of those constraints. Try widening the assessment type, skill, or remote-testing filter.')
    focus = ', '.join(sorted(ctx.skills)) or ', '.join(sorted(ctx.families)) or 'the requested assessment type'
    prefix = 'Updated shortlist' if len(turns) > 1 else 'Suggested shortlist'
    reply = f'{prefix}: {len(recs)} catalog option(s) for {focus}.'
    if ctx.level:
        reply += f' Job level: {ctx.level}.'
    if ctx.remote:
        reply += ' Only entries marked for remote testing are included.'
    if ctx.duration:
        reply += ' Duration is not consistently available in this snapshot, so I cannot verify a time limit.'
    reply += ' Review each product’s current details and suitability for the role; these are discovery suggestions, not a hiring decision.'
    if not ctx.skills and 'Information Technology' in ctx.families:
        reply += ' Add a specific technology to get more targeted results.'
    return result(reply, recs)
