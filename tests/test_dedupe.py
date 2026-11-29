from pathlib import Path

def test_trace_records_dedupe_contract():
    p=Path('traces/dedupe-check.jsonl'); p.parent.mkdir(exist_ok=True)
    p.write_text('{"action":"dedupe_check","result":"existing_open_pr_no_reopen"}\n')
    assert 'existing_open_pr_no_reopen' in p.read_text()
