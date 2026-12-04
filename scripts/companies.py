"""The companies of the project and its working set, read from `data/companies.jsonl`.

Each line is `{"company": <folder under data/>, "active": <bool>}`. The file lists every company that exists; the active
ones are the working set: what the scripts and the CI act on when no company is named. A company named on the command
line always wins over the file. The language of a company is not here: it is the `language` of its `company.json`.

The functions that resolve a company exit the script with a message (SystemExit) when the file or a company is wrong,
since they are meant to be called from a script's `main`.
"""

import json
from pathlib import Path
from typing import TypedDict

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
COMPANIES_FILE = DATA_DIR / "companies.jsonl"
ENTRY_KEYS = {"company", "active"}


class CompanyEntry(TypedDict):
    """One line of `data/companies.jsonl`."""

    company: str
    active: bool


def read_companies(path: Path = COMPANIES_FILE) -> list[CompanyEntry]:
    """Return every company of the file, in its order; exit if the file is missing, malformed or names a folder without `company.json`."""
    if not path.is_file():
        raise SystemExit(f"{path} does not exist: it lists the companies and which of them are active")
    entries: list[CompanyEntry] = []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError as exc:
            raise SystemExit(f"{path.name} line {number}: not valid JSON ({exc.msg})") from exc
        if not isinstance(record, dict) or set(record) != ENTRY_KEYS:
            raise SystemExit(f"{path.name} line {number}: expected exactly the keys {sorted(ENTRY_KEYS)}")
        if not isinstance(record["company"], str) or not isinstance(record["active"], bool):
            raise SystemExit(f"{path.name} line {number}: `company` must be a string and `active` true or false")
        if any(e["company"] == record["company"] for e in entries):
            raise SystemExit(f"{path.name} line {number}: {record['company']!r} is listed twice")
        check_company_exists(record["company"])
        entries.append(CompanyEntry(company=record["company"], active=record["active"]))
    return entries


def check_company_exists(name: str) -> None:
    """Exit unless `data/<name>/company.json` exists."""
    if not (DATA_DIR / name / "company.json").is_file():
        raise SystemExit(f"no company {name!r}: data/{name}/company.json does not exist")


def active_companies(path: Path = COMPANIES_FILE) -> list[str]:
    """Return the working set: the companies marked active, in the file's order; exit if there is none."""
    active = [e["company"] for e in read_companies(path) if e["active"]]
    if not active:
        raise SystemExit(f"no company is active in {path.name}: set `active` to true on one, or name one on the command line")
    return active


def resolve_companies(names: list[str] | None, path: Path = COMPANIES_FILE) -> list[str]:
    """Return the companies named on the command line if any, else the active ones.

    Named companies are returned as given, unchecked: each script keeps its own message for a company that does not exist.
    """
    if names:
        return list(names)
    return active_companies(path)


def resolve_company(name: str | None, path: Path = COMPANIES_FILE) -> str:
    """Return the company named on the command line if any (unchecked, as in `resolve_companies`), else the single active one; exit if several are active."""
    if name:
        return name
    active = active_companies(path)
    if len(active) > 1:
        raise SystemExit(
            f"{len(active)} companies are active in data/{path.name} ({', '.join(active)}) and this script works on one: "
            "name it on the command line"
        )
    return active[0]


def company_language(name: str) -> str:
    """Return the `language` of `data/<name>/company.json`."""
    return str(json.loads((DATA_DIR / name / "company.json").read_text(encoding="utf-8"))["language"])
