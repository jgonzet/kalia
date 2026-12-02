# Progress

## Next

Key path: an English demo in the README, with the whole app usable in English (chat page included). Items 1–5 only; everything after enriches it and does not block it.

1. #60 — Make the chat page understandable to a first-time visitor, in English (the page language follows `APP_LANGUAGE`; the example questions are those of `docs/demo/answers.md`; may be split, see the issue)
2. #64 — Make the English company the default and move the README to it (`APP_LANGUAGE` and compose included, see the comment)
3. #52 — Screenshots of the demo in the README (with the Claude answers of `docs/demo/answers.md`, labeled as such; the issue body still says API model and depends on #40 and #43, which no longer holds)
4. #69 — Audit the whole codebase before tagging v0
5. #53 — Tag v0

Enrichment, in this order:

6. #55 — Bind the published port to localhost only
7. #40 — Chat page form to send a document (adds the "after a new document" step to the demo)
8. #43 — Try the real backends with an API key
9. #49 — Connecting an LLM provider as a one-line change
10. #50 — Show in the page whether the LLM is configured and reachable
11. #56 — Make the app's log messages visible: LLM failures and startup
12. #59 — Audit the first-run path for errors of every kind
13. #47 — Test the documented setup on another machine and person
14. #39 — Decide what comes after V0

Synced at: c8b251a

This file is filled in with each /close-feature.

Older entries are in [PROGRESS_ARCHIVE.md](PROGRESS_ARCHIVE.md); both files are ordered by date.

## 2026-10-21 — The sample company loads itself when the container starts

