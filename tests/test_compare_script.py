import json
import os
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "compare_review_gate.py"


def run_script(tmp_path, verdict):
    out = tmp_path / "result.json"
    env = {**os.environ, "LLM_PROVIDER": "mock", "EMBEDDINGS": "hash", "MOCK_VERDICT": verdict}
    subprocess.run([sys.executable, str(SCRIPT), "--out", str(out)], cwd=tmp_path, env=env, check=True, timeout=60)
    return json.loads(out.read_text())


def test_without_a_revision_both_sides_are_the_same_draft(tmp_path):
    report = run_script(tmp_path, "PASS")
    assert "Mock model" in report["warning"]
    assert report["runs"] == 4 and report["failed"] == 0 and report["revised"] == 0
    assert all(r["gate_off"]["text"] == r["gate_on"]["text"] for r in report["rows"])


def test_revision_changes_the_draft_and_costs_more_tokens(tmp_path):
    report = run_script(tmp_path, "REVISE")
    assert report["revised"] == 4
    assert all(r["gate_off"]["text"] != r["gate_on"]["text"] for r in report["rows"])
    assert report["gate_on"]["prompt_tokens"] > report["gate_off"]["prompt_tokens"]
