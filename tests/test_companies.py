import json
from pathlib import Path

import pytest

from scripts.companies import active_companies, read_companies, resolve_companies, resolve_company


def companies_file(tmp_path: Path, *lines: object) -> Path:
    """Write a companies file with one line per item (dicts as JSON, strings as they are) and return its path."""
    path = tmp_path / "companies.jsonl"
    path.write_text("\n".join(line if isinstance(line, str) else json.dumps(line) for line in lines) + "\n", encoding="utf-8")
    return path


GLOBEX_ON = {"company": "globex", "active": True}
LAMANIJA_ON = {"company": "lamanija", "active": True}
LAMANIJA_OFF = {"company": "lamanija", "active": False}


class TestRead:
    def test_the_repo_file_lists_every_company_with_its_flag(self) -> None:
        assert {e["company"] for e in read_companies()} == {"globex", "lamanija"}

    def test_blank_lines_are_skipped_and_the_order_is_kept(self, tmp_path: Path) -> None:
        path = companies_file(tmp_path, LAMANIJA_OFF, "", GLOBEX_ON)
        assert read_companies(path) == [LAMANIJA_OFF, GLOBEX_ON]

    @pytest.mark.parametrize(
        ("line", "message"),
        [
            ("{not json", "not valid JSON"),
            ({"company": "globex"}, "expected exactly the keys"),
            ({"company": "globex", "active": True, "language": "en"}, "expected exactly the keys"),
            ({"company": "globex", "active": "yes"}, "`active` true or false"),
            ({"company": "nowhere", "active": True}, "data/nowhere/company.json does not exist"),
        ],
    )
    def test_a_wrong_line_stops_the_script_and_says_which(self, tmp_path: Path, line: object, message: str) -> None:
        with pytest.raises(SystemExit, match=message):
            read_companies(companies_file(tmp_path, line))

    def test_a_company_listed_twice_stops_the_script(self, tmp_path: Path) -> None:
        with pytest.raises(SystemExit, match="listed twice"):
            read_companies(companies_file(tmp_path, GLOBEX_ON, GLOBEX_ON))

    def test_a_missing_file_stops_the_script(self, tmp_path: Path) -> None:
        with pytest.raises(SystemExit, match="does not exist"):
            read_companies(tmp_path / "companies.jsonl")


class TestWorkingSet:
    def test_only_the_active_companies_are_the_working_set(self, tmp_path: Path) -> None:
        assert active_companies(companies_file(tmp_path, GLOBEX_ON, LAMANIJA_OFF)) == ["globex"]

    def test_no_active_company_stops_the_script(self, tmp_path: Path) -> None:
        with pytest.raises(SystemExit, match="no company is active"):
            active_companies(companies_file(tmp_path, LAMANIJA_OFF))

    def test_names_on_the_command_line_win_over_the_file(self, tmp_path: Path) -> None:
        path = companies_file(tmp_path, GLOBEX_ON, LAMANIJA_OFF)
        assert resolve_companies(["lamanija"], path) == ["lamanija"]
        assert resolve_company("lamanija", path) == "lamanija"

    def test_without_names_the_checks_take_every_active_company(self, tmp_path: Path) -> None:
        assert resolve_companies(None, companies_file(tmp_path, GLOBEX_ON, LAMANIJA_ON)) == ["globex", "lamanija"]

    def test_a_one_company_script_takes_the_single_active_one(self, tmp_path: Path) -> None:
        assert resolve_company(None, companies_file(tmp_path, GLOBEX_ON, LAMANIJA_OFF)) == "globex"

    def test_a_one_company_script_asks_for_a_name_when_several_are_active(self, tmp_path: Path) -> None:
        with pytest.raises(SystemExit, match="name it on the command line"):
            resolve_company(None, companies_file(tmp_path, GLOBEX_ON, LAMANIJA_ON))