**Purpose:** make `docker compose up` end with a chat that already has the documents and their commitments, and test it by starting the container (#36). Before, the loader ran on the host and the container's database stayed empty.

**Input:** the sample company `data/lamanija/` (inside the image: `company.json`, people, projects, `documents/` and `expected/`, not the banks or the story); the variables `SAMPLE_COMPANY` (the image sets `lamanija`; unset elsewhere), `COMMITMENTS_SOURCE` (`expected`, the default, or `extraction`) and `REFERENCE_DATE`.

**Output:** with an empty database the app loads the catalog, 24 documents and their 73 commitments; `GET /sample` and a notice at the top of the chat page that says the data is a sample and where its commitments came from; `ExpectedCommitmentsReader` (`app/extraction/expected.py`) and `prepare_sample` (`app/ingestion/sample.py`); `scripts/smoke_test_docker.py`, which the CI runs instead of a bare `docker build`; `compose.yaml` without a volume; README sections "The sample company", "Send a document of your own" and "Clean up".

**Logic:**
1. `create_app` calls `prepare_sample` when `SAMPLE_COMPANY` is set. It fails with a clear error if the folder does not exist, and loads only if the store has no catalog, so a second start on the same database loads nothing.
2. `load_dataset` takes an optional extractor. For each non-held-out document it stores the document and runs `extract_and_store` with that extractor. Without one it stores no commitments, as before, so the scripts that load first and extract later are unchanged.
3. The extractor is `ExpectedCommitmentsReader` (`expected`) or the app's `LLMExtractor` (`extraction`). The reader does not extract: it turns `expected/<id>.json` into `Commitment`s, names into catalog ids. Both sources reach the store through the same `extract_and_store`. See "The app loads a sample company at startup, with its commitments read from the `expected` files".
4. "Today" is `REFERENCE_DATE`, else the `reference_date` of the sample's `company.json`, else the system date. `prepare_sample` returns the settings with that date, so the answerer, which reads `settings.today` on every question, uses it.
5. `GET /sample` returns `{loaded, company, commitments_source, llm_model}` (the model only with `extraction`). `chat.html` asks for it on load and shows the notice; if `loaded` is false or the request fails the notice stays hidden.
6. The database lives inside the container and `docker compose down` deletes it. See "The database lives and dies with the container".
7. `smoke_test_docker.py` merges an override over `compose.yaml` (a free port, the fake LLM, no `.env`), runs `up --build -d`, checks `/sample`, that the chat has commitments, that "esta semana" falls in the week of 2026-10-12 and that compose declares no volume, and always ends with `down --rmi local --volumes`.

**Important assumptions:**
- `GET /sample` is its own endpoint and not a field of `/health`, so the page depends on it and `/health` keeps meaning "it is up". It answers 200 with `loaded: false` when there is no sample, not 404.
- The CI now starts the container instead of only building it. It has not run on GitHub yet; the script needs Compose 2.24 or later (`!override`, `!reset`), which `ubuntu-latest` should have.
- `ExpectedCommitmentsReader` implements `CommitmentExtractor` only so that `load_dataset` accepts it in place of an LLM extractor.
- A document whose extraction fails is logged and left without commitments, and the load goes on. With `extraction` and the fake backend (which extracts nothing) the 24 documents load without commitments and a warning is logged.
- `/sample` reports the `COMMITMENTS_SOURCE` configured now, not the one a database loaded by an earlier run was filled with. In Docker the two are the same because nothing is kept.
- The Docker smoke test uses the fake LLM, so it does not cover `extraction`. That path was tried by hand against Ollama (`qwen2.5:14b`, 24 documents, ready in 106 s, no failure warnings, the chat answered without degrading); the quality of what the model extracted was not measured.
- The README example of `POST /documents` says "el 16 de octubre" and not "el viernes": the model read "el viernes" of a document dated Monday 2026-10-12 as the 14th. With the date written out it gave 2026-10-16 three times out of three.
- A document sent to `POST /documents` is read against the sample's date (2026-10-12) unless `REFERENCE_DATE` is set; the README says so.
- The page notice has never been seen in a browser, only through the server (#37).
- `scripts/extract_dataset.py` was not changed: it keeps its own loop, with a line per document and its timing.
- Machines that ran the old compose keep an unused volume `kalia_kalia-db`; nothing removes it.
- `.env.secrets` was added to `.gitignore` (it was missing).
- `docs/SPEC.md` said "Persistent storage"; it now says that in V0 the database inside Docker is not kept between runs and that keeping it is for V1.

**Location:** `app/extraction/expected.py`, `app/ingestion/dataset.py`, `app/ingestion/sample.py`, `app/config.py`, `app/main.py`, `app/static/chat.html`, `Dockerfile`, `.dockerignore`, `compose.yaml`, `.env.example`, `scripts/smoke_test_docker.py`, `scripts/smoke_test.py`, `.github/workflows/ci.yml`, `README.md`.

**Tests:** 220 tests pass (no new unit tests; `tests/test_config.py` now also clears `SAMPLE_COMPANY` and `COMMITMENTS_SOURCE`). `scripts/smoke_test.py` checks that `/sample` says `loaded: false` without a sample. `scripts/smoke_test_docker.py` is new and passed locally (about 10 s with the image cached). Loading `expected` into a temporary database and measuring it with `evaluate_extraction.py` gave 73 of 73 commitments, with due date and project correct. `ExpectedCommitmentsReader`, `prepare_sample` and `GET /sample` have no unit test of their own.

**Issues:** closed #36. Opened while working on it, apart from this unit: #40 (let the chat page send a document to be extracted).

— Refined 2026-10-21 (final audit): `prepare_sample` loads when the catalog or any document of the sample is missing, not only on an empty database, because a load interrupted during a long extraction was taken as complete on the next start (`stop` and `up` reuse the container). `load_dataset` now returns `LoadResult(documents, failed)`, `GET /sample` adds `failed_documents`, and the page says how many extractions failed: with an unreachable LLM the notice used to say "extracted with your LLM" over a chat with no commitments.

— Resolved 2026-10-21: the first CI run on GitHub passed, with the container smoke test (the version of Compose on `ubuntu-latest` accepts `!override` and `!reset`).

— Refined 2026-10-21: the timeout of each LLM call is 60 seconds (it was 120) in both clients, and `load_dataset` stops trying after `MAX_CONSECUTIVE_FAILURES` (3) extractions in a row fail, counting the rest as failed: with an unreachable LLM that does not answer, the start waited a timeout per document (24 times). With `openai_compatible` the SDK still retries each call twice, so a call that times out can wait up to three timeouts. A slow machine can need more than 60 seconds for one call (a cold model, a long answer); there is no setting for it yet. `tests/test_sample.py` adds 14 tests (234 pass): the reader of precomputed commitments, `load_dataset` with failures, `prepare_sample` (complete, interrupted and failed loads; "today") and `GET /sample`; broken on purpose (the old check of an empty database, no stop after failures, `who` and `to_whom` swapped), three of them fail.

— Resolved 2026-10-21: `LLM_TIMEOUT_SECONDS` sets it now, per LLM or per task, and the default is 120 s again, from the measurements in `docs/MEASUREMENTS.md`.

## 2026-10-21 — The Claude API as an LLM backend, one LLM per task, and a log of measurements

**Purpose:** let a person with an API key and no Ollama run the app, keep Ollama as the default, and let each task that calls an LLM (extracting commitments, answering the chat) use a different one (#38). Trying the chat with a local model also showed that nobody knew how long it takes, so the time and the tokens are now measured and kept.

**Input:** `LLM_BACKEND` also accepts `anthropic`. An LLM is described by `BACKEND`, `MODEL`, `BASE_URL`, `API_KEY`, `CONTEXT_TOKENS` and `TIMEOUT_SECONDS`, with the prefix `LLM_` (the default) or `EXTRACTOR_LLM_` / `ANSWERER_LLM_` (one task). Keys go in `.env.secrets`, the rest in `.env`.

**Output:** `AnthropicLLM` (`app/llm/anthropic.py`); `LLMSettings` and `Settings.llm_for(task)` (`app/config.py`); `build_llm` takes the settings of one task; `create_app` builds one client per task; `/health` answers `llm_backends` (a backend per task); a timeout per attempt that is configurable (120 s by default); `compose.yaml` passes `.env.secrets` to the container; `.env.example` and `.env.secrets.example` list every variable; a warning at startup when the sample is extracted through a backend that may be paid; `scripts/measure_latency.py` and `docs/MEASUREMENTS.md`; README sections "Use the Claude API instead of Ollama" and "What a paid API costs".

**Logic:**
1. `Settings.from_env` reads the default LLM (`LLM_*`) and, for each task in `LLM_TASKS`, its own block (`<TASK>_LLM_*`). A block with no variable set is not there. The default falls back to Ollama for what is missing; a task block with any variable takes everything from itself and the app refuses to start naming what it lacks (backend always; model and key for `anthropic` and `openai_compatible`). See "Each task that calls an LLM has its own LLM settings, and a task with any of its own inherits nothing".
2. `llm_for(task)` returns the task's `LLMSettings` or the default one, with the defaults of the backend applied (address, the Ollama window of 10240, the timeout).
3. `create_app` builds `{task: build_llm(settings.llm_for(task))}`: two clients even when both are the same. A `llm` passed in code serves both. The extractor exists unless its backend is `fake`; the chat takes the window of the answerer's settings; `/sample` names the extractor's model.
4. `build_llm` picks the client of the backend. `AnthropicLLM.complete` sends one message with `max_tokens` 8192, joins the text blocks and raises `LLMError` if the API fails, the answer was cut at the limit, Claude declined, or the text is empty. See "Claude has its own client with the Anthropic SDK, not the OpenAI-compatible one".
5. The keys: the scripts on the host read `.env.secrets` with `load_env_files`; Docker Compose passes it to the container as environment variables and `.dockerignore` keeps it out of the image.
6. `extract_dataset.py` uses the extractor's settings and `evaluate_chat.py` the answerer's; `--model` replaces only the model. `check_llm.py` asks each distinct LLM once.
7. `measure_latency.py` sends the questions through `POST /chat` with a wrapper that times the LLM, reads the tokens Ollama reports (`OllamaLLM.last_stats`), samples `nvidia-smi` and prints a report in the format of `docs/MEASUREMENTS.md`. See "The length of the chat's answer is not limited, in the prompt or in the client".

**Important assumptions:**
- The client of Claude takes no base URL: the image sets `LLM_BASE_URL` to the host's Ollama, so inside Docker the variable always has a value and using it would send the Claude key to that address. A proxy for Claude is not possible.
- `max_tokens` is 8192. It was not tried with a real Claude: the largest extraction of the sample is about 1000 tokens, but models that think before answering spend part of the limit on it.
- A variable named like an LLM variable that the app does not read (`EXTRATOR_LLM_BACKEND`, `EXTRACTOR_LLM_MODLE`) stops the start, so a typo is not ignored. A variable of another shape (`MY_LLM_THING`) is left alone. This was my choice alone.
- `/health` changed its answer from `llm_backend` to `llm_backends`; only the smoke test read it.
- The timeout is per attempt, and the clients of `openai_compatible` and `anthropic` retry a failed call twice, so one call can take about three times it. 120 s comes from the measurements (the longest answer took 72 s).
- In Docker, a task that uses Ollama needs its own `..._BASE_URL`, because it does not inherit the image's `LLM_BASE_URL` (written in `.env.example`).
- `openai_compatible` now needs `LLM_MODEL` and `LLM_API_KEY` (before, it took `qwen2.5:14b` and `ollama`); whoever used it against Ollama's `/v1` has to set them.
- `anthropic` and `openai_compatible` were not tried with a real key, which is what #38 asks as done. Only `anthropic` was tried with the real SDK against a local server that imitates the API. There is no counting of tokens or money (#42); the cost estimate of the README is rough and not measured.
- No check of the context window with `anthropic` and `openai_compatible` unless `LLM_CONTEXT_TOKENS` is set; a prompt the API rejects comes back as a failed call (`degraded`).
- The warning at startup covers any backend that is not `ollama` or `fake`, and says "if that is a paid API", because `openai_compatible` can be a local server.
- On 2026-10-21 seven chat requests to the local Ollama did not finish in 1 minute and another not in 2, with the laptop on battery. The cause is open and the hypothesis (a limit on the power given to the GPU) is not confirmed; the last entry of `docs/MEASUREMENTS.md` says how to test it.
- `app.state.llm` became `app.state.llms`; nothing read it.
- The Docker image was not rebuilt with the new dependency (`docker compose config` and `uv lock --check` pass).

**Location:** `app/llm/anthropic.py`, `app/llm/__init__.py`, `app/llm/ollama.py`, `app/llm/openai_compatible.py`, `app/config.py`, `app/main.py`, `app/ingestion/sample.py`, `compose.yaml`, `.dockerignore`, `.env.example`, `.env.secrets.example`, `scripts/measure_latency.py`, `scripts/check_llm.py`, `scripts/evaluate_chat.py`, `scripts/extract_dataset.py`, `scripts/smoke_test.py`, `pyproject.toml`, `uv.lock`, `docs/MEASUREMENTS.md`, `README.md`.

**Tests:** 234 tests pass, none new: the rules of `app/config.py`, `AnthropicLLM` and `measure_latency.py` have no unit test of their own. Tried by hand: 15 configurations (empty, only the Docker address, missing model or key, incomplete task, typos, invalid numbers); `AnthropicLLM` with the real SDK against a local server (a normal answer, cut, declined, empty, 401, 429, 500; the key never appears in a message; the SDK makes three requests for one failing call); the timeout reaches the client (a server that answers in 3 s, cut at 1 s with `LLM_TIMEOUT_SECONDS=1`, answered with 6); Compose passes a variable of a dummy `.env.secrets` to the container; with the real Ollama, `check_llm.py` passes (window 10240), a document was extracted and the chat answered; `scripts/smoke_test.py` passes. Not run: a real Claude or OpenAI key, `docker compose up` with the new dependency.

**Issues:** closed #38 (its check with a real key moved to #43). Opened while working on it: #41 (let the Docker container keep the stored commitments between runs), #42 (measure and show what the app spends on LLM calls), #43 (try the backends with a real API key) and #44 (unit tests for the configuration per task, the Claude client and the latency script).

— Resolved 2026-10-21: the rules of `app/config.py`, `AnthropicLLM` and `measure_latency.py` now have unit tests (#44).

## 2026-10-22 — First manual run of the chat in a browser with the real extractor

**Purpose:** see the complete flow working by hand for the first time (documents, extraction by the real LLM, chat in a browser), write down what it does as the baseline of V0 and fix what got in the way of reading the page (#37).

**Input:** the app started with `docker compose up --build`, `COMMITMENTS_SOURCE=extraction` and `qwen2.5:14b` through Ollama; the acceptance questions 1 to 4 of `docs/SPEC.md`, asked by hand in the page.

**Output:** the headings (`## Project`) of an answer show as titles in `app/static/chat.html`; the baseline, written as the closing comment of #37.

**Logic:**
1. The sample's 24 documents were extracted at startup with no failed document; some items were left out for a person outside the catalog ("Smithers") or an empty or `'null'` `to_whom` (documents 0015, 0019, 0020, 0023).
2. The notice at the top of the page shows, reads well and says the data is a sample and that the commitments were extracted with `qwen2.5:14b`.
3. Questions 1 to 4 each got an answer built from commitments of the documents. The answer's `##` lines appeared raw; `renderAnswer` in `chat.html` now shows them as `<h3>` and every other line as a paragraph, setting only `textContent`.
4. A new format of the answer (due date first, with the weekday computed by the code) was tried and measured against the current prompt, three runs of `scripts/evaluate_chat.py` each, and was not adopted (see below).

**Important assumptions:**
- Only the headings are rendered, not the rest of Markdown (`**` still appears raw): the page shows one kind of mark that the prompt itself asks for, and no library was added. A full renderer, if wanted, is a separate step.
- The comparison of the new format (2026-10-22, `qwen2.5:14b`): needed commitments said, of 564, 368, 364 and 393 with the current prompt against 325, 336 and 330 with the new one; wrong person or direction 4, 8 and 7 against 1, 0 and 0; wrong due date 1, 0 and 0 against 7, 8 and 9. The code and prompt were put back; the numbers are in #45 and were not added to `answer_question.history.md`, as no prompt was replaced.
- What the run found in the answers: the extractor resolves relative dates wrongly (commented in #26: "el viernes de la semana que viene" gave 2026-10-13 where `expected` has 2026-10-16), and "¿quién es el jefe de mi jefe?" cannot be answered because the prompt has no org chart (#46).
- An evaluation run of about 8 minutes hung for an hour with the GPU at 0% while the laptop was on battery; it was killed and repeated. The cause is not known (see the entry of 2026-10-21 about the battery).

**Location:** `app/static/chat.html`, `README.md` ("Known limitations": what the page renders, the missing org chart), `.gitignore` (`/.vscode/`).

**Tests:** none new; 271 tests pass. The page was used by hand in a browser: notice, questions 1 to 4, and a second look at the answers after the change of headings.

**Issues:** closed #37. Opened #45 (date first in each line of the answer, with the weekday) and #46 (decide whether the chat prompt includes the org chart); the relative dates of the extractor went as a comment on #26.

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

## 2026-12-01 — The retrieval rules understand English questions

**Purpose:** work on #62. The sample in English (`globex`) brought every commitment for questions like "What is due this week?", because the rules only knew Spanish phrases. Before the rules, the app needed to know which language it works in, which no issue covered.

**Input:** the question text, the catalog, and the new setting `APP_LANGUAGE` (`es` or `en`, default `es`); `language` of each `company.json` for the scripts.

**Output:**
- `Settings.language`, read from `APP_LANGUAGE` in `app/config.py` and documented in `.env.example`; an invalid value stops the app at startup.
- `prepare_sample` refuses to load a company whose `language` differs from the setting.
- `Phrases`, `SPANISH` and `ENGLISH` in `app/answering/retrieval.py`; `RuleRetriever` and `AllCommitmentsRetriever` take the language as a parameter.
- English rules: "this week", "next week", "my boss", "the boss of X", "with X", "I have", "I promised", "promised me", "involve".
- `data/globex/retrieval_bank.jsonl` (64 questions) from `scripts/dataset/retrieval_bank_globex.py`; the CI runs `evaluate_retrieval.py globex --strict` next to the `lamanija` line.
- `evaluate_retrieval.py` prints a GitHub error annotation (company, suite, questions that lose commitments, command to repeat) when `--strict` fails inside GitHub Actions.
- Tests: 7 for the English rules in `tests/test_retrieval.py`, 1 for the language check in `tests/test_sample.py`; 303 pass.

**Logic:**
1. The language is picked once, before the app starts (see "The language of the app is the `APP_LANGUAGE` setting"). `Settings` carries it; `create_app` hands it to the `RuleRetriever` it builds for each request.
2. Each language is one `Phrases` table: boss words, "the boss of X", "this week", "next week", words that speak of the user, "with" and its articles, "involve". `find_filters` takes the table of the configured language, so a question is never read with the other language's phrases (see "The retrieval rules read the phrases of one language, the configured one"); a phrase of the other language filters nothing and the result stays wide.
3. The rules keep the principle of the module: they narrow only when they understand the phrase. In English, "tell me" and "give me" do not mean the user; "promised me" and "owes me" do.
4. The evaluation scripts have no `Settings`: `evaluate_retrieval.py` reads the language from the `company.json` it measures.
5. `check_bank_sensitivity.py` breaks a rule in every language at once, by replacing the `PHRASES` table, so the mutation list is the same for both companies. On `globex` two mutations went undetected ("van" as a name, accent folding) until two questions were added; it is run by hand, not in the CI.

**Important assumptions:**
- The language check fails with a `ValueError` and, run with `uvicorn`, prints a full traceback; the same happens to every startup configuration error (#59, comment of 2026-12-01).
- The `globex` bank mirrors the one of `lamanija` (same ids and conditions, same angles) instead of being smaller, plus an accented name; the "van" question is an English sentence about a van.
- The retrievers take `language` without a default value, so a caller cannot forget it; the factories of the scripts take it as third argument.
- `LANGUAGE` is not the variable name because systems use it for gettext (see the decision).
- "X's boss" is not understood: the rule adds the user's boss to the result, which is wider, not narrower (#70). Deduced from reading the rules, not measured.
- Not done: the answering prompt and its statuses are still Spanish (#63); the default company and `APP_LANGUAGE` stay `lamanija` and `es` until #64 changes both; choosing the language in the page is #65.
- `check_bank_sensitivity.py` keeps its blind spot for a week one day shorter (#25).

**Issues:** closed #62. Opened #70.

**Location:** `app/answering/retrieval.py`, `app/config.py`, `app/ingestion/sample.py`, `app/main.py`, `.env.example`, `.github/workflows/ci.yml`, `data/globex/retrieval_bank.jsonl`, `scripts/dataset/retrieval_bank_globex.py`, `scripts/quality/evals/evaluate_retrieval.py`, `scripts/quality/checks/check_bank_sensitivity.py`, `docs/QUESTION_BANKS.md`, `README.md`, `tests/test_retrieval.py`, `tests/test_sample.py`, `tests/test_config.py`, `tests/test_answering.py`. Commits `91c92fd`, `1ae2cfa`, `06baaa1`, `60d91ac`.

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

## 2026-12-02 — The demo questions, and where the chat's limits come from

**Purpose:** work on #54: choose the questions the English demo shows and try them. Trying them showed that the chat misses commitments, so the work also measured whether the misses come from the app or from the local model.

**Input:** the English sample company (`data/globex/`, its saved extraction); the chat as it is (`RuleRetriever`, `app/prompts/answer_question.en.md`); `qwen2.5:14b` on Ollama, and Claude Sonnet 5.5 given the same prompts.

**Output:**
- `docs/demo/answers.md`: the five demo questions in order and Claude's answer to each, labeled as Claude's.
- README, "Known limitations": the line on the chat says what `qwen2.5:14b` misses and that Claude, given the same prompts, does not.
- `app/prompts/extract_commitments.md`: its example item uses two Globex names instead of two made-up Spanish ones.
- Decision: "The app is not tuned to the local model; the target is a capable model behind an API".

**Logic:**
1. Each candidate question was asked 3 times with `qwen2.5:14b`, counting how many of the retrieved commitments the answer names and whether it adds any of the wrong direction, not only whether it answers. The five in `docs/demo/answers.md` are those #54 asked for, ordered simple to complex; the last one ("What commitments are due this week?") gets 3 or 4 of 15 with the local model and stays as a visible limit.
2. The retriever was checked apart from the model: it brings exactly what each question needs (the acceptance questions of the retrieval bank, 13 of 13). The misses happen in the answering step.
3. With `qwen2.5:14b` the model keeps mostly the commitments that involve the user and drops those between other people, against what the prompt says. Changing the prompt's language, the company or the people's names did not change it.
4. The exact prompts the app builds were written to files and answered by Claude Code subagents told to act as a plain completion endpoint. Claude named every commitment and filtered by direction without adding any, so the limit is the local model's (#72).
5. "What commitments do I have with my boss?" is different: the model is never told who the user's boss is. `qwen2.5:14b` answers that there are none, and Claude names Lenny's commitments but says the list does not tell who the boss is. That gap is the app's (#46).

**Important assumptions:**
- The demo answers come from Claude Code subagents, not from the app's `anthropic` backend, which has not been tried with an API key (#43). The subagents were told to read only the prompt files; the files they wrote were checked to come from `claude-sonnet-5-5`.
- An answer was scored by finding the first 25 characters of each commitment's text in it. In most questions the retrieved list is already exactly right, so naming everything scores full; the two questions that need filtering by direction are the ones that test judgment.
- Three runs per question, on one company and one machine. Only the demo answers of Claude are kept (`docs/demo/answers.md`); the other answers, of both models, were read and not saved. Their numbers are in #72 and #71.
- The scripts that wrote the prompts and scored the answers were one-off and are not in the repo; `scripts/quality/checks/try_questions.py` prints answers but does not count.
- The example names of the extraction prompt changed without a measurement. They are people of the Globex catalog; for `lamanija` they are unknown names, as the old ones were for both companies.

**Location:** `docs/demo/answers.md`, `docs/DECISIONS.md`, `README.md`, `app/prompts/extract_commitments.md`, `app/prompts/answer_question.history.md` (the hash of the English prompt's row). Commits `342ffcb`, `d1b0477`, `c8b251a`.

**Tests:** none added; nothing in `app/` changed except the example of the extraction prompt.

**Issues:** closed #54; #72 and #71, opened in this unit, closed too (#72 is a known limitation of the local model; #71's boss part is the smallest case of #46). Opened #71 and #72.
