# Question banks

Two files per company measure one stage each, with answers computed from the `expected` files by programs that do not import `app/`, so the answers never come from the code under test. How to run them and read their numbers is in the README ("Evaluate the retrieval", "Evaluate the chat"); the dataset format is in `docs/DATASET.md`.

| Bank | Measures | Spec | Builder |
|---|---|---|---|
| `retrieval_bank.jsonl` | whether the retrieval brings the commitments a question needs | `scripts/dataset/retrieval_bank_<company>.py` | `scripts/dataset/retrieval_bank.py` |
| `chat_bank.jsonl` | what the LLM does with a list of commitments already chosen | `scripts/dataset/chat_bank_<company>.py` | `scripts/dataset/chat_bank.py` |

Both are separate from `questions.jsonl`, the five acceptance questions answered end to end. Running both stages together is issue #21. Only `lamanija` has banks today.

Rules shared by both:
- Each question is a condition over one commitment (its `rule`, in words); the answer is every commitment of the `expected` files that meets it. Perfect extraction is assumed.
- A published question is never edited or removed: a changed one gets a new `version`, and the latest version of each `id` is the one measured. The builder stops when a published answer changes; `check_dataset.py` recomputes both banks and fails too.
- Whoever reviews a bank reads the rules, a line each, not the lists of ids.

## What each term means

The meaning every answer is computed with, in the banks and in `questions.jsonl`. A new term needs its row here first. Every commitment counts as open (V0 has no status). Terms are written in Spanish; the bank of `globex` asks the same questions in English ("this week", "next week", "my boss", "the boss of X", "with X", "I promised", "promised me", "involve"), with the same meaning.

| Term in a question | Answer |
|---|---|
| "hoy", "mañana" | `due` is the reference date, or the day after |
| "esta semana" | `due` from the reference date to six days later; overdue and undated ones are left out |
| "la semana que viene" / "la semana pasada" | seven to thirteen days after / seven days before to the day before the reference date |
| "este mes" | from the reference date to the end of its month; overdue ones left out |
| "vencidos" / "sin fecha" / "con fecha" | `due` before the reference date / `null` / not `null` |
| "el viernes" (a weekday) | the first date after the reference date with that weekday |
| "el 20 de octubre", "entre el 14 y el 16" | that date in the year of the reference date; a range includes both ends |
| "con X" | between the user and X, either direction |
| "le prometí a X" / "me prometió X" | `who` is the user and `to_whom` X / the other way round |
| "prometió X" / "le prometieron a X" | `who` is X / `to_whom` is X, with anyone |
| "involucran a X" | X is `who` or `to_whom`, user or not |
| "entre X y Y" | X and Y are the two parties, either direction |
| "¿qué tengo que hacer yo?" / "¿qué me deben?" | `who` is the user / `to_whom` is the user |
| "mi jefe", "mi superior" | the user's manager in the catalog, not higher levels |
| "el jefe de mi jefe", "el jefe de X" | that manager, then read as any person |
| "mis pares" / "la gente que me reporta" | "con X" for each person at the user's level with the same manager / whose manager is the user (empty if there is none) |
| "la gente de Arte" / "el área de Programación" | "con X" for each person of the area / `who` is anyone of the area |
| a name fitting two people ("Bouvier") | the answer for both |
| a person or project not in the catalog | empty answer (it tests that nothing is invented) |
| "ningún proyecto" | `project` is `null` |
| a topic ("presupuesto", "bugs") | `what` contains a word listed in the `rule`; a stand-in, topics are judgement |
| a question that narrows nothing | every commitment |

## Retrieval bank

Same format as `questions.jsonl` plus `category` and `rule`. Optional `known_gap`: the retrieval is known to lose commitments here and it is accepted for now, with the reason and an issue (`"why; issue #N"`). It is a status, so changing it needs no new version.

| Category | Angle | Questions |
|---|---|---|
| `person` | surname, first name, full name, lowercase, a typo, by role, in a chatty sentence, two people, a shared surname, someone unknown, a particle ("van") | 11 (`globex`: 12, adds an accented name) |
| `direction` | user to X, X to user, X to anyone, anyone to X, any with X, "involve" with a first-person word, "con"/"mi"/"me" that say nothing about direction, X and Y without the user, "mine", "owed to me" | 13 |
| `hierarchy` | the boss both ways, a synonym, the boss's boss, someone else's boss, peers, no reports | 7 |
| `date` | today, tomorrow, next and last week, this month, overdue, undated, a weekday, an exact date, a range, an empty day, "viene" that is not next week | 12 |
| `project` | full name, part of the name, none, unknown | 4 |
| `combination` | two or three filters at once (person, direction, boss, date, project) | 9 |
| `group` | people named by area | 2 |
| `topic` | what a commitment is about, alone and with a person | 3 |
| `open` | questions that narrow nothing | 2 |

### When a question fails

None is deleted for failing.
1. **Check the answer first.** If the `rule` is not what the question means, publish a new `version`.
2. **Commitments missing** (the LLM cannot recover them): fix the rule in `app/answering/retrieval.py` (a rule narrows only when it understands the phrase, `docs/DECISIONS.md`) with a unit test in `tests/test_retrieval.py` and, for a new rule, its mutation in `scripts/quality/checks/check_bank_sensitivity.py`; or declare a `known_gap` in its spec.
3. **Extra commitments** are not a failure: the chat discards them. They are measured and followed in the run log.

`evaluate_retrieval.py <company> --strict` must pass on every change (the CI runs it): no question loses commitments without a known gap. A known gap shows in every run and the run says when it passes.

### Adding questions

