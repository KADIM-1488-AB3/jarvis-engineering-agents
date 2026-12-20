"""CLI: mock by default. Live calls require explicit opt-in."""
import argparse, os, json, sys
from jarvis import Orchestrator, OpenAIProvider, GeminiProvider

def main():
    p=argparse.ArgumentParser()
    p.add_argument('task')
    p.add_argument('--live',action='store_true')
    p.add_argument('--provider',choices=['openai','gemini'],default='gemini')
    p.add_argument('--accept-api-cost',action='store_true')
    p.add_argument('--model')
    p.add_argument('--max-output-tokens',type=int,default=600)
    a=p.parse_args(); provider=None
    if a.live:
        if not a.accept_api_cost or not a.model:
            p.error('Live requires --accept-api-cost and --model')
        if a.provider == 'gemini':
            if not os.getenv('GEMINI_API_KEY'):
                p.error('Gemini live mode requires GEMINI_API_KEY')
            try:
                from google import genai
            except ImportError:
                p.error('Install google-genai in an isolated virtual environment first')
            provider=GeminiProvider(genai.Client(), a.model, a.max_output_tokens)
        else:
            if not os.getenv('OPENAI_API_KEY'):
                p.error('OpenAI live mode requires OPENAI_API_KEY')
            if os.getenv('OPENAI_BASE_URL'):
                p.error('Custom API base URL not permitted in this prototype')
            try:
                from openai import OpenAI
            except ImportError:
                p.error('Install openai in an isolated virtual environment first')
            provider=OpenAIProvider(OpenAI(max_retries=0,timeout=45,base_url='https://api.openai.com/v1'),a.model,a.max_output_tokens)
    try:
        result=Orchestrator(provider=provider).run(a.task)
    except Exception as exc:
        code = getattr(exc, 'code', None) or getattr(exc, 'status_code', None)
        reason = f'HTTP {code}' if code else type(exc).__name__
        print(f'Workflow failed ({reason}); review configuration. Live attempts may incur costs even on failure.',file=sys.stderr); return 1
    print(json.dumps(result,ensure_ascii=False,indent=2)); return 0
if __name__=='__main__': sys.exit(main())
