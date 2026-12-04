# Progress archive

Entries moved out of [PROGRESS.md](PROGRESS.md), oldest first, unchanged.

## 2026-10-05 — Project skeleton, fake LLM, smoke test and CI

**Purpose:** give the project a place to live and a check that runs from the first line of code: the app starts in Docker, the LLM is replaceable, and CI never depends on Ollama or API keys.

**Input:** environment variables (names in `.env.example`, defaults in `app/config.py`): `LLM_BACKEND` (`real`/`fake`), `LLM_BASE_URL`, `LLM_MODEL`, `LLM_API_KEY`, `REFERENCE_DATE`, `DB_PATH`.

**Output:** a FastAPI app with `GET /health` (`{"status": "ok", "llm_backend": ...}`); two LLM clients behind one interface; a smoke test; a Docker image and compose file; a CI workflow. No extraction, storage, retrieval or chat yet.

**Logic:**
1. `Settings.from_env()` reads the environment; unset or empty variables fall back to defaults. `REFERENCE_DATE` sets "today"; unset means the system date.
2. `build_llm(settings)` returns `FakeLLM` (fixed text, ignores the prompt) or `OpenAICompatibleLLM` (OpenAI-compatible endpoint, Ollama by default; failures and empty answers raise `LLMError`).
3. `create_app()` builds the app with the chosen LLM. Run with `uvicorn app.main:create_app --factory`.
4. `scripts/smoke_test.py` starts the service as a separate process with `LLM_BACKEND=fake`, checks `/health`, checks the fake LLM answers through `build_llm`, and shuts the service down.
5. The ingestion, extraction, storage and answering modules only define typed `Protocol` interfaces. `app/models.py` defines `Document`, `Catalog`, `Person`, `Project` and `Commitment`.

**Important assumptions:**
- The app runs in a container; Ollama runs on the host and is reached as `host.docker.internal` (set in the Dockerfile). Ollama must listen on an address the container can reach.
- The SQLite path points to a Docker volume (`kalia-db`); no SQLite code exists yet.
- The smoke test does not exercise the LLM through the app, because nothing in the app uses the LLM yet.
- The CI workflow has not run on GitHub yet; its action versions were taken from the latest releases and are unverified.

**Location:** `app/`, `scripts/smoke_test.py`, `scripts/check_llm.py`, `Dockerfile`, `compose.yaml`, `.github/workflows/ci.yml`, `.env.example`, `pyproject.toml`.

**Tests:** `uv run scripts/smoke_test.py` passes locally. `docker build` and `docker compose up` work, and `scripts/check_llm.py` got an answer from `qwen2.5:14b` inside the container. No unit tests.

— Resolved 2026-10-05: unit tests for `Settings.from_env` added (`tests/test_config.py`) and run in CI.

— Resolved 2026-10-05: CI ran green on main after pinning setup-uv to v10.2.0. Closed #1.

## 2026-10-07 — Synthetic catalog for La Manija Games

**Purpose:** fix the fictional company that every later piece of the dataset (expected commitments, generator prompts, documents) refers to, and the layout those pieces will live in.

**Input:** none; the content was designed with the project owner. The layout and formats come from `docs/PLAN.md`.

**Output:** `data/lamanija/` with `company.json` (name, description, `user_id` of the protagonist), `people.jsonl` (12 people), `projects.jsonl` (4 projects) and `ORGCHART.md` (a table of the org chart). No code in the app reads these files yet.

**Logic:**
1. The company is an indie game studio, La Manija Games. People have role, area, `level` (1 = CEO, 2 = directors, 3 = everyone else) and `reports_to`. The protagonist is Lalo Landa, a Producer who reports to the Director of Production; his hierarchy and boss are derived from `reports_to`, as the SPEC requires.
2. Names are The Simpsons characters with their Latin American dubbing names, 6 women and 6 men, to keep the catalog fun without losing a realistic structure.
3. Projects (Choripixels, Motocrotos Adventures, Jimboland, Turrokiller) have status and a deadline each, between 2026-11-13 and 2027-02-26, so the acceptance question about "due this week" can have deadlines before, within and after the reference week.
4. `scripts/orgchart.py` regenerates `ORGCHART.md` from `people.jsonl`; the table is never edited by hand.
5. Catalog format and ids: see "Synthetic catalog as per-company JSONL files" in `docs/DECISIONS.md`.

