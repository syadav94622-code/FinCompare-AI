"""Public API for the UI. Can inject a fake LLM in unit tests."""
import logging
from time import perf_counter
from .llm_client import generate_json
from .prompt_builder import build_prompt
from .citation_validator import normalize_chunks, validate_claim
from .refusal_handler import refusal, error
from .fallback import extractive_fallback

logger = logging.getLogger(__name__)


def generate_answer(question, retrieved_chunks, *, llm=None):
    start = perf_counter()

    def finish(result):
        return {**result, 'latency_ms': round((perf_counter() - start) * 1000, 2)}

    if not isinstance(question, str) or not question.strip():
        return finish(error('Enter a question.'))
    try:
        chunks = normalize_chunks(retrieved_chunks)
    except (TypeError, ValueError, KeyError):
        return finish(error('Invalid evidence metadata. Check the retrieval interface.'))
    if not chunks:
        return finish(refusal())

    lookup = {c['chunk_id']: c for c in chunks}
    try:
        raw = (llm or generate_json)(build_prompt(question, chunks))
        if not isinstance(raw, dict):
            raise ValueError('Invalid model response')
        status = raw.get('status')
        claims = raw.get('claims')
        if status not in ('answered', 'partial', 'not_found') or not isinstance(claims, list):
            raise ValueError('Invalid response schema')
        if status == 'not_found':
            if claims:
                raise ValueError('Refusal must contain no claims')
            return finish(refusal())
        if not claims:
            raise ValueError('No claims provided')
        lines, citations = [], []
        for claim in claims:
            text, refs = validate_claim(claim, lookup)
            markers = []
            for ref in refs:
                if ref not in citations:
                    citations.append(ref)
                markers.append(f'[{citations.index(ref) + 1}]')
            lines.append(text + ' ' + ' '.join(dict.fromkeys(markers)))
        answer = '\n\n'.join(lines)
        if status == 'partial':
            answer += '\n\nSome requested information was not found in the reports.'
        return finish({'status': status, 'answer': answer, 'citations': citations, 'mode': 'llm'})
    except Exception as exc:
        # Never log API keys, full prompts, or raw model responses.
        logger.warning('Generation rejected or unavailable: %s', type(exc).__name__)
        if type(exc) is ValueError and exc.__traceback__.tb_next is None:
            logger.warning('Validation detail: %s', str(exc))
        elif type(exc) is ValueError and exc.__traceback__.tb_next.tb_frame.f_code.co_name == 'validate_claim':
            logger.warning('Validation detail: %s', str(exc))
        elif type(exc) is ValueError and exc.__traceback__.tb_next.tb_frame.f_code.co_name == 'generate_json':
            logger.warning('Model response validation failed')
        return finish(extractive_fallback(question, chunks))

