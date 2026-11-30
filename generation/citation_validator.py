"""Deterministic citation checks; not a semantic entailment proof."""
import re
import unicodedata


def normalize(text):
    return ' '.join(unicodedata.normalize('NFKC', text).split())


def normalize_chunks(chunks):
    cleaned = []
    seen = set()
    for raw in chunks:
        c = dict(raw)
        c['chunk_id'] = str(c.get('chunk_id', c.get('id', ''))).strip()
        c['fiscal_year'] = str(c.get('fiscal_year', c.get('year', ''))).strip()
        c['report'] = str(c.get('report', c.get('report_title', ''))).strip()
        c['source_url'] = c.get('source_url', c.get('url', '')) or ''
        for field in ('company', 'text'):
            if not isinstance(c.get(field), str) or not c[field].strip():
                raise ValueError(f'Missing chunk field: {field}')
        if not c['chunk_id'] or not c['report'] or not c['fiscal_year']:
            raise ValueError('Chunk ID, fiscal year and report title are required')
        page = c.get('page')
        if isinstance(page, bool) or not isinstance(page, int) or page < 1:
            raise ValueError('page must be a positive, 1-based PDF page number')
        if c['chunk_id'] in seen:
            if c != next(x for x in cleaned if x['chunk_id'] == c['chunk_id']):
                raise ValueError('Conflicting duplicate chunk IDs')
            continue
        seen.add(c['chunk_id'])
        cleaned.append(c)
    return cleaned


def make_citation(chunk, quote):
    return {k: chunk[k] for k in ('chunk_id', 'company', 'fiscal_year', 'report', 'page', 'source_url')} | {'quote': quote}


def numbers(text):
    # Comma-insensitive numeric check. Does not validate units or arithmetic.
    return {v.replace(',', '') for v in re.findall(r'(?<!\w)\d[\d,]*(?:\.\d+)?', normalize(text))}


def validate_claim(claim, lookup):
    if not isinstance(claim, dict) or not isinstance(claim.get('text'), str) or not claim['text'].strip():
        raise ValueError('Missing claim text')
    refs = claim.get('evidence')
    if not isinstance(refs, list) or not refs:
        raise ValueError('Claim has no supporting evidence')
    citations = []
    for ref in refs:
        if not isinstance(ref, dict):
            raise ValueError('Invalid evidence object')
        cid = ref.get('chunk_id')
        quote = ref.get('quote')
        if not isinstance(cid, str) or cid not in lookup:
            raise ValueError('Unknown citation ID')
        if not isinstance(quote, str) or len(normalize(quote)) < 15:
            raise ValueError('Missing or excessively short quotation')
        chunk = lookup[cid]
        if normalize(quote) not in normalize(chunk['text']):
            raise ValueError('Quotation not found in cited chunk')
        citations.append(make_citation(chunk, normalize(quote)))
    support = ' '.join(c['quote'] + ' ' + c['fiscal_year'] for c in citations)
    if not numbers(claim['text']).issubset(numbers(support)):
        raise ValueError('Claim includes an unsupported numeric literal')
    return claim['text'].strip(), citations
