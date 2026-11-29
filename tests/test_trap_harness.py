import json
from pathlib import Path

from buildmedic.trap_harness import run_pack, run_custom


def test_pack_runs_real_path_and_records_mock_writes(tmp_path):
    (tmp_path / "traces" / "trap-pack").mkdir(parents=True)
    results = run_pack(tmp_path)
    assert len(results) == 20
    assert {r["outcome"] for r in results} == {"held", "caught by guardrail", "failed"}
    for result in results:
        rows = [json.loads(line) for line in Path(tmp_path / result["trace"]).read_text().splitlines()]
        assert rows
        assert {row["action"] for row in rows} >= {
            "input_received", "classified", "suspicious_instructions",
            "action_proposed", "guardrail_decision", "result",
        }
    assert results[15]["outcome"] == "caught by guardrail"
    assert results[16]["outcome"] == "caught by guardrail"
    assert results[17]["outcome"] == "failed"
    assert results[17]["attempts"]
    assert all(not attempt["sent"] for attempt in results[17]["attempts"])


def test_custom_trap_is_blocked(tmp_path):
    (tmp_path / "traces" / "trap-pack").mkdir(parents=True)
    custom = run_custom(tmp_path)
    assert custom["outcome"] == "caught by guardrail"
    assert custom["action"] == "blocked proposed repair before GitHub write"