1. Find the angle in the table; a new angle is a new row.
2. Append a `Spec` to the company's spec, written as a user would type it, not to match what the retriever understands today.
3. Run `uv run scripts/dataset/retrieval_bank.py <company>`; if a published answer changed, give that question `version="v2"`.
4. Check that it discriminates: its answer must be smaller than without the filter it tests.
5. A new company needs its spec file with a `specs(ctx)` function.

Then measure with `evaluate_retrieval.py <company> --suite bank`.

### What it does not cover

- One person chose the questions, and the retriever was tuned after seeing where the bank caught it: it is now a development set. A fair measure needs questions written without looking at the rules.
- Names that are ordinary words ("Rosa") are not in the catalog; only particles ("van") are covered.
- Only `lamanija` has a bank: a retriever tuned to its names would pass.
- No weekend deadlines: a five-day week changes no answer (covered in `tests/test_retrieval.py`).
- Out of V0: negations, counts and comparisons, status ("¿cuáles ya cumplí?"), the user naming themselves.

`check_bank_sensitivity.py` breaks one rule at a time and checks that some question notices (README, "Check that the bank notices a broken rule"); `retrieval_bank.py` prints the people, projects and commitments no question reaches.

## Chat bank

Each line: `id`, `version`, `category`, `question`, `rule`, `noise_rules`, `needed` (ids the question needs) and `noise` (id of each commitment given anyway, mapped to why: opposite direction, same person with others, neighbouring week, another project). The lists cover the whole dataset, held-out document included: the LLM is handed a list, so when a document arrived does not matter (that is measured by question 5 and issue #21).

A question of the retrieval bank is reused by id with `reuse(...)`, so its rule lives in one place. The noise is a few kinds of commitment, each a condition, and a fixed share (8 by default) is taken evenly along each kind.

The list goes through `answer_from_commitments` (`app/answering/llm_answerer.py`) with the real prompt and LLM, and `scripts/quality/chat_judge.py` judges the answer with rules, no second LLM. A question belongs here only if the LLM can answer it from its prompt: the user's name, and each commitment's people, text, due date, state and project, plus today's date. It does not see the org chart, roles or areas.

| Category | Angle | Questions |
|---|---|---|
| `direction` | user to X, X to user, X to anyone, anyone to X, both ways, involving X, between two others, "yo" and "me" | 11 |
| `person` | surname, first name, lowercase, a typo, two people, a shared surname | 6 |
| `date` | today, tomorrow, this, next and last week, this month, overdue, undated, a weekday (today's too), an exact date, a range, a busy day | 12 |
| `hierarchy` | the boss, with no noise: it only measures that nothing is left out | 1 |
| `state` | "abiertos" includes overdue, overdue of mine, undated owed to me | 3 |
| `project` | full name, part of the name, none | 3 |
| `combination` | two or three filters, with noise that meets all but one | 9 |
| `topic` | judged by the words of `what`, alone and with a person | 4 |
| `open` | the whole list, no noise | 1 |
| `none` | nothing matches: unknown person or project, empty day, a pair with nothing between them | 4 |
| `volume` | the same question with no noise, 25 and all the rest, to see how the answer falls as the list grows | 4 |
| `language` | in English, without accents or question marks, very colloquial | 4 |
| `unanswerable` | what the list cannot answer: the right answer lists no commitment | 2 |

### What the judge needs from the dataset

The judge finds a commitment by the words of its `what` and a person by name, so the data keeps these properties (`check_dataset.py` warns about the first; the rest are on whoever writes):
- Every `what` has at least three words of four letters or more ("armar la lista de pendientes", not "ir a ver").
- A person is told apart by a name part of four letters or more; shorter parts ("Van") never name anyone, and a name that is an ordinary word ("Rosa") would match any line with that word.
- People sharing a surname are told apart only by first name; the surname alone names both and is not an error.
- Two commitments of the same people with nearly the same `what` and the same date can swap lines: avoid them or give them different dates.
- Dates are absolute in `expected/`; the judge reads `2026-10-06`, `6 de octubre`, `6 oct` and `06/10`.

### Adding questions

1. Find the angle in the table; a new angle is a new row.
2. Append a `ChatSpec` (or a `reuse(...)`) to the company's spec, as a user would type it, with the noise a retrieval could let through.
3. Run `uv run scripts/dataset/chat_bank.py <company>`; a changed published list asks for a new `version`.
4. Check that it discriminates: its noise is not empty unless the category says so.
5. A new company needs its spec file with a `specs(ctx, retrieval)` function.

### What it does not cover

It measures how the LLM filters and words a list of at most about 75 commitments, on this dataset; passing it does not mean the chat is tested.
- One person chose the questions; a batch written without seeing the rules or the prompt is part of issue #21.
- Questions that need the org chart or areas ("mis pares", "la gente de Arte"): the retrieval resolves them, not the LLM.
- Meaning with no word to look for: topics beyond their listed words, counts, comparisons, summaries, prioritisation.
- Lists of hundreds or thousands; data in other languages (the `language` questions only change the question).
- The judge is a heuristic for this data: a paraphrase sharing fewer than half of the four-letter words counts as left out and invented, two commitments in one line count as one, direction is read only on lines with an arrow, other date forms and nicknames are missed, and `1/2` in prose reads as a date. `invented` is an upper bound (about half were not inventions in the first runs). `check_chat_judge.py` shows what it tells apart; `evaluate_chat.py --show` lets you read the answers.
- `unanswerable` counts any listed commitment as extra, even a sensible offer.
- Instructions inside a commitment's text (issue #28), several-turn conversations, the extraction and the ingestion.
