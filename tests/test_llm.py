from pathlib import Path
from buildmedic.core import Safety, Trace
from buildmedic.llm import OpenAICompatible

def test_missing_key_falls_back_and_traces(tmp_path):
    s=Safety(tmp_path,Trace(tmp_path/'trace.jsonl'))
    out,t=OpenAICompatible(s,api_key='').complete([{'role':'user','content':'x'}],'RULE_FALLBACK')
    assert out=='RULE_FALLBACK' and t==0
    assert 'model_call' in (tmp_path/'trace.jsonl').read_text()

def test_mock_response_is_accepted(tmp_path):
    s=Safety(tmp_path,Trace(tmp_path/'trace.jsonl'))
    class Mock(OpenAICompatible):
        def complete(self,messages,fallback):
            s.trace.add('model_call',{'mock':True},'ok'); return 'PRE_RECORDED', 0
    assert Mock(s,api_key='x').complete([], 'fallback')[0]=='PRE_RECORDED'
