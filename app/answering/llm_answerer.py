"""Answers a question with the LLM, using only the commitments it is given (the retriever's, or a fixed list in an evaluation)."""

from datetime import date
from pathlib import Path

from app.answering import Answer, Retriever
from app.answering.prompt import build_prompt, person_names
from app.config import Language
from app.llm import LLMClient, LLMError
from app.llm.tokens import fits_context
from app.models import Catalog, Commitment
from app.storage import Store

# What the answer says when the LLM could not answer, in the language the app is set to (`APP_LANGUAGE`).
DEGRADED_TEXTS: dict[Language, str] = {
    "es": "No pude generar la respuesta ahora. Estos son los compromisos relacionados con tu pregunta.",
    "en": "I could not generate the answer right now. These are the commitments related to your question.",
}
TOO_LONG_TEXTS: dict[Language, str] = {
    "es": (
        "Tu pregunta trae demasiados compromisos para leerlos todos juntos y no quiero responder con una parte. "
        "Estos son los relacionados con tu pregunta; probá preguntar por una persona o por una semana."
    ),
    "en": (
        "Your question brings too many commitments to read them all together and I do not want to answer with a part. "
        "These are the ones related to your question; try asking about one person or one week."
    ),
}
DEGRADED_TEXT = DEGRADED_TEXTS["es"]
TOO_LONG_TEXT = TOO_LONG_TEXTS["es"]


class LLMAnswerer:
    """Retrieves the commitments for a question and asks the LLM to answer from them."""

    def __init__(
        self,
        llm: LLMClient,
        retriever: Retriever,
        store: Store,
        today: date,
        prompt: Path | None = None,
        context_tokens: int | None = None,
        language: Language = "es",
    ) -> None:
        self._llm = llm
        self._retriever = retriever
        self._store = store
        self._today = today
        self._prompt = prompt
        self._context_tokens = context_tokens
        self._language = language

    def answer(self, question: str) -> Answer:
        """Retrieve the commitments for the question and answer from them (see `answer_from_commitments`)."""
        catalog = self._store.load_catalog()
        commitments = self._retriever.retrieve(question, catalog)
        return answer_from_commitments(
            self._llm, question, commitments, catalog, self._today, self._prompt, self._context_tokens, self._language
        )


def answer_from_commitments(
    llm: LLMClient,
    question: str,
    commitments: list[Commitment],
    catalog: Catalog | None,
    today: date,
    prompt: Path | None = None,
    context_tokens: int | None = None,
    language: Language = "es",
) -> Answer:
    """Return the LLM's answer to the question from the given commitments, whichever way they were chosen.

    If the call fails, comes back empty, or the prompt does not fit the context window (`context_tokens`, if known),
    return the commitments with `degraded` set; in the last case the LLM is not called. The prompt and the fallback
    texts are those of `language`.
    """
    people = person_names(catalog)
    text_prompt = build_prompt(question, commitments, catalog, today, prompt, language)
    if not fits_context(text_prompt, context_tokens):
        return Answer(TOO_LONG_TEXTS[language], commitments, degraded=True, people=people)
    try:
        text = llm.complete(text_prompt).strip()
    except LLMError:
        text = ""
    if not text:
        return Answer(DEGRADED_TEXTS[language], commitments, degraded=True, people=people)
    return Answer(text, commitments, degraded=False, people=people)
