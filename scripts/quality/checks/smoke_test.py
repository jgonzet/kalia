"""Smoke test: start the service with the fake LLM, check it, and shut it down.

Run with `uv run scripts/quality/checks/smoke_test.py [company ...]`. With no company it runs once per active company of
data/companies.jsonl, each time with `APP_LANGUAGE` set to the company's language. It needs no Ollama and no API keys.
"""

import os
import socket
import subprocess
import sys
import tempfile
import time
from datetime import date
from pathlib import Path
from typing import cast

import httpx
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parent.parent.parent.parent
sys.path.insert(0, str(ROOT))  # make `app` and `scripts` importable

from app.config import Language, Settings  # noqa: E402
from app.ingestion.dataset import DatasetSource  # noqa: E402
from app.llm import build_llm  # noqa: E402
from app.llm import LLMError  # noqa: E402
from app.llm.fake import FakeLLM  # noqa: E402
from app.main import create_app  # noqa: E402
from app.models import Catalog, Commitment, Document  # noqa: E402
from app.storage.sqlite import SqliteStore  # noqa: E402
from scripts.companies import DATA_DIR, company_language, resolve_companies  # noqa: E402

STARTUP_TIMEOUT_SECONDS = 20.0
OWNER_ID = "smoke"
QUESTION: dict[Language, str] = {"es": "¿Qué compromisos tengo?", "en": "What commitments do I have?"}


def free_port() -> int:
    """Return a TCP port that is currently free on localhost."""
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def wait_for_health(base_url: str, process: subprocess.Popen[bytes]) -> httpx.Response:
    """Poll /health until it answers; fail if the process dies or the timeout expires."""
    deadline = time.monotonic() + STARTUP_TIMEOUT_SECONDS
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f"service exited early with code {process.returncode}")
        try:
            return httpx.get(f"{base_url}/health", timeout=2.0)
        except httpx.TransportError:
            time.sleep(0.2)
    raise RuntimeError("service did not answer /health in time")


def check_fake_llm() -> None:
    """Check the LLM interface answers when the fake backend is selected."""
    llm = build_llm(Settings(llm_backend="fake").default_llm())
    answer = llm.complete("ping")
    assert answer, "fake LLM returned an empty answer"


def run_loader(db_path: str, company: str) -> None:
    """Run the dataset loader script against the temporary database."""
    env = {**os.environ, "DB_PATH": db_path, "OWNER_ID": OWNER_ID}
    subprocess.run([sys.executable, "scripts/operate/load_dataset.py", company], env=env, cwd=ROOT, check=True)


def check_ingestion(base_url: str, db_path: str, company: str) -> None:
    """Check the initial load, its idempotence and the later ingestion of the held-out document."""
    source = DatasetSource(DATA_DIR / company)
    expected_initial = len(list(source.documents()))
    held_out = source.company["held_out"]
    store = SqliteStore(db_path, OWNER_ID)

    run_loader(db_path, company)
    assert len(store.list_documents()) == expected_initial, "initial load stored the wrong number of documents"
    catalog = store.load_catalog()
    assert catalog is not None and catalog.user, "catalog was not stored"
    assert not any(store.get_document(doc_id) for doc_id in held_out), "held-out document was loaded"

    run_loader(db_path, company)
    assert len(store.list_documents()) == expected_initial, "reloading duplicated documents"

    for _ in range(2):  # the second post checks idempotence of the endpoint
        for doc_id in held_out:
            doc = source.document(doc_id)
            body = {
                "id": doc.id,
                "type": doc.type,
                "date": doc.date.isoformat(),
                "participants": list(doc.participants),
                "text": doc.text,
            }
            response = httpx.post(f"{base_url}/documents", json=body, timeout=5.0)
            assert response.status_code == 200, f"POST /documents returned {response.status_code}"
        assert len(store.list_documents()) == expected_initial + len(held_out), "held-out ingestion failed"


def check_commitments(db_path: str) -> None:
    """Check that saving a document's commitments is idempotent and replaces the previous ones."""
    store = SqliteStore(db_path, OWNER_ID)

    def commitment(number: int, document_id: str, due: date | None = None) -> Commitment:
        return Commitment(f"{document_id}-c{number}", OWNER_ID, "p-a", "p-b", "do it", due, None, document_id, date(2026, 1, 1))

    first = [commitment(1, "doc-a", date(2026, 2, 2)), commitment(2, "doc-a")]
    store.save_document_commitments("doc-a", first)
    store.save_document_commitments("doc-b", [commitment(1, "doc-b")])
    store.save_document_commitments("doc-a", first)
    stored = store.list_commitments()
    assert len(stored) == 3, "re-saving a document duplicated its commitments"
    assert stored[0].due == date(2026, 2, 2) and stored[1].due is None, "due date did not round-trip"
    store.save_document_commitments("doc-a", [])
    assert [c.id for c in store.list_commitments()] == ["doc-b-c1"], "re-saving did not replace the commitments"


class StubExtractor:
    """Returns one commitment per document, or fails like an unreachable LLM."""

    def __init__(self, fail: bool = False) -> None:
        self.fail = fail

    def extract(self, document: Document, catalog: Catalog) -> list[Commitment]:
        if self.fail:
            raise LLMError("stub failure")
        return [Commitment(f"{document.id}-c1", OWNER_ID, "p-a", "p-b", "do it", None, None, document.id, document.date)]


