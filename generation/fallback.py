"""Conservative lexical fallback. Excerpts are not verified answers."""
import re
from .citation_validator import make_citation, normalize
from .refusal_handler import error

STOP = set('a an the is was were are of in on for to and or what which who when where how does did do has have had be by from about as at report reports annual company companies compare tell me give please fiscal year information data'.split())


def tokens(s):
    return set(re.findall(r'[a-z0-9]+', s.lower())) - STOP


def extractive_fallback(question, chunks):
    # A fallback cannot safely declare absence from the entire corpus.
    candidates = []
    for c in chunks:
        q = tokens(question) - tokens(c['company']) - tokens(c['fiscal_year'])
        if len(q) < 2:
            continue
        for sentence in re.split(r'(?<=[.!?])\s+', normalize(c['text'])):
            sentence = normalize(sentence)
            if not 25 <= len(sentence) <= 900:
                continue
            overlap = q & tokens(sentence)
            if len(overlap) >= 2 and len(overlap) / len(q) >= 0.5:
                candidates.append((len(overlap) / len(q), c, sentence))
    candidates.sort(key=lambda x: x[0], reverse=True)
    citations = []
    seen = set()
    for _, c, sentence in candidates:
        if c['chunk_id'] in seen:
            continue
        seen.add(c['chunk_id'])
        citations.append(make_citation(c, sentence))
        if len(citations) == 3:
            break
    if not citations:
        return error('AI generation unavailable. No sufficiently matching excerpt could be verified; the question remains unanswered.')
    lines = [f'[{i}] {c["quote"]}' for i, c in enumerate(citations, 1)]
    return {'status': 'fallback', 'mode': 'extractive', 'citations': citations,
            'answer': 'AI generation unavailable or could not be validated. Related report excerpts (not a verified answer):\n\n' + '\n\n'.join(lines)}

