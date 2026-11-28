"""OpenAI-compatible chat completions client using urllib only."""
from __future__ import annotations
import json, os, urllib.request
from .core import Safety, GuardError

class OpenAICompatible:
    def __init__(self, safety: Safety, base_url=None, model=None, api_key=None, timeout=20):
        self.safety=safety
        self.base_url=(base_url or os.getenv('LLM_BASE_URL','https://api.deepseek.com')).rstrip('/')
        self.model=model or os.getenv('LLM_MODEL','deepseek-chat')
        self.api_key=api_key if api_key is not None else os.getenv('LLM_API_KEY','')
        self.timeout=timeout
    def complete(self, messages, fallback: str):
        if not self.api_key:
            self.safety.trace.add('model_call','missing_key','fallback')
            return fallback, 0
        self.safety.before_api('read_workflow_run', {'model':self.model,'provider':'openai-compatible'})
        payload=json.dumps({'model':self.model,'messages':messages,'temperature':0}).encode()
        req=urllib.request.Request(self.base_url+'/chat/completions', data=payload, method='POST', headers={'Authorization':'Bearer '+self.api_key,'Content-Type':'application/json'})
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r: data=json.loads(r.read().decode())
            usage=data.get('usage',{}); tokens=int(usage.get('total_tokens',0)); self.safety.model_cost(tokens)
            text=data['choices'][0]['message']['content']
            self.safety.trace.add('model_call', {'model':self.model,'tokens':tokens}, 'ok')
            return text, tokens
        except Exception as exc:
            self.safety.trace.add('model_call', {'model':self.model}, 'fallback', error=type(exc).__name__)
            return fallback, 0
