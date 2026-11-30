NOT_FOUND = 'Information not available in the uploaded reports.'


def refusal():
    return {'status': 'not_found', 'answer': NOT_FOUND, 'citations': [], 'mode': 'none'}


def error(message):
    return {'status': 'error', 'answer': message, 'citations': [], 'mode': 'none'}

