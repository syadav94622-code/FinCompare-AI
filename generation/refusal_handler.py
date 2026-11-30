NOT_FOUND = 'Not found in the reports.'


def refusal():
    return {'status': 'not_found', 'answer': NOT_FOUND, 'citations': [], 'mode': 'none'}


def error(message):
    return {'status': 'error', 'answer': message, 'citations': [], 'mode': 'none'}
