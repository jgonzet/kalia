"""Check that the documents and the expected files of a synthetic dataset agree, and that its retrieval bank and its chat bank still match them.

Usage: uv run scripts/dataset/check_dataset.py [company ...] [--allow-pending]

With no company it checks the active ones of `data/companies.jsonl` (the working set). Either way it also checks that
every company folder under data/ is listed in that file.

Formats are defined in docs/DATASET.md. Whether a text really contains each
commitment is not checked here: that stays a manual review.
"""

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))  # make `scripts` importable when this file is run by path

from scripts.quality.chat_judge import content_words  # noqa: E402
from scripts.dataset.chat_bank import check_company_chat_bank  # noqa: E402
from scripts.dataset.retrieval_bank import check_company_bank  # noqa: E402
from scripts.companies import read_companies, resolve_companies  # noqa: E402

DATA_DIR = ROOT / "data"
MIN_JUDGEABLE_WORDS = 3  # words of four letters or more a commitment's `what` needs for the judge of the chat to find it
COMMITMENT_ID = re.compile(r"^(?P<doc>.+)-c(?P<n>\d+)$")
HEADER_KEYS = ("id", "type", "date", "participants")
PERSON_KEYS = ("id", "company", "name", "role", "area", "level", "reports_to")
PROJECT_KEYS = ("id", "company", "name", "description", "status", "deadline")
QUESTION_KEYS = ("id", "version", "acceptance", "question", "expected", "after_held_out")
ACCEPTANCE = ("Q1", "Q2", "Q3", "Q4", "Q5")


def read_jsonl(path: Path) -> list[dict]:
    """Read a JSONL file into a list of records."""
    lines = path.read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def parse_document(path: Path) -> tuple[dict[str, str], str]:
    """Split a document into its header fields and its body text."""
    lines = path.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0].strip() != "---":
        raise ValueError("does not start with a '---' header")
    try:
        end = lines.index("---", 1)
    except ValueError:
        raise ValueError("header is not closed with '---'") from None
    header: dict[str, str] = {}
    for line in lines[1:end]:
        key, sep, value = line.partition(":")
        if not sep:
            raise ValueError(f"header line without ':': {line!r}")
        header[key.strip()] = value.strip()
    return header, "\n".join(lines[end + 1 :])


def check_expected(
    expected: dict,
    people: set[str],
    projects: set[str],
    earlier_commitments: set[str],
    errors: list[str],
) -> set[str]:
    """Check one expected file against the catalog; return its commitment ids."""
    doc_id = expected["document_id"]
    err = lambda msg: errors.append(f"{doc_id}: {msg}")  # noqa: E731
    participants = set(expected.get("participants", []))
    for name in participants - people:
        err(f"participant not in catalog: {name}")
    for name in set(expected.get("projects", [])) - projects:
        err(f"project not in catalog: {name}")
    ids: set[str] = set()
    for c in expected.get("extractions", {}).get("commitments", []):
        cid = c["id"]
        m = COMMITMENT_ID.match(cid)
        if not m or m["doc"] != doc_id:
            err(f"commitment id {cid} is not of the form {doc_id}-cN")
        if cid in ids:
            err(f"duplicate commitment id {cid}")
        ids.add(cid)
        for field in ("who", "to_whom"):
            if c[field] not in participants:
                err(f"{cid}: {field} {c[field]!r} is not a participant")
        if c["project"] is not None and c["project"] not in expected.get("projects", []):
            err(f"{cid}: project {c['project']!r} is not one of the document's projects")
    for mention in expected.get("mentions", []):
        if mention not in earlier_commitments:
            err(f"mention {mention} is not a commitment of an earlier document")
    return ids