def check_extraction_on_ingest(db_path: str) -> None:
    """Check that POST /documents extracts and stores, and that an LLM failure keeps the document."""
    store = SqliteStore(db_path, OWNER_ID)
    body = {"id": "doc-x", "type": "email", "date": "2026-01-01", "participants": ["A"], "text": "hi"}

    ok = TestClient(create_app(store=store, extractor=StubExtractor())).post("/documents", json=body)
    assert ok.json()["extracted"] is True, "extraction did not run on ingestion"
    assert [c.id for c in store.list_commitments() if c.document_id == "doc-x"] == ["doc-x-c1"]

    failed = TestClient(create_app(store=store, extractor=StubExtractor(fail=True))).post("/documents", json=body)
    assert failed.status_code == 200 and failed.json() == {"id": "doc-x", "stored": True, "extracted": False}
    assert store.get_document("doc-x") is not None, "document lost when extraction failed"
    assert any(c.document_id == "doc-x" for c in store.list_commitments()), "failed extraction wiped commitments"


class FailingLLM:
    """Fails like an unreachable LLM."""

    def complete(self, prompt: str) -> str:
        raise LLMError("stub failure")


def check_chat(base_url: str, db_path: str, language: Language) -> None:
    """Check that the running service answers /chat and serves the page and its texts, and that /chat degrades when the LLM fails."""
    answer = httpx.post(f"{base_url}/chat", json={"question": QUESTION[language]}, timeout=10.0)
    data = answer.json()
    assert answer.status_code == 200 and data["answer"] == "fake response" and data["degraded"] is False, answer.text
    assert data["commitments"], "the chat returned no commitments from the loaded database"
    assert "<form" in httpx.get(f"{base_url}/", timeout=5.0).text, "chat page was not served"
    assert httpx.get(f"{base_url}/page-texts", timeout=5.0).json()["texts"], "the chat page gets no texts"
    assert httpx.get(f"{base_url}/company", timeout=5.0).status_code == 200, "the company panel gets no data"
    assert httpx.get(f"{base_url}/sample", timeout=5.0).json()["loaded"] is False, "the service claims to hold a sample"

    store = SqliteStore(db_path, OWNER_ID)  # the failing LLM cannot be injected into the running service
    settings = Settings(llm_backend="fake", language=language)
    failed = TestClient(create_app(settings=settings, llm=FailingLLM(), store=store)).post("/chat", json={"question": QUESTION[language]})
    assert failed.status_code == 200 and failed.json()["degraded"] is True, "LLM failure broke the chat request"
    assert len(failed.json()["commitments"]) == len(data["commitments"]), "degraded answer lost the commitments"


class CountingLLM:
    """Counts how many times it is called."""

    def __init__(self) -> None:
        self.calls = 0

    def complete(self, prompt: str) -> str:
        self.calls += 1
        return "ok"


def check_chat_too_long(db_path: str, language: Language) -> None:
    """Check that a prompt that does not fit the context window degrades the answer without calling the LLM."""
    store = SqliteStore(db_path, OWNER_ID)
    question = {"question": QUESTION[language]}
    llm = CountingLLM()

    tiny = Settings(llm_backend="fake", llm_context_tokens=50, language=language)
    response = TestClient(create_app(settings=tiny, llm=llm, store=store)).post("/chat", json=question)
    assert response.status_code == 200 and response.json()["degraded"] is True, "an oversized prompt was not degraded"
    assert response.json()["commitments"], "the oversized answer lost the commitments"
    assert llm.calls == 0, "the LLM was called with a prompt that does not fit"

    roomy = Settings(llm_backend="fake", llm_context_tokens=1_000_000, language=language)
    response = TestClient(create_app(settings=roomy, llm=llm, store=store)).post("/chat", json=question)
    assert response.json()["degraded"] is False and llm.calls == 1, "a prompt that fits was not sent to the LLM"


def main(argv: list[str]) -> int:
    failed = [company for company in resolve_companies(argv) if run_smoke(company) != 0]
    if failed:
        print(f"smoke test failed for: {', '.join(failed)}")
        return 1
    return 0


def run_smoke(company: str) -> int:
    """Start the service in the language of `company`, run every check against that company, and shut it down."""
    if not (DATA_DIR / company / "company.json").is_file():
        print(f"no dataset at {DATA_DIR / company}")
        return 1
    language = cast(Language, company_language(company))
    print(f"=== {company} (APP_LANGUAGE={language})")
    port = free_port()
    base_url = f"http://127.0.0.1:{port}"
    tmp_dir = tempfile.TemporaryDirectory()
    db_path = str(Path(tmp_dir.name) / "smoke.db")
    env = {**os.environ, "LLM_BACKEND": "fake", "DB_PATH": db_path, "OWNER_ID": OWNER_ID, "APP_LANGUAGE": language}
    process = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:create_app", "--factory", "--port", str(port)],
        env=env,
        cwd=ROOT,
    )
    try:
        response = wait_for_health(base_url, process)
        assert response.status_code == 200, f"/health returned {response.status_code}"
        assert response.json() == {"status": "ok", "llm_backends": {"extractor": "fake", "answerer": "fake"}}, response.json()
        check_fake_llm()
        check_ingestion(base_url, db_path, company)
        check_commitments(db_path)
        check_extraction_on_ingest(db_path)
        check_chat(base_url, db_path, language)
        check_chat_too_long(db_path, language)
    except (AssertionError, RuntimeError, subprocess.CalledProcessError) as exc:
        print(f"SMOKE TEST FAILED: {exc}")
        return 1
    finally:
        process.terminate()
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
        tmp_dir.cleanup()
    print("smoke test passed")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
