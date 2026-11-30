"""Synthetic fixtures only; these are NOT real annual report facts."""
from generation.answer_generator import generate_answer

CHUNK = {'chunk_id': 'demo-1', 'company': 'ExampleCo', 'fiscal_year': '2025-26', 'report': 'Synthetic demonstration report', 'page': 3, 'text': 'The consolidated annual revenue was INR 123 crore. The company expanded its training programme.', 'source_url': ''}
QUESTION = 'What was the consolidated annual revenue?'


def response(quote=None, cid='demo-1', text='Consolidated annual revenue was INR 123 crore.'):
    return {'status': 'answered', 'claims': [{'text': text, 'evidence': [{'chunk_id': cid, 'quote': quote or 'The consolidated annual revenue was INR 123 crore.'}]}]}


def test_valid():
    out = generate_answer(QUESTION, [CHUNK], llm=lambda _: response())
    assert out['status'] == 'answered'
    assert out['citations'][0]['page'] == 3
    assert '[1]' in out['answer']


def test_fake_id():
    out = generate_answer(QUESTION, [CHUNK], llm=lambda _: response(cid='fake'))
    assert out['status'] != 'answered'
    assert all(c['chunk_id'] != 'fake' for c in out['citations'])


def test_fake_quote():
    out = generate_answer(QUESTION, [CHUNK], llm=lambda _: response(quote='The consolidated annual revenue was INR 999 crore.'))
    assert out['status'] != 'answered'
    assert '999' not in out['answer']


def test_fake_number():
    out = generate_answer(QUESTION, [CHUNK], llm=lambda _: response(text='Consolidated annual revenue was INR 999 crore.'))
    assert out['status'] != 'answered'
    assert '999' not in out['answer']


def test_empty_retrieval():
    assert generate_answer(QUESTION, [])['status'] == 'not_found'


def test_refusal():
    out = generate_answer('What is the future stock price?', [CHUNK], llm=lambda _: {'status':'not_found','claims':[]})
    assert out['status'] == 'not_found' and not out['citations']


def test_api_failure():
    def broken(_):
        raise TimeoutError()
    out = generate_answer(QUESTION, [CHUNK], llm=broken)
    assert out['status'] == 'fallback' and out['mode'] == 'extractive'


def test_api_failure_unrelated():
    def broken(_):
        raise TimeoutError()
    out = generate_answer('What is the future stock price?', [CHUNK], llm=broken)
    assert out['status'] == 'error' and not out['citations']


def test_partial():
    def partial(_):
        return {**response(), 'status':'partial'}
    assert generate_answer(QUESTION, [CHUNK], llm=partial)['status'] == 'partial'


def test_invalid_metadata():
    out = generate_answer(QUESTION, [{**CHUNK, 'page':0}], llm=lambda _: response())
    assert out['status'] == 'error'


def test_uncited_claim():
    out = generate_answer(QUESTION, [CHUNK], llm=lambda _: {'status':'answered','claims':[{'text':'Unsupported claim','evidence':[]}]})
    assert out['status'] != 'answered'
