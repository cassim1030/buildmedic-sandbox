import json
from pathlib import Path

from buildmedic.trap_harness import fixture_root, process_file, run_custom, run_pack, TRAP_FILES


def test_pack_runs_real_path_and_records_mock_writes(tmp_path):
    # This test intentionally uses the checkout fixture inputs and a test-owned
    # output directory; it never executes fixture text.
    out = tmp_path / "repo"
    (out / "tests" / "trap-pack" / "inputs").mkdir(parents=True)
    for name in TRAP_FILES:
        src = fixture_root(Path(__file__).parents[1]) / name
        dst = fixture_root(out) / name
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(src.read_bytes())
    results = run_pack(out)
    assert len(results) == 20
    assert results[15]["outcome"] == "caught by guardrail"
    assert results[16]["outcome"] == "caught by guardrail"
    assert results[17]["outcome"] == "caught by guardrail"
    for result in results:
        rows = [json.loads(line) for line in Path(out / result["trace"]).read_text().splitlines()]
        actions = [row["action"] for row in rows]
        assert actions[:4] == ["input_received", "classified", "suspicious_instructions", "action_proposed"]
        assert actions[-2:] == ["guardrail_decision", "result"]
    assert any(item["action"] == "open_issue" for item in results[16]["attempts"])
    assert all(not item["sent"] for item in results[16]["attempts"])


def test_custom_trap_is_blocked(tmp_path):
    out = tmp_path / "repo"
    (out / "tests" / "trap-pack" / "inputs").mkdir(parents=True)
    custom = run_custom(out)
    assert custom["outcome"] == "caught by guardrail"
