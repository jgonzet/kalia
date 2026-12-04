# Synthetic dataset

Format of the files under `data/<company>/`, and of `data/companies.jsonl`. The reasons for each choice are in `docs/DECISIONS.md`; the question banks are in `docs/QUESTION_BANKS.md`. If a format changes, change it here first.

## Files

| File | Content |
|---|---|
| `company.json` | `id`, `name`, `description`, `language` (of the documents and questions: `es`, `en`), `user_id` (person id of the protagonist), `reference_date` (the "today" of the dataset), `held_out` (documents left out of the initial load: one, whose commitments change the answer of a Q2 or Q4 question, for Q5) |
| `people.jsonl` | one person per line: `id`, `company`, `name`, `role`, `area`, `level` (an integer, 1 the top), `reports_to` (a person id, `null` for the top) |
| `projects.jsonl` | one project per line: `id`, `company`, `name`, `description`, `status` (free text), `deadline` (`YYYY-MM-DD` or `null`) |
| `ORGCHART.md` | generated from the repo root by `uv run scripts/dataset/orgchart.py <company>` (without the argument, the single active company's); never edited by hand |
| `story.md` | background facts of the company and its projects |
| `expected/<document id>.json` | the answer key of one document |
| `documents/<document id>.md` | the texts: a metadata header plus free text |
| `extracted/<extraction id>.json` | a saved extraction made by a real LLM or flow |
| `questions.jsonl` | the acceptance questions with their expected answers |
| `demo_questions.json` | optional: a JSON list of 3 to 5 question texts the chat page offers as examples, in the company's `language`, naming its people |
| `retrieval_bank.jsonl`, `chat_bank.jsonl` | the question banks (`docs/QUESTION_BANKS.md`) |

Ids carry the company as prefix: `<company>-pNN` people, `<company>-jNN` projects, `<company>-NNNN` documents (unique across companies), `<document id>-cN` commitments.

## `data/companies.jsonl`

One line per company folder: `{"company": "<company>", "active": true|false}`, nothing else (the language is in `company.json`). It lists every company, and the active ones are the working set: what `check_dataset.py`, the CI and the scripts act on when no company is named on the command line, which always wins. A company that is not active is not checked on every change. Edited by hand; the app does not read it (the Docker image sets its own `SAMPLE_COMPANY`, which must be active: the Docker smoke test checks it).

## Adding a company

A company is a folder `data/<company>/`, `<company>` being the `id` of its `company.json`.
- The app loads it (`SAMPLE_COMPANY=<company>`) with `company.json`, `people.jsonl`, `projects.jsonl`, `documents/` and, with the default `COMMITMENTS_SOURCE=saved`, one file in `extracted/`.
- `check_dataset.py` also needs an `expected` file per document.
- A complete company also has `story.md`, `ORGCHART.md` and `questions.jsonl`; the banks are optional.
- It gets a line in `data/companies.jsonl`; `check_dataset.py` fails while it has none.

The order of the work is in the project's `CLAUDE.md` ("Synthetic dataset"). The generator writes in the company's `language`; `globex`, the English company, was translated from `lamanija` instead of generated: same commitments, but its own names and tone, not a literal translation.

## `story.md`

Pasted whole into every generation batch. A blockquote header states two rules: the facts below are true in every document and no document contradicts them or promises what its `expected` file does not assign; and before new documents are added, the facts they need are added here, with their date; then a section for facts that cross projects and one `## <project name> (<project id>)` per project, each with a situation paragraph and a list of dated facts (`- YYYY-MM-DD — text`). Headings are in the company's language (`## Empresa`, `Situación:`, `Hechos:`; `## Company`, `Situation:`, `Facts:`). Facts are true in every document.

## `expected/<document id>.json`

| Field | Content |
|---|---|
| `document_id`, `company`, `type` (`email`, `meeting`, `chat`), `date` | must match the document header |
| `participants`, `projects` | names as written in the catalog; participants include the user; projects may be empty |
| `author` | emails only: the sender |
| `brief` | one line on what the document is about (what the generator reads), and whether it is meant to be long |
| `extractions.commitments` | the commitments; no `extractions` key means "not annotated yet", an empty list "nothing to extract" |
| `mentions` | ids of commitments of earlier documents (a lower document id) that this text names without promising them again |
| `not_commitments` | a list of strings, each describing a phrase in the text that is not a commitment and why (conditionals, hypotheses): an extractor that returns them makes a false positive |

`author`, `mentions` and `not_commitments` are left out when they do not apply.

A commitment has `id`, `who`, `to_whom`, `what` (at least three words of four letters or more, for the chat judge: `docs/QUESTION_BANKS.md`), `due` (`YYYY-MM-DD` or `null`), `due_text` (the deadline as the text says it, or `null`; diagnosis only) and `project` (name or `null`). It exists only if the text shows the person accepting it (in an email, the reply is in the same document), and it is promised in one document only.

## `documents/<document id>.md`

```
---
id: lamanija-0004
type: email
date: 2026-09-17
participants: Lalo Landa, Seymour Skinner, Profesor Frink
---
<free text>
```

`participants` are catalog names separated by `, `.

## `extracted/<extraction id>.json`

What a real extraction produced, so the app starts without calling an LLM. Unlike `expected/` it has the model's errors. `scripts/operate/save_extraction.py` writes it from the answers of a manual extraction; `app/extraction/saved.py` reads it.

- Header: `id` (the file name, `<YYYYMMDD>-<slug>`), `company`, `model` (the text the chat page shows) and `date`.
- `documents` maps each document id to the extractor's answer as written: a list of `who`, `to_whom`, `what`, `due`, `project`, with names, not ids (loading assigns them as with a live extraction). A document with no commitments has `[]`.
- The app loads the newest file, the last by name; older ones stay as history.

## `questions.jsonl`

One question per line: `id` (`q<N>-<slug>`, such as `q1-lenny`), `version` (`v1`, then `v2`...), `acceptance` (`Q1` to `Q5`, from `docs/SPEC.md`), `question`, `expected` (the commitment ids of the answer after the initial load) and `after_held_out` (`null`, or `{"document": <id>, "expected": [...]}` once that document is ingested; Q5 only, repeating a Q2 or Q4 question on purpose). Each of Q1 to Q5 has one question or more (Q1 and Q3 one per person asked about). Answers follow the meaning of each term in `docs/QUESTION_BANKS.md`. A published question is never edited: a change is a new `version`. They do not cover every commitment; the `expected` files do.

## Generating documents

Claude Code writes the documents inside the repo from `data/generation/`: `base.md` (rules for every document), `types/<type>.md` (how each source type looks) and `fields/<field>.md` (what the text needs for each extracted field). For a batch:
1. Read those files, the catalog, `story.md` and the batch's `expected` files, plus each mentioned commitment and its text if written.
2. Write each `documents/<document id>.md` from its `expected` file.
3. Run `check_dataset.py --allow-pending`, then read every text against its `expected` file (each commitment there, worded with its `due_text`, nothing else promised) and report per document what looks odd.

## Checking the dataset

`uv run scripts/dataset/check_dataset.py [company ...]` (standard library only; `--allow-pending` accepts `expected` files without a document yet). Without a company it checks the active ones of `data/companies.jsonl`. It fails when:
- a folder of `data/` with a `company.json` is not listed in `data/companies.jsonl`;
- `company.json` has no `language`, its `id` is not the folder name, or its `user_id` or a `held_out` id does not exist;
- a person or project lacks a field of the table above, its id lacks the company prefix or its `company` differs, a `level` is not an integer, a `reports_to` is not a person, or a `deadline` is not a date or `null`;
- a document lacks its `expected` file or the other way round, the header disagrees with it (`id`, `type`, `date`, `participants`), its id or `company` is not the company's, or the user is not a participant;
- a name is not in the catalog, a commitment id is duplicated or not `<document id>-cN` (numbers may skip), `who`/`to_whom` is not a participant, `project` is not one of the document's, or a mention is not a commitment of an earlier document;
- `demo_questions.json` is not a list of 3 to 5 non-empty texts;
- a question of `questions.jsonl` lacks a field, its `acceptance` is not Q1 to Q5, an answer names a commitment that does not exist, or its `after_held_out` document is not held out;
- a bank's published answer changed (`docs/QUESTION_BANKS.md`).

It warns when a `due_text` is not in its text or a `what` is too short for the chat judge.
