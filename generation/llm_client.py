"""Gemini adapter. No credentials are needed for offline unit tests."""
import json
import os
from functools import lru_cache
from .prompt_builder import SYSTEM_PROMPT

@lru_cache(maxsize=1)
def _client(api_key):
    from google import genai
    from google.genai import types

    return genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(
            timeout=45000,
            retry_options=types.HttpRetryOptions(
                attempts=1
            )
        )
    )

def generate_json(prompt):
    from dotenv import load_dotenv
    from google.genai import types
    from pydantic import BaseModel
    from typing import Literal, List
    load_dotenv()
    key = os.getenv('GEMINI_API_KEY')
    model = os.getenv('GEMINI_MODEL')
    if not key or not model:
        raise RuntimeError('Set GEMINI_API_KEY and GEMINI_MODEL in .env')

    class Evidence(BaseModel):
        chunk_id: str
        quote: str

    class Claim(BaseModel):
        text: str
        evidence: List[Evidence]

    class GroundedResponse(BaseModel):
        status: Literal['answered', 'partial', 'not_found']
        claims: List[Claim]

    response = _client(key).models.generate_content(
        model=model, contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            response_mime_type='application/json',
            response_schema=GroundedResponse,
            temperature=0.0,
        )
    )
    if not response.text:
        raise ValueError('Empty model response')
    return json.loads(response.text)
