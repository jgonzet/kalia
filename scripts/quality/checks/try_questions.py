"""Manual check: ask the real chat the questions of a company's `questions.jsonl` and print each answer.

Usage: `uv run scripts/quality/checks/try_questions.py globex [--repeat 3] [--ids q1-lenny q2-week] [--question "text"] [--prompt FILE]`

It loads the company (with its saved extraction) into a temporary database, sets `APP_LANGUAGE` to the company's language
and answers with the LLM of `.env` (`LLM_MODEL` to override). Not a measurement: it shows the answers so a person reads
them, to try a prompt or pick demo questions. For numbers use `evaluate_chat.py`. Not part of CI: it needs a reachable LLM.
"""

import argparse
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent.parent
sys.path.insert(0, str(ROOT))  # make `app` importable

from app.answering.llm_answerer import LLMAnswerer  # noqa: E402
from app.answering.retrieval import RuleRetriever  # noqa: E402
from app.config import Settings  # noqa: E402
from app.ingestion.sample import prepare_sample  # noqa: E402
from app.llm import build_llm  # noqa: E402
from app.storage.sqlite import SqliteStore  # noqa: E402
from scripts.companies import resolve_company  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("company", nargs="?", help="folder under data/ (default: the single active company of data/companies.jsonl)")
    parser.add_argument("--ids", nargs="*", help="ids of the questions to ask (default: all)")
    parser.add_argument("--question", nargs="*", default=[], help="extra questions written here, asked after the ones of the file")
    parser.add_argument("--repeat", type=int, default=1, help="times each question is asked (answers move between runs)")
    parser.add_argument("--prompt", type=Path, default=None, help="prompt file to try instead of the company language's")
    args = parser.parse_args()
    args.company = resolve_company(args.company)

    company_dir = ROOT / "data" / args.company
    language = json.loads((company_dir / "company.json").read_text(encoding="utf-8"))["language"]
    questions = [json.loads(line) for line in (company_dir / "questions.jsonl").read_text(encoding="utf-8").splitlines() if line]
    if args.ids is not None:
        questions = [q for q in questions if q["id"] in args.ids]
    questions += [{"id": f"adhoc-{n}", "question": text} for n, text in enumerate(args.question, 1)]

    os.environ.update(SAMPLE_COMPANY=args.company, APP_LANGUAGE=language, COMMITMENTS_SOURCE="saved")
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["DB_PATH"] = str(Path(tmp) / "try.db")
        settings = Settings.from_env()
        store = SqliteStore(settings.db_path, settings.owner_id)
        settings, _ = prepare_sample(settings, store, None)
        llm = build_llm(settings.llm_for("answerer"))
        answerer = LLMAnswerer(
            llm, RuleRetriever(store, settings.today, language), store, settings.today, args.prompt,
            settings.llm_for("answerer").context_tokens, language=language,
        )
        print(f"company={args.company} language={language} model={settings.llm_for('answerer').model} today={settings.today}")
        for question in questions:
            for run in range(1, args.repeat + 1):
                answer = answerer.answer(question["question"])
                print(f"\n=== {question['id']} (run {run}/{args.repeat}) — {question['question']}")
                print(f"[{len(answer.commitments)} commitments retrieved, degraded={answer.degraded}]")
                print(answer.text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
