"""Docker smoke test: start the container the way `docker compose up` does, check the sample is loaded, remove it all.

Run with `uv run scripts/quality/checks/smoke_test_docker.py`. It needs Docker, no Ollama and no API keys: the container runs with the
fake LLM, on a free port and without the local `.env`, as a person who just cloned the repo would start it.

The sample company is the one the image sets (`SAMPLE_COMPANY` in the Dockerfile), read from the running container, so
this script names no company. It must be active in `data/companies.jsonl`: what the demo shows is also what the checks cover.
It then starts the container again with the other language, which must refuse to start.
"""

import json
import socket
import subprocess
import sys
import tempfile
import time
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import httpx

ROOT = Path(__file__).resolve().parent.parent.parent.parent
sys.path.insert(0, str(ROOT))  # make `app` and `scripts` importable

from app.answering.retrieval import WEEK_DAYS_AFTER_TODAY  # noqa: E402
from app.extraction.saved import find_saved_extraction  # noqa: E402
from scripts.companies import active_companies  # noqa: E402

PROJECT = "kalia-smoke"
STARTUP_TIMEOUT_SECONDS = 60.0
# The questions asked, in the language of the sample company: everything it holds, and what is due in its week.
QUESTIONS = {
    "es": ("¿Qué compromisos tengo?", "¿Qué compromisos vencen esta semana?"),
    "en": ("What commitments do I have?", "What commitments are due this week?"),
}
# What the app prints when APP_LANGUAGE and the sample company disagree (app/ingestion/sample.py).
LANGUAGE_MISMATCH = "set both to the same language"

# Merged over compose.yaml: a free port, the fake LLM, and no `.env` so the machine's own settings do not leak in.
OVERRIDE = """\
services:
  app:
    ports: !override
      - "127.0.0.1:{port}:8000"
    env_file: !reset []
    environment:
      LLM_BACKEND: fake
"""
# Added over OVERRIDE for the second start: the language the sample company is not in.
MISMATCH_OVERRIDE = """\
services:
  app:
    environment:
      APP_LANGUAGE: {language}
"""


def free_port() -> int:
    """Return a TCP port that is currently free on localhost."""
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def compose(override: Path, *args: str) -> subprocess.CompletedProcess[str]:
    """Run `docker compose` on compose.yaml plus the override, under the smoke test's own project name."""
    return subprocess.run(
        ["docker", "compose", "-f", "compose.yaml", "-f", str(override), "-p", PROJECT, *args],
        cwd=ROOT,
        text=True,
        capture_output=True,
    )


def wait_for_health(base_url: str) -> None:
    """Poll /health until it answers; fail when the timeout expires."""
    deadline = time.monotonic() + STARTUP_TIMEOUT_SECONDS
    while time.monotonic() < deadline:
        try:
            if httpx.get(f"{base_url}/health", timeout=2.0).status_code == 200:
                return
        except httpx.TransportError:
            pass
        time.sleep(0.5)
    raise RuntimeError("the container did not answer /health in time")


def image_company(override: Path) -> str:
    """Return the `SAMPLE_COMPANY` the running container was started with, which is the one the image sets."""
    result = compose(override, "exec", "-T", "app", "printenv", "SAMPLE_COMPANY")
    assert result.returncode == 0 and result.stdout.strip(), f"the container has no SAMPLE_COMPANY:\n{result.stderr}"
    return result.stdout.strip()


def read_json(path: Path) -> Any:
    """Return the parsed JSON of a file of the repo."""
    return json.loads(path.read_text(encoding="utf-8"))


def check_sample(base_url: str, company: str) -> None:
    """Check that the sample was loaded by itself, says so, and that "today" is the sample's date, not the system's."""
    company_dir = ROOT / "data" / company
    info = read_json(company_dir / "company.json")
    saved = read_json(find_saved_extraction(company_dir))  # the file the app loads
    sample = httpx.get(f"{base_url}/sample", timeout=5.0).json()
    assert sample == {
        "loaded": True,
        "company": info["name"],
        "demo_questions": read_json(company_dir / "demo_questions.json"),
        "commitments_source": "saved",
        "llm_model": None,
        "failed_documents": 0,
        "saved_extraction": {"id": saved["id"], "model": saved["model"], "date": saved["date"]},
    }, sample
    everything, this_week = QUESTIONS[info["language"]]
    answer = httpx.post(f"{base_url}/chat", json={"question": everything}, timeout=10.0).json()
    assert answer["commitments"], "the chat has no commitments: the sample was not loaded"
    week = httpx.post(f"{base_url}/chat", json={"question": this_week}, timeout=10.0).json()
    reference_date = date.fromisoformat(info["reference_date"])
    week_end = reference_date + timedelta(days=WEEK_DAYS_AFTER_TODAY)  # the app's "this week": today and the next days
    dues = [date.fromisoformat(c["due"]) for c in week["commitments"] if c["due"]]
    assert dues and all(reference_date <= d <= week_end for d in dues), (
        f"'this week' did not use the sample's reference date: {dues}"
    )


def check_language_mismatch(override: Path, mismatch: Path, company: str) -> None:
    """Start the container again with the language the company is not in, and check it refuses to start and says why."""
    language = read_json(ROOT / "data" / company / "company.json")["language"]
    mismatch.write_text(MISMATCH_OVERRIDE.format(language="es" if language == "en" else "en"), encoding="utf-8")
    files = ["-f", "compose.yaml", "-f", str(override), "-f", str(mismatch), "-p", PROJECT]
    up = subprocess.run(["docker", "compose", *files, "up", "-d", "--force-recreate"], cwd=ROOT, text=True, capture_output=True)
    assert up.returncode == 0, f"docker compose up (wrong language) failed:\n{up.stderr}"
    deadline = time.monotonic() + STARTUP_TIMEOUT_SECONDS
    while time.monotonic() < deadline:
        logs = subprocess.run(["docker", "compose", *files, "logs"], cwd=ROOT, text=True, capture_output=True).stdout
        if LANGUAGE_MISMATCH in logs:
            return
        time.sleep(0.5)
    raise RuntimeError(f"with APP_LANGUAGE in the wrong language the container did not refuse to start with {LANGUAGE_MISMATCH!r}")


def main() -> int:
    port = free_port()
    base_url = f"http://127.0.0.1:{port}"
    with tempfile.TemporaryDirectory() as tmp:
        override = Path(tmp) / "override.yaml"
        override.write_text(OVERRIDE.format(port=port), encoding="utf-8")
        try:
            up = compose(override, "up", "--build", "-d")
            assert up.returncode == 0, f"docker compose up failed:\n{up.stderr}"
            wait_for_health(base_url)
            company = image_company(override)
            assert company in active_companies(), f"the image loads {company!r}, which is not active in data/companies.jsonl"
            check_sample(base_url, company)
            config = json.loads(compose(override, "config", "--format", "json").stdout)
            assert not config.get("volumes"), "compose.yaml declares a volume: the data would outlive `down`"
            check_language_mismatch(override, Path(tmp) / "mismatch.yaml", company)
        except (AssertionError, RuntimeError) as exc:
            print(f"DOCKER SMOKE TEST FAILED: {exc}")
            print(compose(override, "logs", "--tail", "40").stdout)
            return 1
        finally:
            compose(override, "down", "--rmi", "local", "--volumes")
    print("docker smoke test passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