def check_catalog(company: dict, people: list[dict], projects: list[dict], folder: str, errors: list[str]) -> None:
    """Check company.json and the catalog records against the format of docs/DATASET.md."""
    cid = company.get("id")
    if cid != folder:
        errors.append(f"company.json: id {cid!r} differs from the folder name {folder!r}")
    for kind, records, keys, prefix in (("person", people, PERSON_KEYS, f"{cid}-p"), ("project", projects, PROJECT_KEYS, f"{cid}-j")):
        for r in records:
            rid = r.get("id", "?")
            for key in keys:
                if key not in r:
                    errors.append(f"{kind} {rid}: missing `{key}`")
            if not str(rid).startswith(prefix):
                errors.append(f"{kind} {rid}: id does not start with {prefix}")
            if r.get("company") != cid:
                errors.append(f"{kind} {rid}: company {r.get('company')!r} is not {cid!r}")
    person_ids = {r.get("id") for r in people}
    for r in people:
        if not isinstance(r.get("level"), int):
            errors.append(f"person {r.get('id')}: `level` is not an integer")
        if r.get("reports_to") is not None and r["reports_to"] not in person_ids:
            errors.append(f"person {r.get('id')}: reports_to {r['reports_to']!r} is not a person")
    for r in projects:
        deadline = r.get("deadline")
        if deadline is not None and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(deadline)):
            errors.append(f"project {r.get('id')}: deadline {deadline!r} is not YYYY-MM-DD or null")
    if company.get("user_id") not in person_ids:
        errors.append(f"company.json: user_id {company.get('user_id')!r} is not a person")


def check_questions(path: Path, commitments: set[str], held_out: set[str], errors: list[str]) -> None:
    """Check the acceptance questions: their fields, and that every answer points to an existing commitment."""
    if not path.exists():
        return
    for q in read_jsonl(path):
        qid = q.get("id", "?")
        for key in QUESTION_KEYS:
            if key not in q:
                errors.append(f"question {qid}: missing `{key}`")
        if q.get("acceptance") not in ACCEPTANCE:
            errors.append(f"question {qid}: acceptance {q.get('acceptance')!r} is not one of Q1 to Q5")
        after = q.get("after_held_out")
        answers = list(q.get("expected", [])) + (list(after.get("expected", [])) if after else [])
        for cid in answers:
            if cid not in commitments:
                errors.append(f"question {qid}: {cid} is not a commitment of the expected files")
        if after and after.get("document") not in held_out:
            errors.append(f"question {qid}: after_held_out document {after.get('document')!r} is not in held_out")


def check_demo_questions(path: Path, errors: list[str]) -> None:
    """Check the optional `demo_questions.json`: a list of 3 to 5 non-empty texts."""
    if not path.is_file():
        return
    questions = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(questions, list) or not 3 <= len(questions) <= 5:
        errors.append("demo_questions.json: not a list of 3 to 5 questions")
    elif not all(isinstance(q, str) and q.strip() for q in questions):
        errors.append("demo_questions.json: a question is empty or not a text")