**Important assumptions:**
- Catalog values (roles, statuses, descriptions) are in Spanish; keys are in English.
- The company slug `lamanija` is the prefix of every id and will be the prefix of the document ids (`lamanija-NNNN`).
- `level` is only an integer where 1 is the top; nothing consumes it yet.
- `ORGCHART.md` is a table because a Mermaid diagram rendered too small to read.
- The names are copyrighted characters; this is fine in a private repo and should be reviewed with `/prep-public` before making it public. The Latin American dubbing names were written from memory and not verified.
- The deadlines are chosen relative to a reference date that is not set yet (decided in #5).

**Location:** `data/lamanija/`, `scripts/orgchart.py`.

**Tests:** none. `company.json` and both JSONL files parse, every `reports_to` points to an existing person, and `user_id` points to an existing person (one-off check, not saved as a script; the permanent check is #6).

**Issues:** closed #2.

— Resolved 2026-10-07: the reference date is 2026-10-12 and lives in `company.json` (`reference_date`), set in #5.

## 2026-10-07 — Expected commitments, story and acceptance questions for La Manija Games

**Purpose:** fix, before any text exists, what each of the 25 documents must contain and what the chat must answer, so the generator prompts (#6) and the documents (#7) are written from a single reference.

**Input:** the catalog from the previous entry and the acceptance questions of `docs/SPEC.md`.

**Output:** in `data/lamanija/`: `story.md` (background facts), `expected/lamanija-0001..0025.json` (25 files, 75 commitments, 15 mentions, 3 non-commitments), `questions.jsonl` (11 concrete questions, version `v1`), and `reference_date` and `held_out` in `company.json`. No app code.

**Logic:**
1. `story.md` lists per project a situation and dated facts that no document may contradict. Its header states the rule.
2. Each `expected` file first got the document frame (type, date, participants, projects, author for emails, one-line `brief`) so coverage could be checked: Lalo in all 25, Smithers (his boss) in 13, Burns in 3 meetings, every project in at least 4 documents.
3. Then the commitments were filled in for all 25: who, to whom, what, absolute `due`, the original `due_text`, and project. Deadlines are spread around the reference date 2026-10-12: 25 overdue, 16 in the week 12–18/10, 20 later, 14 undated. A commitment is promised in one document only; other documents may name it (`mentions`) without promising it again.
4. `questions.jsonl` was computed from the `expected` files with the rules in the decision "Acceptance questions as a versioned JSONL". `lamanija-0025` is held out: question 5 has the answer before and after ingesting it.
5. Formats and coverage targets are in `docs/PLAN.md` section 12. Decisions: "One story file per company, pasted whole into every generation batch", "The dataset defines the reference date", "Expected files carry commitment ids, raw deadline text and negative cases" and "Acceptance questions as a versioned JSONL with fixed answer rules".

**Important assumptions:**
- 9 emails, 8 meetings, 8 chats; the meetings 0012 and 0023 are the long ones (up to about 1200 words, 7 and 8 commitments).
- Turrokiller has 34 commitments, Choripixels 12, Motocrotos 16, Jimboland 9: the studio's priority is the festival demo, so the dataset is not balanced between projects.
- The festival has costs (participation budget); the catalog says nothing about it, it was invented for the story.
- A commitment exists only if the text shows the person accepting it, so in emails with commitments from others the reply is inside the same document.
- A missing `extractions` key means "designed, not annotated"; an empty list means "annotated, nothing to extract".
- Four commitments have a `due_text` that cannot be resolved to a date ("todos los viernes", "apenas lo configure"); two depend on another dated fact ("dos semanas antes de la revisión del prototipo"). They are on purpose the hardest cases.
- Whether the local model resolves relative deadlines or tells a mention from a new promise is not verified; the data is what will measure it.

**Location:** `data/lamanija/` (`story.md`, `expected/`, `questions.jsonl`, `company.json`), `docs/PLAN.md` section 12.

**Tests:** none saved. One-off checks, not kept as a script: every due date is a weekday, every mention points to a commitment of an earlier document, names match the catalog, relative deadlines were checked by hand against each document's date. The questions were computed by a throwaway script. The permanent check is `check_dataset.py` (#6).

**Issues:** closed #5. Opened #8.

— Resolved 2026-10-07: the formats named in Logic step 5 and Location now live in `docs/DATASET.md` instead of `docs/PLAN.md` section 12; the rules for extending the dataset are in the "Synthetic dataset" section of `CLAUDE.md`.

## 2026-10-09 — Generator prompts and dataset check script

**Purpose:** have, before any document exists, the instructions the generator follows and a check that keeps each document tied to its `expected` file, so the 25 documents (#7) can be written and validated in one pass.

**Input:** the files of `data/lamanija/` from the previous entries; the documents, once they exist.

**Output:** `data/generation/` (`base.md`, `types/{email,meeting,chat}.md`, `fields/commitments.md`), `scripts/check_dataset.py`, and in `docs/DATASET.md` the header syntax of the documents and the sections "Generating documents" and "Checking the dataset". No documents yet, no app code.

**Logic:**
1. The documents are written by Claude Code inside the repo (not by an external chatbot, which `docs/PLAN.md` sections 1, 2 and 8 still describe as the original design; section 13 replaces it). It reads `base.md`, the file of the document's type, `fields/`, the catalog, `story.md` and the `expected` files, and writes `documents/<id>.md`. The steps are in `docs/DATASET.md`.
2. `base.md` holds the rules for every document and points to `types/` and `fields/`; a new source type or a new extracted field is a new file in those folders. The rules for commitments, `mentions` and `not_commitments` live in `fields/commitments.md` only.
3. `check_dataset.py` (standard library only) compares each document with its `expected` file and the catalog: matching ids, type, date and participants, names in the catalog, commitment ids and mentions, and the text hash. What it checks is listed in `docs/DATASET.md`.
4. `--stamp` writes the text hash into the `expected` file and is the only case where the script changes files. `--allow-pending` lets `expected` files without a document pass while the batches are being written.
5. Decision recorded: "The synthetic documents are committed to the repo". The header syntax is a refinement of "Documents: free-text body plus a metadata header".

**Important assumptions:**
- The hash is the SHA-256 of the text after the header, stripped at both ends; the header is compared field by field instead.
- A `due_text` missing from its text is a warning, not an error, because wording may differ in case or spacing.
- An `expected` file without a document is an error unless `--allow-pending` is given.
- `data/generation/` is written in Spanish, like `story.md` and the documents it produces.
- No rules to vary the structure of the documents: the 25 texts may look alike. Known limitation of the dataset.
- The same model designed the `expected` files and writes the texts, so the texts may be easier to extract than real ones.
- The script is not in CI and nobody runs it automatically; `CLAUDE.md` tells whoever works on the dataset to run it.

**Location:** `data/generation/`, `scripts/check_dataset.py`, `docs/DATASET.md`, `docs/PLAN.md` section 13.

**Tests:** `uv run scripts/check_dataset.py --allow-pending` gives `ok` on the 25 `expected` files. The checks on documents (header, hash, `due_text`) have not run because no document exists yet; the first batch of #7 is their first real test. No unit tests.

**Issues:** closed #6. Opened #9.

## 2026-10-09 — The 25 synthetic documents of La Manija Games

**Purpose:** have the input for testing extraction, storage, retrieval and chat: 25 texts whose commitments are known in advance and checked.

**Input:** the files of `data/lamanija/` (`story.md`, catalog, `expected/`), `data/generation/` and `data/generation/session_prompt.md` (prompt v0, given to the generating session with the ids of the batch).

**Output:** `data/lamanija/documents/lamanija-0001.md` to `lamanija-0025.md` (9 emails, 8 meetings, 8 chats; `lamanija-0025` is the held-out one) and the `text_sha256` filled in all 25 `expected` files. `check_dataset.py` gives `ok` without `--allow-pending`. No app code.

**Logic:**
1. A generating Claude Code session wrote each batch following "Generating documents" in `docs/DATASET.md`, ran `check_dataset.py --allow-pending` and reported anything odd per document. It did not stamp or commit. Decision recorded: "One Claude Code session generates the documents, another reviews and accepts them".
2. This session read all 25 texts against their `expected` files: commitments present with the `due_text` wording and not as a list, `mentions` named without a new promise, `not_commitments` present, weekdays and relative deadlines matching the calendar, nothing contradicting `story.md` or earlier texts. Decision recorded: "Review checks the answer key against the text, not the text against a clean ideal".
3. After each batch passed, `--stamp` filled in the hashes. No text needed changes after review.
4. The prompt is kept as a versioned file. Decision recorded: "The generator prompt is a versioned file; new versions go above the old ones".

**Important assumptions:**
- Batches were 5 (0001–0005), 11 (0006–0016) and 9 (0017–0025), not five of five.
- Prompt v0 was edited once, before the last batch, to add "re-read the existing documents before writing"; batches 1 and 2 ran without that step, so "v0" is not the same text in all three.
- Facts that appear in the texts but not in `story.md`, and that no document contradicts: the festival confirms participation after receiving the status report, its PC is unknown, Choripixels has no enemies yet, a temporary animator may join Turrokiller.
- The two long meetings (0012, 0023) have about 700 and 630 words, below the "up to about 1200" of `docs/SPEC.md`.
- Phrases an extractor could read as extra commitments were left in on purpose (e.g. "Tranqui, va a estar" in 0021, "eso lo anoto" in 0023).
- Known limitations carried over from the previous entry: texts may look alike in structure, and may be easier to extract than real ones (same model designed the `expected` files and wrote the texts). In this batch the commitments often repeat the `what` of the `expected` file almost word for word.

**Location:** `data/lamanija/documents/`, `data/lamanija/expected/`, `data/generation/session_prompt.md`. Commit `b45145c`.

**Tests:** `uv run scripts/check_dataset.py` gives `ok` on the 25 documents. Every text was read by hand. The semantic check (does an extractor find these commitments) is #8.

**Issues:** closed #7. Opened #10.

## 2026-10-09 — Dataset loaded into SQLite

**Purpose:** get the 25 documents and the catalog into the app's storage, through the same path a real incoming document will use, so extraction (#8) has something to read.

**Input:** `data/lamanija/` (`company.json`, `people.jsonl`, `projects.jsonl`, `documents/*.md`); `DB_PATH` and the new `OWNER_ID` (default `local`) from the environment; a document body for `POST /documents`.

**Output:** a SQLite file with the tables `documents`, `people`, `projects` and `catalog_meta`; `uv run scripts/load_dataset.py lamanija` loads the catalog and 24 documents; `POST /documents` ingests one more. No commitments table and no extraction yet.

**Logic:**
1. `DatasetSource` reads the company directory, parses each document header and text into a `Document`, and skips the ids in `held_out`.
2. `load_dataset` saves the catalog and sends every document through `ingest_document`, the single entry point to storage.
3. `SqliteStore` saves by id with replace, so loading twice or posting the same document twice leaves one row.
4. `POST /documents` takes a normalized document and calls the same `ingest_document`; it is how `lamanija-0025` is added after the initial load.
Decisions recorded: "One ingestion path for every source; the dataset is an adapter" and "Storage settings live in `compose.yaml`, not in the Dockerfile".

**Important assumptions:**
- `Person` and `Project` now carry the catalog `id` (the dataset links people by id).
- `OWNER_ID` comes from the environment, not from the dataset's `user_id`.
- The schema is created when the store is opened; there are no migrations.
- `participants` is stored as JSON in one column.
- `save_catalog` deletes and rewrites the whole catalog of the owner, so a second company loaded with the same `OWNER_ID` would replace the first.
- `POST /documents` has no authentication (V0 is single-user and local).
- `data/` is excluded from the Docker image (`.dockerignore`), so the loader does not find the dataset inside the container until #9.

**Location:** `app/storage/` (`__init__.py`, `sqlite.py`), `app/ingestion/` (`__init__.py`, `dataset.py`), `app/main.py`, `app/models.py`, `app/config.py`, `scripts/load_dataset.py`, `scripts/smoke_test.py`, `Dockerfile`, `compose.yaml`. Commit `8c43f03`.

**Tests:** `uv run scripts/smoke_test.py` loads 24 documents, reloads without duplicating, posts `lamanija-0025` twice and expects 25. The Docker image builds and the database file is writable inside the container. No unit tests.

**Issues:** closed #10. Opened #11, #12, #13.

## 2026-10-09 — Extraction pipeline and manual Claude Code backend

**Purpose:** have an extractor whose model is interchangeable, and a way to run it with Claude Code from an external session, since there is no paid API and local models are not part of the final solution.

**Input:** a stored `Document` and the `Catalog`; for the manual flow, the stored documents (after `scripts/load_dataset.py`) and an answer file.

**Output:** `build_prompt`, `parse_response`/`parse_items` and `LLMExtractor` in `app/extraction/`; the prompt `app/prompts/extract_commitments.md`; `scripts/manual_extraction.py` with `export` (writes `requests/batch-NN.md`) and `import` (validates an answer file and prints a report). The commitments are not stored yet.

**Logic:**
1. `build_prompt` fills the prompt file with the catalog (names, roles, projects), the document and its date. The file holds the response contract.
2. `LLMExtractor` sends it with `LLMClient.complete` and passes the answer to `parse_response`; invalid items are logged and left out.
3. `export` builds one prompt per stored document, in batches of 8 by default; the owner gives a batch to an external session opened outside the repo and saves its answer as `responses/batch-NN.json`.
4. `import` checks every item against the contract and builds `Commitment` objects with ids `<document id>-cN`; it reports problems, documents missing from the answer and ids that are not stored documents.
Decisions recorded: "Extraction is three pieces: build the prompt, call the model, parse the answer", "The response contract is a list of five fields; ids are assigned by the app" and "The manual Claude Code backend works on self-contained request files, outside the repo".

**Important assumptions:**
- The reference date is not in the prompt: relative deadlines are resolved against the document date.
- `who` and `to_whom` are checked against the catalog, not against the document's participants.
- An extra key in an item is ignored and reported; a missing key leaves the item out.
- The default batch size is 8 and is a parameter of `export`.
- `import` validates but does not store: `CommitmentStore` has no SQLite implementation until #11.
- The three real batches were run once (72 commitments valid, 0 problems). That only says the answers follow the contract, not that they are the right commitments; that is #8. If the prompt or the contract changes, the batches have to be run again.
- `LLMExtractor` has no caller in the app yet.

**Location:** `app/extraction/` (`prompt.py`, `parse.py`, `llm_extractor.py`, `manual.py`), `app/prompts/extract_commitments.md`, `scripts/manual_extraction.py`. Commit `3495401`.

**Tests:** manual: export on the 24 stored documents, an import with one valid and one invalid item, and the three real batches imported with 0 problems. No unit tests.

**Issues:** closed #12. Opened #14.

## 2026-10-09 — Commitments table in SQLite

**Purpose:** give extracted commitments somewhere to be stored, so extraction (#14, #8) and retrieval can persist them.

**Input:** a document id and the list of `Commitment` extracted from it.

**Output:** rows in a new `commitments` table of the same SQLite file as documents and catalog; `list_commitments()` returns them as `Commitment`. Nothing calls these methods yet: `scripts/manual_extraction.py import` still only validates.

**Logic:**
1. `SqliteStore` creates the `commitments` table (and an index on owner + document) on open, like the other tables; every row carries `owner_id`.
2. `save_document_commitments(document_id, commitments)` deletes that owner's rows for the document and inserts the new list, in one transaction.
3. `list_commitments()` returns all of the owner's commitments ordered by id; dates are stored as ISO text, `due` and `project` may be null.
4. `scripts/smoke_test.py` gained `check_commitments`: re-saving does not duplicate, `due` round-trips, saving an empty list clears the document.

**Important assumptions:**
- Replace-per-document semantics: see "Saving a document's commitments replaces everything stored for that document" in `docs/DECISIONS.md`.
- The `Store` protocol does not include `CommitmentStore`; whoever first needs both (#14) decides.
- No foreign key to `documents`: commitments can be saved for a document id that is not stored.

**Location:** `app/storage/sqlite.py`, `scripts/smoke_test.py`.

**Tests:** smoke check only; no unit tests yet (#13).

**Issues:** closed #11.

## 2026-10-09 — Extraction on ingestion and commitments stored by catalog id

**Purpose:** connect extraction to storage, so commitments reach the `commitments` table both for new documents and for the answers already obtained with Claude.

**Input:** `POST /documents` (same body as before); `responses/batch-NN.json` files through `scripts/manual_extraction.py import`.

**Output:** `POST /documents` now answers `{"id", "stored", "extracted"}`. Commitments are stored with catalog ids (`who_id`, `to_whom_id`, `project_id`). Importing the three real batches gives 72 commitments.

**Logic:**
1. `POST /documents` stores the document (`ingest_document`), then `extract_and_store` loads the catalog, calls the extractor and saves the result with `save_document_commitments`.
2. If the LLM call fails or there is no catalog, it logs and returns False: the document stays, stored commitments are untouched, the response says `extracted: false`.
3. `create_app` gets an `extractor`; by default only the real backend builds one. See "Extraction runs after the document is stored; if it fails, the document stays" and "Only the real backend extracts on ingestion; `create_app` takes an optional extractor" in `docs/DECISIONS.md`.
4. `parse` validates the model's names against the catalog and translates them to ids. See "Commitments store catalog ids, not names".
5. `manual_extraction.py import` validates an answer file and saves each processed document's valid commitments; re-importing replaces them.

**Important assumptions:**
- The manual import saves directly and does not go through `extract_and_store`: the answer already exists.
- `Store` now includes `CommitmentStore`.
- If the catalog repeated a name, it would resolve to the last id; names are unique in the dataset.
- An import with problems still stores the valid commitments of each document and replaces what it had; the problems are printed.
- The initial load (`load_dataset.py`) does not extract: the real dataset's commitments come from `import`.

**Location:** `app/extraction/run.py`, `app/extraction/parse.py`, `app/main.py`, `app/storage/`, `scripts/manual_extraction.py`, `scripts/smoke_test.py`.

**Tests:** smoke checks with a stub extractor (stores, and keeps the document when it fails); a real import of the three batches into a temporary database (72 commitments, same count after re-importing). Correctness of the extracted commitments is not checked (#8). No unit tests yet (#13).

**Issues:** closed #14.

## 2026-10-09 — Extraction evaluation against the expected files and an ordered manual flow

**Purpose:** know whether the commitments extracted (not just validated) match the answer key of the dataset, and make the manual extraction path a sequence that says its own next step.

**Input:** the SQLite database (`DB_PATH`, `OWNER_ID`) and `data/<company>/expected/*.json`; for the manual flow, `requests/` and `responses/`.

**Output:** `evaluate_extraction.py` prints a table per document (worst first), the detail of documents with errors and totals, and can save everything as JSON (`--out`). On the real 24 documents with the three Claude batches: 70 of 73 expected matched (recall 96%), 2 extra of 72 (precision 97%), due correct 68/70, project correct 69/70. `manual_extraction.py status` prints where the manual flow stands and the next command; `import` accepts several files.

**Logic:**
1. Each `expected` file is read with names translated to catalog ids.
2. Per document, extracted and expected commitments are paired in two passes: same people and due date, then same people with another due date (a match with a wrong due date). Ties go to the most similar `what`.
3. Unpaired expected ones are MISSING and unpaired extracted ones are EXTRA.
4. Totals add up the counts of all documents, so a document with few commitments does not weigh like one with many and documents with none do not divide by zero.
5. Procedure to repeat it (one database per model, JSON per run): README, "Evaluate the extraction". See "The extraction evaluation is a standalone script, not part of the app" in `docs/DECISIONS.md`.

**Important assumptions:**
- Only documents that are stored and annotated are evaluated; the held-out one is skipped until it is ingested.
- `not_commitments` are free prose and are not matched automatically; the report counts the extra commitments of documents that have them and prints the phrases.
- The three errors found (0023, 0015, 0007) were not yet checked against the texts: they can be the model's or an ambiguous `expected`.
- `due_text` is not used.
- No command extracts the whole dataset with the real backend, and runs are compared by hand from the JSON files.

**Location:** `scripts/evaluate_extraction.py`, `scripts/manual_extraction.py`, `README.md` ("Evaluate the extraction").

**Tests:** run by hand on the real database and on a temporary one (`--doc`, `--out`, unknown document, `status` in each state); smoke test still passes. No unit tests (#13).

**Issues:** closed #8 (its chat half moved to #16).
Opened #15 (extract a whole dataset with the real backend), #16 (evaluate chat answers), #17 (retrieval), #18 (chat).

## 2026-10-15 — Rule-based retrieval and the retrieval bank

**Purpose:** pick, from the stored commitments, the ones a question needs, and know how well that is done, apart from the chat (which does not exist yet) and from the extraction.

**Input:** a question as text; the stored commitments and the catalog. For the measurement: `data/<company>/expected/`, `retrieval_bank.jsonl` and `questions.jsonl`.

**Output:** `RuleRetriever.retrieve(question) -> list[Commitment]`; a bank of 58 questions in 9 categories for `lamanija`; `scripts/evaluate_retrieval.py` (counts per category and total, a log of each run in `runs/metrics.jsonl`); `scripts/evaluate_extraction.py` now writes its runs to the same log (`--model` names the model); `scripts/check_bank_sensitivity.py`. On the 13 acceptance questions the retrieval gets everything and nothing else. On the bank (75 measurements, some taken after the held-out document) it loses no commitment, with precision 27%, against 16% for the baseline that returns everything. Nothing in the app calls `retrieve` yet (#18).

**Logic:**
1. `find_filters` reads the question text: it recognises a person (full name, or a name part no one else shares), turns "jefe de X" and "jefe de mi jefe" into that person's manager, "mi jefe" into the user's, and "esta semana" or "la semana que viene" into a date range. Any other week gets no date filter.
2. A person means "the commitments shared with the user" only if the question speaks of the user ("con", "tengo", "mi", "me", "yo", "prometí", "debo"); otherwise it means any commitment of theirs. "Involucr..." always means any.
3. The filters are applied in Python over `list_commitments()`: people joined with OR, people and dates with AND. Without any filter, or without a catalog, every commitment is returned. See "The rule-based retrieval narrows only when it understands the phrase; otherwise it widens" and "Retrieval is one replaceable function; the first version is rules over the question text".
4. The bank (`scripts/retrieval_bank.py` and `scripts/retrieval_bank_<company>.py`) defines each question as a condition over one commitment and computes its correct answer from the `expected` files, before and after the held-out document, without importing `app/`. `check_dataset.py` recomputes it and fails if a published answer changes. See "The answers of the retrieval bank are computed from conditions..." and "The retrieval has its own bank of questions...".
5. `evaluate_retrieval.py` builds a temporary database from the `expected` files, runs the retriever on every question and counts missing and extra commitments ("The retrieval is measured on a database built from the `expected` files..."). `--retriever all` measures the baseline and `--strict` fails if a question loses commitments without declaring a `known_gap`.
6. `check_bank_sensitivity.py` breaks one rule of the retriever at a time, in memory, and checks that some question notices; 15 of 16 mutations are noticed, the other one (a week one day shorter) cannot be with this dataset, which has no weekend deadlines.

**Important assumptions:**
- The first version of the rules, measured on the bank, lost 35 commitments; the three changes that brought it to 0 were made after seeing which questions failed, so the bank is now a development set, not a fair exam of the rules. Questions written without looking at the rules are still needed to measure them fairly.
- The meaning of every term the dataset did not define ("hoy", "mañana", "este mes", "con X", "mis pares", an ambiguous surname = both people, and so on) was chosen while writing the bank; they are in `docs/DATASET.md`.
- The user is found in the catalog by name (`Catalog.user` holds the name, not the id). A surname shared by two people picks no one, silently, and the result gets wider.
- The list of words that refer to the user is short. A phrase without them gives a wider result, never a narrower one.
- The retrieval loads every commitment into memory and filters in Python.
- The bank supports one held-out document, like `questions.jsonl`; the latest version of each question id is the one measured.
- The retrieval and the baseline are measured on the `expected` commitments, so extraction errors are out of this measurement.
- `check_bank_sensitivity.py` patches names inside `app/answering/retrieval.py`; a refactor that renames them breaks it until it is updated.
- The four reference runs at commit `17fdd83` are in `runs/metrics.jsonl`; the earlier ones, marked `*`, were made on uncommitted code during development.
- A logged extraction run names its model by hand (`--model`), and its prompt hash is that of the prompt file at evaluation time, not necessarily the one that made the commitments.
- The CI does not run `check_dataset.py` or `evaluate_retrieval.py --strict` yet; that is the owner's call.

**Location:** `app/answering/` (`__init__.py`, `retrieval.py`), `scripts/` (`evaluate_retrieval.py`, `evaluate_extraction.py`, `run_log.py`, `retrieval_bank.py`, `retrieval_bank_lamanija.py`, `check_bank_sensitivity.py`, `check_dataset.py`), `data/lamanija/retrieval_bank.jsonl`, `tests/` (`test_retrieval.py`, `test_retrieval_bank.py`, `test_evaluate_retrieval.py`, `test_evaluate_extraction.py`), `pyproject.toml`, `README.md`, `docs/DATASET.md`, `docs/DECISIONS.md`. Commits `5f61efe`, `830de17`, `3d2fa3c`, `588f2e0`, `17fdd83` and `d7eabc1`.

**Tests:** 55 unit tests (`uv run pytest`): the rules of the retriever with made-up data, the engine that computes the bank's answers with a made-up company, and the measurement. `check_dataset.py`, the smoke test and `evaluate_retrieval.py --strict` pass. The `known_gap` path was exercised only with made-up results: no question of the bank uses it yet.

**Issues:** closed #17 and #20 (#20 was opened and closed within this work, its question absorbed by the bank).
Opened #19 (replace the JSONL run log with MLflow), #21 (report retrieval and answer metrics together), #22 (interpret the question with the LLM), #23 (questions written independently of the rules), #24 (store the user's id in the catalog).

— Updated 2026-10-15, after an audit of this work: three rules misread common phrases and now narrow only for what they understand ("¿Qué viene esta semana?" was read as next week, "van a vencer" as Milhouse Van Houten, and any "con" as being with the user: "¿Qué prometió Frink con el presupuesto?" lost 2 of Frink's 5 commitments). The bank has 61 questions (three were added for those cases), the sensitivity check 19 mutations of which 18 are noticed, and there are 92 unit tests. The scripts no longer crash outside a git repository, on a dataset whose catalog does not match its expected files, or on an unknown company, and `evaluate_extraction.py` does not log a run that evaluated nothing.

— Resolved 2026-10-15: the CI now runs `check_dataset.py` and `evaluate_retrieval.py --strict --no-log` after the unit tests.

— Updated 2026-10-15: #23 (questions written independently of the rules) was merged into #21, which will run them through the retrieval and the chat together.

— Updated 2026-10-15: the words that make a person mean "shared with the user" were narrowed after measuring them: "mi", "mis" and "yo" no longer count (no effect on the bank) and "me" counts only with a verb of promising or owing in the third person ("¿Me podés decir qué prometió Frink?" lost 2 of Frink's 5 commitments). The bank has 63 questions, the sensitivity check 21 mutations of which 20 are noticed, and there are 94 unit tests.

## 2026-10-15 — Audit of the retrieval work and its fixes

**Purpose:** look for inconsistencies, holes and conflicts in the retrieval work of the same day, fix them, and leave the checks running on their own.

**Input:** the seven commits from `5f61efe` to `1c45285`: the retriever, the bank, the evaluation scripts and the run log.

**Output:** a retriever that no longer narrows on phrases it misreads; evaluation scripts that report a problem instead of crashing; a bank of 63 questions (5 added); a sensitivity check of 21 mutations, 20 noticed; 94 unit tests; and a CI that runs `check_dataset.py` and `evaluate_retrieval.py --strict --no-log`. On the bank (82 measurements) the retrieval loses no commitment and has 29% precision, against 16% for the baseline that returns everything; the 13 acceptance questions are exact.

**Logic:**
1. The audit re-derived 29 of the first 58 answers of the bank from the raw `expected` files (no difference), tried about twenty phrases and junk text on the retriever, and forced the failure of each script by hand (no git, a catalog that does not match the `expected` files, an unknown company, an empty evaluation, a corrupt log line).
2. It found four things the rules misread, each now a question of the bank: a part of a name that is an ordinary word ("van" picked Milhouse Van Houten), "viene" in "¿Qué viene esta semana?" taken as next week (and "la semana del 19" as this week), any "con" taken as "with the user" ("¿Qué prometió Frink con el presupuesto?" lost 2 of 5), and "mi", "yo" and a request with "me" taken as words about the user ("¿Me podés decir qué prometió Frink?" lost 2 of 5). The fix follows "The rule-based retrieval narrows only when it understands the phrase; otherwise it widens", refined twice.
3. The scripts: the run log writes the commit as `unknown` outside git and skips a corrupt line; `check_dataset.py` and `retrieval_bank.py` answer with a message when the catalog does not match or the company does not exist; `evaluate_extraction.py` logs nothing when nothing was evaluated; the records of the bank and of the questions are TypedDicts and the `type: ignore` comments are gone.
4. The sensitivity check follows the new rules of the retriever and found, by itself, that nothing in the bank covered the "van" fix: that is how the questions were added.
5. The CI runs the two checks ("The CI runs the dataset check and the strict retrieval evaluation").

**Important assumptions:**
- A name that is also an ordinary word ("Rosa", "Pilar") cannot be told from the person with rules; the catalog has none. It stays open (#22).
- The bank was used again to adjust the rules, so it is still not a fair exam; the questions written independently of the rules are now part of #21 (they were #23).
- The bank cannot notice a week one day too short, because no commitment of the dataset is due on a weekend; a unit test covers it.
- The verbs that make "me" mean the user ("me prometió", "me deben", "me entregó", …) are a finite list; any other verb leaves the result wider.
- The CI workflow was not parsed by a tool; its steps were run one by one in a clean clone.
- A record written to `runs/metrics.jsonl` during the audit was removed; the older records marked `*` come from uncommitted code.

**Location:** `app/answering/retrieval.py`, `scripts/` (`check_bank_sensitivity.py`, `check_dataset.py`, `evaluate_extraction.py`, `evaluate_retrieval.py`, `retrieval_bank.py`, `retrieval_bank_lamanija.py`, `run_log.py`), `data/lamanija/retrieval_bank.jsonl`, `tests/` (`test_retrieval.py`, `test_retrieval_bank.py`, `test_evaluate_retrieval.py`, `test_run_log.py`), `.github/workflows/ci.yml`. Commits `8dee384`, `d6a5381`, `13f8f98`, `154d70a`, `659d70f`, `d37212d`.

**Tests:** 94 unit tests; `check_dataset.py`, the smoke test, the Docker build and `evaluate_retrieval.py --strict` pass, also in a clean clone; the sensitivity check notices 20 of 21 mutations. Sample of the bank re-derived by hand as said above.

**Issues:** closed #23 (opened earlier today; merged into #21, which now includes its questions).
Opened #25 (add commitments due on a weekend to the dataset).

## 2026-10-16 — Chat that answers from the retrieved commitments

**Purpose:** close the flow documents -> grounded answers: a question in a chat is answered by an LLM using only the commitments the retriever brings, and the quality of those answers can be measured.

**Input:** a question of 1 to 1000 characters sent to `POST /chat`; a database with the catalog, the extracted commitments and the reference date of the dataset; `LLM_BASE_URL`, `LLM_MODEL`, `LLM_API_KEY` and, optionally, `REFERENCE_DATE`.

**Output:** a page at `GET /`; `POST /chat` answers `{answer, degraded, commitments}` (the commitments with names, not ids); the table `dataset_meta`; and `scripts/evaluate_chat.py`, which measures the answers.

**Logic:**
1. The rule retriever (see "Retrieval is one replaceable function...") brings the candidate commitments. `ordering.py` groups them by project, orders them and labels each one atrasado, pendiente or sin fecha ("The code orders and labels the commitments...").
2. `prompt.py` fills `app/prompts/answer_question.md`, written in Spanish ("The model is spoken to in Spanish..."), with the user's name, "today", the grouped list and the question; each line has only who -> to whom, what, the date and the state. The prompt says what a commitment is, who the user is, that the list may have extras and extraction mistakes, to keep what answers the question, and has one worked example. The catalog is read once per question and handed to the retriever.
3. `LLMAnswerer` sends it to the LLM. If the call fails or comes back empty, the response is marked `degraded` and carries the retrieved commitments ("`Answerer.answer` returns an `Answer`...").
4. "Today" is taken on every question from `REFERENCE_DATE`, the date stored by the loader, or the system date ("Today is `REFERENCE_DATE`, else...").
5. `evaluate_chat.py` runs the acceptance questions through all this on a copy of a database, pairs the needed commitments by content (not by id) and counts how many appear in each answer.
Also, the SQLite store now closes its connection after every operation (it only committed before).

**Important assumptions:**
- Measured on 2026-10-16 with `qwen2.5:14b`, the answers contain 84 and 91 of about 140 needed commitments in two runs (about 62%) with the final prompt, while the retriever brought almost exactly what each question needs. The way there, same questions: English prompt 72 to 81; Spanish with `vencido` 71 and 67; Spanish with `atrasado` 82 and 85; without the ids on the lines 91 and 84; temperature 0 changed nothing. Pasted by hand into Claude, an early prompt gave 15 of 15 on "my boss". So the limit today is the local model, not the design; the model is configuration (`LLM_MODEL`).
- "The answer contains a commitment" is a heuristic (half of the words of its `what`); it does not notice a changed person or date. The numbers move by about five of 140 between runs of the same prompt, because the LLM runs at the server's temperature.
- The question is trimmed and must have 1 to 1000 characters (`MAX_QUESTION_CHARS`): an empty question would bring every commitment.
- The worked example in the prompt uses the real user's name and an invented person ("Zeta"), so it does not contradict the question when the user changes.
- The lines of the prompt leave out the commitment id and the source document: the model must not show them and they took about 40% of the tokens. A question that brings all 72 commitments is now 3903 tokens, under Ollama's 4096 window with little room (#27 stays open).
- `atrasado` only says the date passed; V0 has no status.
- A database loaded before this has no stored reference date, so it uses the system date until `load_dataset.py` runs again. — Resolved 2026-10-17: the stored date was removed; "today" is `REFERENCE_DATE` or the system date ("Today is `REFERENCE_DATE`, else the system date").
- The page was not tried in a browser; only the server side is tested. It shows the text as the model writes it, so Markdown marks appear raw, and it lists the commitments only when the response is `degraded`.
- The extraction prompt is still in English and was not touched (see the decision on Spanish). The text of the commitments goes into the prompt as it is (#28).
- The answering prompt accepts another file (`--prompt` of the script) so versions can be compared without touching the app's.

**Location:** `app/answering/` (`__init__.py`, `ordering.py`, `prompt.py`, `llm_answerer.py`), `app/prompts/answer_question.md`, `app/static/chat.html`, `app/main.py`, `app/config.py` (`resolve_today`), `app/storage/` and `app/ingestion/dataset.py` (reference date), `scripts/evaluate_chat.py`, `scripts/evaluate_extraction.py` (`pair_expected`), `scripts/smoke_test.py`. Commits `ed4a8df`, `8f0dc45`, `94fc9e5`, `053a566`, `3976df3`, `fee57a4`, `974c3eb`.

**Tests:** 181 tests in the repo: `tests/test_answering.py` (ordering, state, prompt, answerer, endpoint, limits, "today"), `tests/test_evaluate_chat.py` (heuristic, pairing, a full evaluation with stub LLMs, the database is not written), `tests/test_reference_date.py`, `tests/test_sqlite_store.py` (connections are closed). Several of them were checked by breaking the code on purpose. The smoke test calls the running service for `/chat`. The numbers above come from `scripts/evaluate_chat.py` against the real model.

**Issues:** closed #18. Opened #26 (audit the extractor in depth), #27 (the silent cut of long prompts), #28 (instructions hidden in documents), #29 (the chat's "today" in databases loaded before the reference date was stored). #16 and #21 stay open: the script is a first, heuristic measurement.

## 2026-10-17 — Extraction of a whole dataset with the real LLM, and the first measurement of local models

**Purpose:** be able to measure a local model on the extraction without feeding the documents one by one to `POST /documents`, and know how far the local models are from the manual Claude flow.

**Input:** a company dataset (`data/<company>/`) or a database that already has its documents and catalog; `LLM_BASE_URL`, `LLM_API_KEY` and `--model` (default `LLM_MODEL`).

**Output:** `scripts/extract_dataset.py`, which fills in a database with the commitments of every document and prints one line per document (commitments, seconds) and the documents whose LLM call failed (exit code 1). `scripts/evaluate_extraction.py` then measures it as before.

**Logic:**
1. New database: loads the catalog and the documents of the dataset (held-out ones excluded), and refuses to write into a file that exists so runs do not mix. With `--existing` it takes the documents already in the database (it needs the catalog) and replaces their commitments.
2. For each stored document it calls `extract_and_store` with an `LLMExtractor`: the same code `POST /documents` runs. The script adds the loop and nothing else.

**Important assumptions:**
- Measured on 2026-10-17 on `lamanija` (73 expected commitments, English prompt, server temperature). Reference is the manual Claude flow: 70 matched, recall 96%, precision 97%, due 68/70. `qwen2.5:14b`, two runs: 37 and 39 matched (recall 51% and 53%), precision 92% and 80%, due 21/37 and 22/39. `llama3.1` 8B: 37 matched, precision 59%. `llama3.2` 3B: 17 matched, due 3/17. The three models failed in the same ways: whole documents with nothing extracted, short names ("Burns") that are not in the catalog and so are discarded, relative dates wrong more than half of the time. The causes were not investigated (the 4096-token cut of Ollama, #27, was not ruled out); that belongs to #26.
- The runs are in `runs/metrics.jsonl` under the model names `<model>-en`; the databases and JSON are in `runs/` (git-ignored).
- The English prompt was kept on purpose; translating it is noted in #26.
- Only Ollama was tried; another OpenAI-compatible endpoint should work by changing the variables.
- No tests: it is a development tool, by decision of the owner.

**Location:** `scripts/extract_dataset.py`, `README.md` ("Evaluate the extraction", "Known limitations"). Commit `23cb9e4`.

**Tests:** none for the script. Tried by hand in the three cases (new database, `--existing` on a loaded database, a dead endpoint, a missing database, a company with an existing file).

**Issues:** closed #15.

## 2026-10-17 — "Today" without a date stored in the database

**Purpose:** fix #29: a database loaded before the reference date was stored answered with the system date without any sign, and the stored date was a second place for "today" that could be missing. Now there is one: `REFERENCE_DATE`, else the system date.

**Input:** `REFERENCE_DATE` (`YYYY-MM-DD`, optional) from the shell, `.env` or `.env.secrets`; the project's `.env` was created with `REFERENCE_DATE=2026-10-12`, the `reference_date` of `data/lamanija/company.json`.

**Output:** `Settings.today` is `REFERENCE_DATE` or `date.today()`, read on every question in `POST /chat`. The table `dataset_meta`, `ReferenceDateStore` and `Settings.resolve_today` are gone, and `load_dataset` no longer saves a date. The Docker image carries `app/` and `scripts/check_llm.py` only.

**Logic:**
1. `Settings.from_env()` first calls `load_env_files()`, which puts the `KEY=value` lines of `.env` and `.env.secrets` (project root) into `os.environ` without replacing variables already set, so `uv run` scripts see the same file Docker Compose passes to the container.
2. `current_answerer()` in `app/main.py` asks `settings.today` on each question, so a server running past midnight does not keep the old day.
3. The evaluation scripts do not use this: they read `reference_date` from `company.json` to compute the expected answers, so the dataset's date and `REFERENCE_DATE` are two copies of the same value that nothing keeps equal (noted in `.env`/`.env.example`).
Decisions recorded: "Today is `REFERENCE_DATE`, else the system date" (replaces the 2026-10-16 one, now in `DECISIONS_ARCHIVE.md`), "Env files are loaded by the app's own code" and "The Docker image carries only `scripts/check_llm.py`".

**Important assumptions:**
- Variables already set in the shell win over the files; missing files are skipped; a value may be wrapped in single or double quotes and lines without `=` are ignored.
- The tests set `ENV_FILES` to `()` so they do not read a developer's real `.env`.
- Databases that had `dataset_meta` (four in `runs/`) had the table dropped by hand; `kalia.db` and the Docker volume never had it. A leftover table in another file is harmless: nothing reads it.
- `.env.secrets` is read by the scripts but not passed by `compose.yaml` to the container (listed in the README's known limitations; Ollama needs no key).
- "This week" is still seven days from today; Monday to Friday is #30.

**Location:** `app/config.py`, `app/main.py`, `app/ingestion/dataset.py`, `app/storage/__init__.py`, `app/storage/sqlite.py`, `Dockerfile`, `.env.example`, `README.md`, `docs/SPEC.md` (the line on the reference date). Commits `a6149b5` and `f96c79a`.

**Tests:** 173 tests pass. `tests/test_reference_date.py` was removed with the code it tested; `tests/test_config.py` covers the system-date fallback and the env files (the environment wins over the file); `tests/test_answering.py` checks the chat uses `REFERENCE_DATE`. By hand: the rebuilt image gives 2026-10-12 with the `.env` and the system date without it, and `docker compose run --rm app python scripts/check_llm.py` still answers.

**Issues:** closed #29. Opened #30 (make "this week" end on Friday).

## 2026-10-17 — Context window of the LLM: set by the app, and the chat degrades when the prompt does not fit

**Purpose:** work on #27: with Ollama's default window (4096 tokens) a question that brings many commitments built a prompt Ollama cut without telling anyone, and the answer looked normal. Now the app sets the window and does not send a prompt that would not fit.

**Input:** `LLM_BACKEND` (`ollama` by default, `openai_compatible`, `fake`), `LLM_BASE_URL` (optional) and `LLM_CONTEXT_TOKENS` (optional), from the shell, `.env` or `.env.secrets`.

**Output:** `OllamaLLM` (`app/llm/ollama.py`), a client of Ollama's native `/api/chat` that sends `options.num_ctx`. `Settings.base_url` and `Settings.context_tokens` resolve the defaults per backend. `LLMAnswerer` takes `context_tokens` and, when the prompt is estimated not to fit, answers with `degraded=True`, the new `TOO_LONG_TEXT` and the retrieved commitments, without calling the LLM. `LLM_BACKEND=real` no longer exists (it fails at startup with the list of valid values).

**Logic:**
1. `Settings.context_tokens` is `LLM_CONTEXT_TOKENS` if set; otherwise 10240 for `ollama` and `None` for the other backends.
2. `build_llm` builds `OllamaLLM(base_url, model, context_tokens)` for `ollama`, which sends it as `num_ctx` on every request, or the previous `/v1` client for `openai_compatible`. The same value goes to `LLMAnswerer` (`create_app` and `evaluate_chat.py`), so the window the server runs with and the limit the app checks cannot differ.
3. `LLMAnswerer.answer` builds the prompt and asks `fits_context` (`app/llm/tokens.py`): estimated tokens (characters / 3) against the window minus 5%. No window means it fits. If it does not fit, the chat returns the commitments with the "too many commitments" text.
4. Why the second client and not `/v1`, and what was rejected: "Ollama gets its own client, and the context window is set by the app".

**Important assumptions:**
- 10240 is the largest window at which `qwen2.5:14b` ran entirely on the 12 GB GPU of the development machine (11.4 GB; 12288 sent 5% to the CPU; measured with `/api/ps`). Another GPU or model needs another value.
- 3 characters per token comes from 3.07 to 3.19 measured on `qwen2.5:14b` with the answering prompt; another model may tokenize Spanish differently.
- The window is shared by the prompt and the answer, and the answer's room is not reserved: only the prompt is checked.
- The default URL depends on the backend: `http://localhost:11434` for `ollama` (the Dockerfile no longer ends it in `/v1`) and `http://localhost:11434/v1` for `openai_compatible`. A `.env` with `LLM_BASE_URL` ending in `/v1` needs `LLM_BACKEND=openai_compatible`.
- With `openai_compatible` the app cannot make the server use a window, so it checks only if `LLM_CONTEXT_TOKENS` is set.
- `OllamaLLM` uses `urllib` from the standard library: no new dependency.
- `scripts/check_llm.py` asks `/api/ps` for the window of the loaded model and fails if it is not the configured one.
- `scripts/extract_dataset.py` now builds its client with `build_llm`, so it follows `LLM_BACKEND`; with `fake` it no longer calls a real model.
- The id and the source document were already out of each prompt line (commit `974c3eb`); that alone left "¿Qué prometí?" at about 3900 tokens.

**Location:** `app/llm/ollama.py`, `app/llm/tokens.py`, `app/llm/__init__.py`, `app/config.py`, `app/answering/llm_answerer.py`, `app/main.py`, `scripts/check_llm.py`, `scripts/extract_dataset.py`, `scripts/evaluate_chat.py`, `scripts/smoke_test.py`, `Dockerfile`, `.env.example`, `README.md`. Commit `0fd3ebd`.

**Tests:** 173 tests pass (`tests/test_config.py` only changed its invalid-backend value). `scripts/smoke_test.py` has a new check: with `LLM_CONTEXT_TOKENS=50` the chat is `degraded` and the LLM is not called, with a large window it is called. By hand against `qwen2.5:14b`: `scripts/check_llm.py` answers and reports a window of 10240; a chat on a database of 49 commitments answers normally and degrades with a window of 1000. Not covered: `OllamaLLM` has no test of its own, and the estimate is not checked against another model.

**Issues:** closed #27.

## 2026-10-20 — Chat bank: measuring what the LLM does with a list that is already chosen

**Purpose:** work on #16. The chat was measured with the five acceptance questions through the real retriever, counting words, so a wrong answer could not be traced to a stage and a changed person or date went unseen. Now the LLM is measured alone, on a bank of its own, with a judge that checks people and dates.

**Input:** `data/<company>/chat_bank.jsonl` (generated, 64 questions for `lamanija`), the `expected` files, the answering prompt and a real LLM (`LLM_MODEL`, `--model`).

**Output:** `answer_from_commitments` (`app/answering/llm_answerer.py`); `scripts/chat_bank.py` and `scripts/chat_bank_lamanija.py` (the bank and its conditions); `scripts/chat_judge.py` (the judge) and `scripts/check_chat_judge.py` (checks it); `scripts/evaluate_chat.py` rewritten; `app/prompts/answer_question.history.md`; a warning in `check_dataset.py`; a new CI step. First baseline, `qwen2.5:14b` with the prompt as it stands, four runs: 365, 370, 383 and 384 of 564 needed commitments said (about 66%), 34 to 38 noise commitments said, 5 to 7 lines with a wrong person or direction, at most one wrong date; the three degradation checks pass.

**Logic:**
1. A question of the bank is a condition over one commitment (`rule`) and some kinds of noise, each also a condition. `chat_bank.py` applies them to the `expected` files and writes the ids of `needed` and `noise`; the noise is a fixed pick, evenly spaced, of at most 8. It reuses the conditions, the context and the questions of the retrieval bank (`retrieval_bank.py`), so a rule lives in one place. `check_dataset.py` recomputes the file and fails if a published list changed. See "The chat bank reuses the engine and the questions of the retrieval bank, and adds the noise".
2. `evaluate_chat.py` builds the commitments from the `expected` files, gives each question's list to `answer_from_commitments` (the code the chat runs after it retrieves: prompt, context check, failure handling) and judges the answer. See "The chat is measured by handing it a list, not by running the retriever".
3. `chat_judge.py` splits the answer into lines, matches each commitment given with the line that shares at least half of its four-letter words (people and date break ties), and then checks the two people, the direction when the line has an arrow, and the due date. A line that names a person and has an arrow or a date but matches nothing is `invented`. See "The answers to the chat are judged with rules, not with a second LLM".
4. Three checks run apart from the bank: the LLM raises, comes back empty, or the prompt does not fit; the chat must return `degraded` with the fixed text and the commitments. If every answer is degraded, the script says the LLM did not answer, exits 1 and logs nothing.
5. Each run is logged with the stage `chat_bank`, apart from the old `chat` runs, whose metrics are not comparable. The reason behind each measured change of the prompt goes in the history file next to it (`app/prompts/answer_question.history.md`).

**Important assumptions:**
- Every list of the chat bank is that of the whole dataset, the held-out document included, and no question is run twice (`@before` and `@after`): 25 of the 64 questions would have run twice (101 runs instead of 64) and the LLM is handed a list either way. Whether an answer reflects a document ingested later depends on ingestion and retrieval, so it is for question 5 of the acceptance questions and #21. My choice, not discussed beforehand.
- The history of the answering prompt is a file next to it, with one row per measured change (date, commit, prompt hash, what changed and why, result), and the README points to it. A `--note` on each run was left out because `runs/` is not in git, and the README because its paragraph grew with every test and mixed history with instructions.
- The judge is a heuristic written for the answers seen so far. `invented` is an upper bound: of nine lines read, at least three were not inventions. A paraphrase with fewer than half of the words is counted as left out and as invented. The limits are in `docs/DATASET.md` ("What the bank does not cover" and "What the judge needs from the dataset"); #33 is about the count of invented.
- 64 questions: 44 from the retrieval bank (those the LLM can decide from its prompt) and 20 new. Questions that need the org chart, roles or areas are out, except "¿Qué compromisos tengo con mi jefe?", which has no noise and only measures that nothing is left out.
- The noise is up to 8 commitments split evenly between its kinds (`DEFAULT_NOISE_SIZE`); the volume questions use 0, 25 and all. For "este mes" the noise is only overdue commitments from earlier months, because "este mes" means from today to the end of the month (`docs/DATASET.md`).
- The numbers move between runs of the same prompt: 19 of 564 in four runs, most of it in a few long lists; 29 of the 64 questions gave the same count in three runs. The first run used the judge before the fix for two people who share a surname, and the noise of "este mes" was changed after the four runs.
- `check_chat_judge.py` uses a company made up inside the script, so it depends on no dataset and runs in the CI; `tests/test_chat_judge.py` covers the parts of the judge.
- The judge does not import `app/`, so what it measures does not depend on the code under test.
- `check_dataset.py` warns when the `what` of a commitment has fewer than 3 words of four letters or more. No commitment of `lamanija` does.
- The acceptance questions are no longer run by `evaluate_chat.py`; they belong to the end-to-end evaluation (#21). Question 5 (the answer after a new document) is measured nowhere today.
- A local run of the whole bank takes about 7.5 minutes on `qwen2.5:14b`. Its cost on an API is #31.

**Location:** `app/answering/llm_answerer.py`, `scripts/chat_bank.py`, `scripts/chat_bank_lamanija.py`, `scripts/chat_judge.py`, `scripts/check_chat_judge.py`, `scripts/evaluate_chat.py`, `scripts/check_dataset.py`, `data/lamanija/chat_bank.jsonl`, `app/prompts/answer_question.history.md`, `.github/workflows/ci.yml`, `README.md`, `docs/DATASET.md`. Commits `ecf2cbd`, `cd45fac`, `71a623a`, `7f17efd`.

**Tests:** 220 tests pass (173 before): `tests/test_chat_judge.py` (parts of the judge), `tests/test_chat_bank.py` (noise, records, comparison with the published file), `tests/test_answering.py` (`answer_from_commitments`), `tests/test_evaluate_chat.py` rewritten. `check_chat_judge.py` sees its 19 cases and the CI runs it; the code was broken on purpose to check that the tests and the cases notice. By hand: four runs against `qwen2.5:14b` and nine answers read against the judge's verdict, which found the fix for the shared surname.

**Issues:** closed #16. Opened while working on it, apart from this unit: #31 (tokens sent by the evaluations), #32 (reorganize `scripts/`) and #33 (the count of invented commitments).

## 2026-10-21 — Unit tests for the LLM settings per task, the Claude client and the latency script

**Purpose:** keep from breaking, without anything failing, three pieces added with #38 that had only been tried by hand with scripts that were not kept (#44). The rule that a task with a variable of its own inherits nothing is the one that protects a key from reaching another provider.

**Input:** none; the tests run without a real key, Ollama, a GPU or the network.

**Output:** 37 tests in three files, no change in `app/` or `scripts/`: `tests/test_llm_settings.py` (17), `tests/test_llm_clients.py` (5) and `tests/test_measure_latency.py` (10).

**Logic:**
1. `test_llm_settings.py` clears every LLM variable from the environment and checks `Settings.from_env` and `llm_for`: the defaults of Ollama, the task that inherits nothing from the default, one table of incomplete configurations (each must name the variable to set), the invalid numbers, the misspelled variable names and the settings of `anthropic` without an address and with the key out of the `repr`.
2. `test_llm_clients.py` starts an HTTP server in a thread that imitates `POST /v1/messages` and points the SDK at it with `ANTHROPIC_BASE_URL`. It checks a normal answer (and the request sent), one table of answers that must become `LLMError` (cut at `max_tokens`, declined, empty, 401, 429, 500, none showing the key), and that `timeout_seconds` reaches the three clients.
3. `test_measure_latency.py` imports the script and uses an LLM that reports tokens like Ollama does, with `nvidia-smi` and the machine description replaced. It checks the percentile, the fingerprint of the questions, where the questions come from, the timer around the LLM, `measure` (also with a failing LLM) and the report, which it reads for the numbers it must show.

**Important assumptions:**
- The fake server sends `x-should-retry: false`, so the SDK does not retry a 429 or a 500 after a pause. The suite takes about 10 s in all.
- The SDK installed here (2.1.0) sends the key as `Authorization: Bearer`, not `x-api-key`; the test checks that header and would need a change if the SDK changes it.
- The timeout test reads private attributes (`OllamaLLM._timeout_seconds`, `_client.timeout` of the other two): there is no public way to read it.
- First there were 57 tests; cases that checked the same thing were joined in tables to reach 37. The unreachable server and "the report lists only the slowest five" were left out.
- `main` of the latency script is tested with `--ask`, so it does not depend on the chat bank of a company; the bank questions are checked in `read_questions` with `data/lamanija`.
- Not covered: the real `nvidia-smi` reading and `machine_description`.

**Location:** `tests/test_llm_settings.py`, `tests/test_llm_clients.py`, `tests/test_measure_latency.py`. Commits `5998494`, `5b3c862`, `54a58d9`.

**Tests:** 271 tests pass (234 before). The code was broken on purpose in four places and at least one test failed each time: the check of "no variable set" in `_read_llm`, the timeout that `build_llm` hands to `AnthropicLLM`, the check of a refusal in `AnthropicLLM.complete` and the rank of `percentile`.

**Issues:** closed #44.

## 2026-10-29 — Ingestion check: where a late document is lost or added, stage by stage

**Purpose:** work on #35. Acceptance question 5 (after a new document is ingested, does a related question return an answer that reflects it?) was measured nowhere: the chat bank hands the LLM a list, so "before" and "after" are two lists to it. Now the whole path is run and each stage is measured apart, so a loss or an addition can be placed.

**Input:** `data/<company>/questions.jsonl` (the `Q5` questions and their `after_held_out`), the `expected` files, an extractor LLM and an answerer LLM (`EXTRACTOR_LLM_*` / `ANSWERER_LLM_*`, else `LLM_*`, or `--extractor-model` / `--answerer-model`).

**Output:** `scripts/evaluate_ingestion.py` (run by hand; prints the four stages and logs a run with the stage `ingestion`), `tests/test_evaluate_ingestion.py` (15 tests, run by the CI) and the section "Evaluate the ingestion" of the README. First runs, `qwen2.5:14b` for both tasks: the extractor returned 1 of the 2 commitments of `lamanija-0025` (the other missing, and the one found with the due date 2026-10-14 where `expected` has 2026-10-16); nothing was lost in storage or retrieval; the answer said the retrieved commitment of `q5-semana` in one run and left it out in the other.

**Logic:**
1. The Q5 questions declare one document that arrives later; the base are the documents their `expected` lists need (14 of 24). The script builds the app (`create_app`) on a temporary database with a recording extractor and drives it with `POST /documents` and `POST /chat`, so the endpoint, the extraction and the chat are the real ones. See "The ingestion is measured in four stages on the documents the question needs, and a commitment is blamed on the first stage that lost it".
2. Base documents are loaded, each question is asked (before), the new document is ingested, and each question is asked again (after).
3. Stage 1 compares what the extractor returned for the new document with its `expected` file (`evaluate_document` of `evaluate_extraction.py`). Stage 2 compares the commitments of the other documents before and after, and what the extractor returned with what was stored.
4. Stage 3 asks, of the commitments the question expects from the new document that stages 1 and 2 delivered (`wanted`), how many the chat retrieved (lost) and how many others of the new document it retrieved (added); before the ingestion it must retrieve none. Stage 4 judges the answer with `chat_judge.py` over everything retrieved: how many `wanted` it says, the wrong people or due date, the invented lines and the commitments of other documents it leaves out, before and after.
5. The extractor numbers its commitments in the order it returns them, so `expected` ids cannot be used to match: the pairing of stage 1 gives the map from `expected` id to extracted id.
6. The CI test runs the same check with a scripted extractor (the `expected` commitments of each document, with the errors a test asks for: a missing one, an extra one, a wrong due date, a failed call) and a fake answerer; see "The ingestion check is a manual script with a real LLM, plus a CI test with a scripted extractor".

**Important assumptions:**
- A wrong due date that takes a commitment out of the question's range (the week) shows in stage 1 (`wrong due`) and in stage 3 (`lost`): a `lost` next to a `wrong due` points to the extraction, not to the retriever. A test fixes it.
- The errors in the extraction of the 14 base documents are not placed on a stage; they only change what the chat is given (`others_missing`). `evaluate_extraction.py` measures them.
- The script exits 1 only for faults of the pipeline (the ingestion changed commitments of other documents, or the chat retrieved the new document before it was ingested), not for the quality of a model. When every answer is degraded it says the LLM did not answer and logs nothing, like `evaluate_chat.py`.
- A failed extraction of the new document counts all its commitments as missing; one of a base document is listed and the run goes on.
- With only the documents the questions need, the retriever has less to choose from than in the full load; a pass here is a weaker proof of the retrieval than the retrieval bank. The full load is #21.
- The script imports from `evaluate_extraction.py`, `evaluate_retrieval.py` and `chat_judge.py`, as the other evaluation scripts do; #32 has to update those imports when it moves them. My choice, not discussed beforehand.
- It goes through `fastapi.testclient` (a dev dependency) and the app's endpoints instead of calling the functions of the app directly, so the handler of `POST /documents` is covered too. My choice, not discussed beforehand.
- The numbers move between runs: the LLMs run at the server's default temperature, and two runs gave different answer-stage results with the same extraction.
- The pairing of stage 1 is that of `evaluate_extraction.py`; with two commitments of the same people and due date in the new document it could pair them crosswise. `lamanija-0025` has them in opposite directions, so it does not happen here.

**Location:** `scripts/evaluate_ingestion.py`, `tests/test_evaluate_ingestion.py`, `README.md` ("Evaluate the ingestion"). Commit `a23ef56`.

**Tests:** 286 tests pass (15 new). Breaking two counts of the script on purpose made three of them fail, then the script was put back. Run twice by hand against `qwen2.5:14b`, about two minutes each. The CI checks were run too: `check_dataset.py`, `check_chat_judge.py`, `evaluate_retrieval.py --strict`, `smoke_test.py` and `smoke_test_docker.py` pass.

**Issues:** closed #35. Comments on #26 (what the extractor did with `lamanija-0025`) and #32 (the new script and its imports).

## 2026-10-29 — `scripts/` grouped by role

**Purpose:** work on #32. `scripts/` had 21 files in one folder (dataset tools, two question banks, evaluations, runtime checks), so it was hard to tell which was product and which was quality evidence, and the number only grew.

**Input:** the 21 scripts, their imports between each other, and everything that cites their paths (CI, `Dockerfile`, tests, README, `docs/`, `CLAUDE.md`, a generator prompt).

**Output:** `scripts/operate/` (load, extract, check the LLM), `scripts/dataset/` (dataset check, org chart, the two question banks), `scripts/quality/` (the judge and the run log; `checks/` without an LLM, `evals/` with a real one). No script changed what it does; file names are the same.

**Logic:**
1. Every file was moved with `git mv`, one group at a time (`dataset/`, `quality/`, `operate/`), and after each group the imports were rewritten and the tests and the CI commands run, so a break pointed at one move.
2. `scripts` is now a package: scripts import each other with absolute paths (`from scripts.quality import run_log`) and each one puts the repo root in `sys.path` when it is run by path. See "`scripts/` is grouped by role and is a package with absolute imports".
3. The question files of each company are loaded by name (`scripts.dataset.chat_bank_<company>`), so they have to sit next to their engine.
4. The paths in living documents and in messages the scripts print were rewritten. The entries of `docs/PROGRESS.md`, `docs/PROGRESS_ARCHIVE.md` and `docs/DECISIONS.md` were not: `CLAUDE.md` tells a reader that earlier entries cite flat paths and how to find a script by name.

**Important assumptions:**
- `load_dataset`, `extract_dataset`, `manual_extraction` and `check_llm` go to `operate/` as they are. Making loading and extracting a pipeline the app can trigger is #48; until then they are the scripts that do it.
- `chat_judge` and `run_log` sit at the root of `quality/` because the evaluations and `check_dataset` all use them.
- The four "Command:" lines of past runs in `docs/MEASUREMENTS.md` keep the old path: they record what was run.
- The generator prompt `data/generation/session_prompt.md` had only its `check_dataset.py` path changed, with your approval; its text is otherwise the same.
- `pythonpath` of pytest is now only `.`; the tests no longer rely on `scripts/` being on the path.
- The GitHub CI was not run (it needs a push); the same commands pass locally.

**Location:** `scripts/operate/`, `scripts/dataset/`, `scripts/quality/`, `.github/workflows/ci.yml`, `Dockerfile`, `pyproject.toml`, `README.md` ("Checks"), `docs/DATASET.md`, `CLAUDE.md`. Commits `b8e256b`, `38325b7`, `08a3dec`, `c06de2b`; the plan is `docs/PLAN.md`.

**Tests:** no new tests; 286 pass. After the moves, from a clean state: every module imports, every script answers `--help` from another folder, the six commands of the CI pass (including the Docker smoke test), and `check_llm` ran inside the container. With the real LLM (`qwen2.5:14b`): `evaluate_chat` on the `date` category said 64 and 75 of 131 needed commitments on the old layout and 74 and 77 on the new one; `evaluate_ingestion`, `measure_latency` and `extract_dataset` + `evaluate_extraction` ran to the end (39 of 73 matched, against 37 and 39 on 2026-10-17).

**Issues:** closed #32. Opened none.

## 2026-11-13 — The sample loads a saved real extraction instead of the `expected` files

**Purpose:** work on #58. The sample company took its commitments from `data/lamanija/expected/`, the answer key of the dataset, which no real use has: the demo showed an idealized answer. The real extraction (Claude, manual flow, 2026-10-09) existed only on the developer's machine, in git-ignored folders.

**Input:** the three answer files `responses/batch-01..03.json` (git-ignored), and the catalog and documents of `data/lamanija/`.

**Output:** `data/lamanija/extracted/20261009-claudemanual.json` (24 documents, 72 commitments), `app/extraction/saved.py` (the reader and the choice of file), `scripts/operate/save_extraction.py` (writes the file), `COMMITMENTS_SOURCE=saved` as the default next to `extraction`, `GET /sample` with a `saved_extraction` (id, model, date) that the chat page shows, and the `Dockerfile` copying `extracted/`. `ExpectedCommitmentsReader` is removed.

**Logic:**
1. `save_extraction.py` merges the answer files and checks every document with the same function that checks a live answer (`parse_items`, against the company's catalog). It writes nothing if an item fails, a document has no answer or the id exists. The file keeps what the model said, with names.
2. At startup `create_app` calls `prepare_sample` when a sample company is set. It asks `find_saved_extraction` for the file (the newest by name) and builds a `SavedExtractionReader`, which checks the header and, for each document that `load_dataset` loads, gives its items to `parse_items`: names become catalog ids and the commitments get their ids (`<document id>-cN`, by order). The reader goes where an LLM extractor went. See "A saved extraction is a JSON file of names, in `data/<company>/extracted/`" and "The sample's commitments come from a saved real extraction, and `expected` leaves the app".
3. The file is read on every start, even if the store already holds the sample, because the page needs its id, model and date. `COMMITMENTS_SOURCE=extraction` goes through the same code as before.
4. The image only carries what loading the sample needs, so `extracted/` replaced `expected/` in it.

**Important assumptions:**
- The header is checked at load: the id inside must be the file name, `company` must be the company's id in `company.json`, and `date` must be `YYYY-MM-DD`. A file that fails stops the start naming the file. My choice, not discussed beforehand.
- Because the file is read on every start, a broken file stops the app even when the database already holds the sample.
- Commitment ids come from the order of the valid items, so `lamanija-0001-c2` can be a different commitment than the `expected` file's `c2` when the extractor missed one. Nothing in the app depends on that: evaluations pair by people and due date.
- `model` is free text (`Claude (manual flow)`) and is what the page shows; the model part of the id (`claudemanual`) is separate and written by hand when the file is made.
- The `expected` files stay in the dataset: the evaluation scripts, the banks and `check_dataset.py` read them.
- The inner format has no hash of the documents' text: the `expected` files already have it (see the decision on the format). — Resolved 2026-11-29: the `expected` files no longer carry a hash either (see "No text hash in the dataset: git is the record of edited texts").
- Not touched: `responses/`, `kalia.db` and `runs/` stay git-ignored and on the developer's machine; ordering `runs/` and its names is not part of this work.

**Location:** `app/extraction/saved.py`, `app/ingestion/sample.py`, `app/config.py`, `app/main.py`, `app/static/chat.html`, `scripts/operate/save_extraction.py`, `data/lamanija/extracted/`, `Dockerfile`, `.env.example`, `README.md`, `docs/DATASET.md`. Commits `5af8d0e`, `c37f07b`, `4a3e029`.

**Tests:** 295 tests pass. `tests/test_saved_extraction.py` is new (11 tests: names to ids, an unknown name, a document that is not in the file, the shipped file without problems, no file, the newest of several, header errors, a broken file); the two tests of the removed reader were replaced by these, and `tests/test_sample.py` now checks the `saved` source and the `/sample` fields. The Docker smoke test passed after the change to the loader; it was not run again after the last edit, which only changed how the file is picked. The GitHub CI was not run (it needs a push).

**Issues:** closed #58. Opened #67 (a settings panel in the chat page for the LLM and extraction options, after V0).

## 2026-11-29 — Globex Games, the English sample company

**Purpose:** work on #61. The demo is for an English-speaking audience, and the only sample company, `lamanija`, is in Spanish: an English answer quoting Spanish commitments mixes both languages. Along the way the dataset lost its text hash and `docs/DATASET.md` was split and completed.

**Input:** `data/lamanija/` (story, catalog, 25 `expected` files and documents, acceptance questions); the extraction request files of the manual flow.

**Output:**
- `data/globex/`: Globex Games, with `company.json`, catalog, `ORGCHART.md`, `story.md`, 25 `expected` files and documents (`globex-0025` held out), `questions.jsonl` (Q1 to Q5) and `extracted/20261129-claudesubagent.json` (24 documents, 73 commitments).
- `language` in every `company.json` (`lamanija`: `es`, `globex`: `en`), required by `check_dataset.py`.
- `check_dataset.py` without `--stamp` and without `text_sha256` in any `expected` file.
- `docs/QUESTION_BANKS.md`, the two question banks moved out of `docs/DATASET.md` and condensed. `docs/DATASET.md` went from about 5,200 words to 1,100, with an "Adding a company" section and the gaps a test found filled in.
- `check_dataset.py` also checks the catalog fields, id prefixes, the user and held-out documents, the user as a participant, and the acceptance questions.
- `data/generation/` writes in the company's `language` (English email headers included), and its session prompt no longer names `lamanija`.

**Logic:**
1. Globex is `lamanija` translated (see "The English demo uses a second company, translated from `lamanija`"). Ids keep their numbers under the `globex-` prefix; who promises what to whom and every due date are unchanged. Only the texts, names and the CEO's tone changed: Hank Scorpio is the CEO, Frank Grimes the user, Lenny Leonard his boss, and the projects are El Barto, Canyonero, Itchy & Scratchy Land and Whacking Day.
2. The `expected` files were built by a script from `lamanija`'s with the text fields translated, then each document was written from its Spanish original and its `expected` file. Every `due_text` appears in its text.
3. An audit recomputed the answers of the 11 acceptance questions from the `expected` files with the rules of the term table (all match), checked that each named weekday and date agrees with `due`, that every mention points to an earlier commitment that the text names, that every speaker and email address is a participant, and that the app loads the company.
4. The saved extraction was made by a Claude Sonnet 5.5 subagent given only the three request files of the manual flow, framed as a fair benchmark: it was asked not to read the answer keys. It matched 71 of 73 expected commitments with 2 extra; `lamanija`'s manual Claude extraction matched 70 of 73.
5. `language` tells each company's data language (see "Each company states the language of its data in `company.json`"). The hash is gone (see "No text hash in the dataset: git is the record of edited texts"); the rule it enforced stays in `CLAUDE.md`.
6. To test `docs/DATASET.md`, a subagent created a small company from the docs alone, without looking at the existing ones. It passed the check, and the 12 points where it had to guess or read code became additions to the doc, except two: the generator rules only asked for Spanish, and several rules of the doc were not checked; both were fixed too.

**Important assumptions:**
- The subagent's isolation from the answer keys is by instruction only: it ran inside the repo and confirmed it read nothing else; real errors in its answers agree with that, but it cannot be verified.
- The description of Globex keeps "Argentine", on purpose (the owner's style).
- "Profesor Frink" became "Professor Frink". The `what` of a commitment has no pronouns ("send the list", not "send him the list"), so nobody's gender has to be assumed; who receives it is in `to_whom`.
- Two `what` were lengthened to keep three words of four letters or more for the chat judge (`globex-0015-c4`, `globex-0018-c2`), and `globex-0020-c2`'s `due_text` is the first person the text uses ("as soon as I set it up").
- Question ids are in English (`q1-lenny`, `q2-week`, `q3-scorpio`, `q4-boss`, `q5-boss`, `q5-week`); `lamanija`'s stay in Spanish.
- Scorpio's lines were rewritten to fit the character (generous, enthusiastic, "Want some cream?"), so `story.md` now says he is generous but wants a budget ceiling on the prototype; no commitment changed.
- `globex-0003` does not name its project in the text, as its Spanish original.
- The question banks are not translated (#62 and #68), so `evaluate_retrieval.py globex` has only the acceptance questions: it loses nothing but brings extra commitments to 10 of 13 questions, since the rules only understand Spanish phrases (#62). — Resolved 2026-12-01: #62 added the English rules and the retrieval bank of `globex`; `evaluate_retrieval.py globex` is exact on its 13 acceptance questions. The chat bank is still missing (#68).
- Not touched: the README and the Dockerfile still present `lamanija` as the sample (#64).

**Location:** `data/globex/`, `data/lamanija/company.json`, `data/lamanija/expected/`, `scripts/dataset/check_dataset.py`, `docs/DATASET.md`, `docs/QUESTION_BANKS.md`, `docs/SPEC.md`, `README.md`, `CLAUDE.md`, `data/generation/`, docstrings of the bank scripts and the chat judge. Commits `2945b23`, `001ba66`, `ad3c637`, `09b13e1`, `2cc4eec`, `1a330af`, `1f6c87b`, `432b66b`.

**Tests:** 295 tests pass; no test was added or changed (none depended on the hash). `check_dataset.py` has no unit tests: each new check was confirmed to fire by breaking a copy of `globex` one rule at a time (11 cases), in a throwaway script. `check_dataset.py` passes for both companies. The app loads `globex` with the default `COMMITMENTS_SOURCE=saved` (73 commitments, reference date 2026-10-12). The GitHub CI was not run (it needs a push).

**Issues:** closed #61.

## 2026-12-01 — The chat answers in English: prompt, states and fallback texts

**Purpose:** work on #63. With `APP_LANGUAGE=en` the retrieval already understood English, but the model still read a Spanish prompt and Spanish states (`atrasado`, `pendiente`, `sin fecha`) and copied them into the answer.

**Input:** `APP_LANGUAGE` (`Settings.language`); the question, the retrieved commitments, the catalog and today's date, as before.

**Output:**
- `app/prompts/answer_question.en.md`, a near-translation of the Spanish prompt (unchanged); a row in `app/prompts/answer_question.history.md` with what was seen.
- `DUE_STATES` (`app/answering/ordering.py`) and `TEXTS` (`app/answering/prompt.py`): per language, the three states and the words the app writes around the commitments ("No project", "(none)", "none", "the person asking"). `DEGRADED_TEXTS` and `TOO_LONG_TEXTS` (`app/answering/llm_answerer.py`) do the same for the fallback answers.
- `build_prompt`, `LLMAnswerer`, `answer_from_commitments` and `due_state` take `language`; `create_app` passes `settings.language`.
- `scripts/quality/checks/try_questions.py`: asks the questions of a company's `questions.jsonl` (or ones given with `--question`) to the real chat and prints the answers.
- Tests: `TestLanguages` in `tests/test_answering.py` (states explained in each prompt, no Spanish word nor `$` in the English prompt, fallback in English); 307 pass.

**Logic:**
1. The language is the app's (see "The answering prompt, its states and its fallback texts are picked with `APP_LANGUAGE`"): the same setting as the retrieval, so the company, the rules and the prompt cannot disagree.
2. `build_prompt` reads the template of the language (or the file given for a comparison), writes each line with the language's no-date word and state, and substitutes the user, today, the list and the question.
3. If the LLM fails or the list does not fit, the answer carries the fallback text of the language.
4. Checked by hand with `try_questions.py globex` and `qwen2.5:14b`: the 11 questions twice and 6 of my own. No Spanish word in an English answer, no degraded run. The retriever brought what each question needs; the model omits commitments as with the Spanish prompt (the week question: 3 or 4 of 15; "Marge": 3 of 7, and 3 and 4 of 7 in Spanish), and "my boss" lists none because the model does not know who the boss is (#46). Not measured with numbers: no English chat bank (#68).

**Important assumptions:**
- The English file is `answer_question.en.md` and the Spanish one keeps its name, so `evaluate_chat.py` and the README did not change.
- `build_prompt`, `LLMAnswerer`, `answer_from_commitments` and `due_state` default to `language="es"`, unlike the retrievers, which take it without a default. Nothing breaks today because the app passes it; a caller that forgets it gets Spanish silently (comment in #64).
- `evaluate_chat.py` does not pass the language, so it measures the Spanish prompt only, and its fixed question is in Spanish (comment in #68).
- The answer is in the language of the question, not of the company: a Spanish question to the English company gets a Spanish answer built from English lines (README, "Known limitations").
- `try_questions.py` is a manual aid, not a measurement, and is not in the CI.
- The text of the chat page and the error messages are not translated: the page is #60; the errors are for the person who runs the app and were English already.
- Not seen from the code: whether the English prompt does better or worse than the Spanish one on the same questions; only one question was compared (Marge).

**Issues:** closed #63. Opened none.

**Location:** `app/answering/ordering.py`, `app/answering/prompt.py`, `app/answering/llm_answerer.py`, `app/main.py`, `app/prompts/answer_question.en.md`, `app/prompts/answer_question.history.md`, `scripts/quality/checks/try_questions.py`, `.env.example`, `README.md`, `tests/test_answering.py`. Commits `ad74e18`, `7122ff6`.
