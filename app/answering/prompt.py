"""Builds the answering prompt for one question and its retrieved commitments."""

from dataclasses import dataclass
from datetime import date
from pathlib import Path
from string import Template

from app.answering.ordering import ProjectGroup, due_state, group_by_project
from app.config import Language
from app.models import Catalog, Commitment

_PROMPTS_DIR = Path(__file__).resolve().parent.parent / "prompts"


@dataclass(frozen=True)
class PromptTexts:
    """The prompt file of one language and the words the app writes into it around the commitments."""

    template: Path
    no_project: str
    no_commitments: str
    no_due: str
    unknown_user: str


# The texts of the language the app is set to (`APP_LANGUAGE`), as the question rules are; the states are in `ordering.py`.
TEXTS: dict[Language, PromptTexts] = {
    "es": PromptTexts(_PROMPTS_DIR / "answer_question.md", "Sin proyecto", "(ninguno)", "ninguna", "la persona que pregunta"),
    "en": PromptTexts(_PROMPTS_DIR / "answer_question.en.md", "No project", "(none)", "none", "the person asking"),
}
PROMPT_PATH = TEXTS["es"].template
NO_PROJECT = TEXTS["es"].no_project


def person_names(catalog: Catalog | None) -> dict[str, str]:
    """Map each person's catalog id to the name; empty without a catalog."""
    return {p.id: p.name for p in catalog.people} if catalog else {}


def build_prompt(
    question: str,
    commitments: list[Commitment],
    catalog: Catalog | None,
    today: date,
    template: Path | None = None,
    language: Language = "es",
) -> str:
    """Return the full prompt: instructions, today's date, the commitments grouped by project, and the question.

    `template` is the file with the instructions; by default the one of `language`, others serve to compare prompts.
    """
    texts = TEXTS[language]
    people = person_names(catalog)
    groups = group_by_project(commitments, catalog)
    body = "\n\n".join(_group_text(g, people, today, language) for g in groups) or texts.no_commitments
    return Template((template or texts.template).read_text(encoding="utf-8")).substitute(
        user=catalog.user if catalog else texts.unknown_user,
        today=today.isoformat(),
        commitments=body,
        question=question,
    )


def _group_text(group: ProjectGroup, people: dict[str, str], today: date, language: Language) -> str:
    title = group.project.name if group.project else TEXTS[language].no_project
    return "\n".join([f"## {title}"] + [_line(c, people, today, language) for c in group.commitments])


def _line(commitment: Commitment, people: dict[str, str], today: date, language: Language) -> str:
    """One line of the list. It leaves out the id and the source document: the model must not show them, and they
    take about 40% of the tokens of a long list."""
    who = people.get(commitment.who_id, commitment.who_id)
    to_whom = people.get(commitment.to_whom_id, commitment.to_whom_id)
    due = commitment.due.isoformat() if commitment.due else TEXTS[language].no_due
    return f"{who} -> {to_whom} | {commitment.what} | {due} | {due_state(commitment, today, language)}"
