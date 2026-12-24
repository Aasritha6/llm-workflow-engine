"""Settings: .env is really loaded, and .env.example has no traps in it."""
import os
import subprocess
import sys
from pathlib import Path

from dotenv import dotenv_values

REPO = Path(__file__).resolve().parent.parent


def run_in(folder, *args, **extra_env):
    env = {k: v for k, v in os.environ.items() if k not in ("WORKFLOW_NO_APP", "WORKFLOW_DATA", "LLM_MODEL", "GROQ_API_KEY")}
    env.update(PYTHONPATH=str(REPO), EMBEDDINGS="hash", **extra_env)
    done = subprocess.run([sys.executable, *args], cwd=folder, env=env, capture_output=True, text=True, timeout=60)
    assert done.returncode == 0, done.stderr
    return done.stdout


def test_api_reads_dotenv(tmp_path):
    (tmp_path / ".env").write_text("LLM_MODEL=model-from-dotenv\nWORKFLOW_DATA=data-from-dotenv\n")
    out = run_in(tmp_path, "-c", "import llm_workflow_engine.api as api; print(api.DATA_DIR, api.app.state.engine.agents['writer'].llm.model)")
    assert out.split() == ["data-from-dotenv", "model-from-dotenv"]


def test_cli_reads_dotenv(tmp_path):
    (tmp_path / ".env").write_text("LLM_MODEL=model-from-dotenv\n")
    out = run_in(tmp_path, "-m", "llm_workflow_engine", "research_report", "topic=FAISS")
    assert "mock/model-from-dotenv" in out


def test_real_environment_wins_over_dotenv(tmp_path):
    (tmp_path / ".env").write_text("LLM_MODEL=model-from-dotenv\n")
    out = run_in(tmp_path, "-m", "llm_workflow_engine", "research_report", "topic=FAISS", LLM_MODEL="model-from-shell")
    assert "mock/model-from-shell" in out


def test_env_example_has_no_comment_inside_a_value():
    values = dotenv_values(REPO / ".env.example")
    assert values["LLM_PROVIDER"] == ""
    assert values["LLM_MODEL"] == ""
    # docker --env-file keeps everything after "=", so no setting line may contain a comment
    settings = [line for line in (REPO / ".env.example").read_text().splitlines() if "=" in line and not line.startswith("#")]
    assert settings and all("#" not in line for line in settings)
