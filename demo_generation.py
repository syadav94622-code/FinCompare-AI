"""Run against Gemini using a clearly synthetic fixture to verify API wiring."""
import json
from generation.answer_generator import generate_answer

if __name__ == '__main__':
    evidence = [{'chunk_id':'synthetic-1','company':'ExampleCo','fiscal_year':'2025-26','report':'Synthetic test report','page':1,'text':'The consolidated annual revenue was INR 123 crore.'}]
    for question in ['What was the consolidated annual revenue?', 'What will the stock price be in 2030?']:
        print(question)
        print(json.dumps(generate_answer(question, evidence), indent=2, ensure_ascii=False))