def check_company(company_dir: Path, allow_pending: bool) -> tuple[list[str], list[str]]:
    """Run every check for one company; return the error and warning messages."""
    errors: list[str] = []
    warnings: list[str] = []
    company = json.loads((company_dir / "company.json").read_text(encoding="utf-8"))
    if not company.get("language"):
        errors.append("company.json: missing `language` (the language of the company's documents, e.g. `en`)")
    people_records = read_jsonl(company_dir / "people.jsonl")
    project_records = read_jsonl(company_dir / "projects.jsonl")
    check_catalog(company, people_records, project_records, company_dir.name, errors)
    people = {p["name"] for p in people_records}
    projects = {p["name"] for p in project_records}
    user = next((p["name"] for p in people_records if p.get("id") == company.get("user_id")), None)
    held_out = set(company.get("held_out", []))
    expected_files = {p.stem: p for p in sorted((company_dir / "expected").glob("*.json"))}
    document_files = {p.stem: p for p in sorted((company_dir / "documents").glob("*.md"))}

    for doc_id in sorted(held_out - expected_files.keys()):
        errors.append(f"company.json: held_out {doc_id} is not a document")
    for doc_id in sorted(document_files.keys() - expected_files.keys()):
        errors.append(f"{doc_id}: document without expected file")
    if not allow_pending:
        for doc_id in sorted(expected_files.keys() - document_files.keys()):
            errors.append(f"{doc_id}: expected file without document")

    seen_commitments: set[str] = set()
    for doc_id, path in expected_files.items():
        expected = json.loads(path.read_text(encoding="utf-8"))
        if expected["document_id"] != doc_id:
            errors.append(f"{doc_id}: file name differs from document_id {expected['document_id']}")
        if not doc_id.startswith(f"{company.get('id')}-"):
            errors.append(f"{doc_id}: id does not start with {company.get('id')}-")
        if expected.get("company") != company.get("id"):
            errors.append(f"{doc_id}: company {expected.get('company')!r} is not {company.get('id')!r}")
        if user is not None and user not in expected.get("participants", []):
            errors.append(f"{doc_id}: the user {user!r} is not a participant")
        seen_commitments |= check_expected(expected, people, projects, seen_commitments, errors)
        for c in expected.get("extractions", {}).get("commitments", []):
            if len(content_words(c["what"])) < MIN_JUDGEABLE_WORDS:
                warnings.append(f"{c['id']}: `what` has fewer than {MIN_JUDGEABLE_WORDS} words of four letters or more, so the judge of the chat cannot tell it from others (docs/QUESTION_BANKS.md, \"What the judge needs from the dataset\")")

        if doc_id not in document_files:
            continue
        try:
            header, body = parse_document(document_files[doc_id])
        except ValueError as e:
            errors.append(f"{doc_id}: {e}")
            continue
        for key in HEADER_KEYS:
            if key not in header:
                errors.append(f"{doc_id}: header missing {key}")
        if header.get("id") != doc_id:
            errors.append(f"{doc_id}: header id is {header.get('id')!r}")
        for key in ("type", "date"):
            if header.get(key) != expected[key]:
                errors.append(f"{doc_id}: header {key} {header.get(key)!r} != expected {expected[key]!r}")
        header_people = [n.strip() for n in header.get("participants", "").split(",") if n.strip()]
        if sorted(header_people) != sorted(expected["participants"]):
            errors.append(f"{doc_id}: header participants differ from expected")
        if not body.strip():
            errors.append(f"{doc_id}: empty text")
            continue
        for c in expected.get("extractions", {}).get("commitments", []):
            if c["due_text"] and c["due_text"].lower() not in body.lower():
                warnings.append(f"{c['id']}: due_text {c['due_text']!r} not found in the text")
    check_questions(company_dir / "questions.jsonl", seen_commitments, held_out, errors)
    check_demo_questions(company_dir / "demo_questions.json", errors)
    errors += [f"retrieval bank: {problem}" for problem in check_company_bank(company_dir)]
    errors += [f"chat bank: {problem}" for problem in check_company_chat_bank(company_dir)]
    return errors, warnings


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("companies", nargs="*", help="company folders under data/ (default: the active ones of data/companies.jsonl)")
    parser.add_argument("--allow-pending", action="store_true", help="do not fail on expected files without a document yet")
    args = parser.parse_args()

    names = resolve_companies(args.companies)
    listed = {e["company"] for e in read_companies()}
    all_errors = [
        f"data/companies.jsonl: data/{p.parent.name}/ is not listed"
        for p in sorted(DATA_DIR.glob("*/company.json"))
        if p.parent.name not in listed
    ]
    for name in names:
        errors, warnings = check_company(DATA_DIR / name, args.allow_pending)
        all_errors += [f"[{name}] {e}" for e in errors]
        for w in warnings:
            print(f"[{name}] warning: {w}")
    for e in all_errors:
        print(e)
    print(f"{len(all_errors)} error(s)" if all_errors else "ok")
    return 1 if all_errors else 0


if __name__ == "__main__":
    sys.exit(main())
