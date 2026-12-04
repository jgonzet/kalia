# Progress

## Next

Key path: an English demo in the README, with the whole app usable in English (chat page included). Item 1 only; everything after enriches it and does not block it.

1. #53 — Tag v0

Enrichment, in this order:

2. #55 — Bind the published port to localhost only
3. #40 — Chat page form to send a document (adds the "after a new document" step to the demo)
4. #43 — Try the real backends with an API key
5. #49 — Connecting an LLM provider as a one-line change
6. #50 — Show in the page whether the LLM is configured and reachable
7. #56 — Make the app's log messages visible: LLM failures and startup
8. #59 — Audit the first-run path for errors of every kind
9. #47 — Test the documented setup on another machine and person
10. #39 — Decide what comes after V0

Synced at: 0e0f6e8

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

## 2026-12-02 — The chat page in English and Spanish, with the company panel

**Purpose:** #60: make the chat page usable in English as well as Spanish, and understandable to a first-time visitor: what KALIA does, who the user is, what to ask, and the company the sample is about.

**Input:** `APP_LANGUAGE` (`es`, `en`); the loaded sample company (`data/<company>/`: `company.json`, `people.jsonl`, `projects.jsonl`, its documents and saved extraction); the stored catalog and documents.

**Output:**
- The chat page (`app/static/chat.html`) has no fixed text. At the top: the title, a "Company" button and a "!" button; under them, a line on what KALIA does and a highlighted box with who the user is ("You are Frank Grimes, Producer at Globex Games."). With the chat empty, the company's example questions, which send themselves with a click.
- The company panel: description, the user, a people table with "Reports to" and the user's row highlighted, a note that the chat does not answer who reports to whom, the projects, and the documents grouped by type, each showing its text when opened.
- `app/static/locales/en.json`, `es.json`; `GET /page-texts`, `GET /company`, `GET /documents/<id>`; `/sample` carries `demo_questions`.
- `data/globex/demo_questions.json`, `data/lamanija/demo_questions.json`, their format in `docs/DATASET.md` and their check in `check_dataset.py`.
- Decisions: "The chat page's texts are one JSON file per language, asked for with `GET /page-texts`" and "The company panel reads the store through `GET /company` and `GET /documents/<id>`".

**Logic:**
1. The page loads empty and asks `GET /page-texts`; the server answers with the language of `APP_LANGUAGE` and its texts, and the page fills them in and enables the form. Texts with values (the user, the model) have `{name}` slots the page fills.
2. In parallel it asks `GET /company` (the user box and, when opened, the panel) and `/sample` (whether a sample is loaded, its example questions, which model made its commitments).
3. The panel reads the store, not the dataset files; a document's text is asked for only when it is opened.
4. The "!" shows one line: "Preloaded extraction, made with <model>." when the commitments come from the saved file, "Extracted at startup with <model>." with `COMMITMENTS_SOURCE=extraction`. The model is the `model` field of the saved file's header, edited in both files to drop "(subagent)" and "(manual flow)".

**Important assumptions:**
- The example questions belong to the company, not to the language: they name its people. They live in a file per company and reach the page through `/sample`; `docs/demo/answers.md` points to Globex's file instead of copying them. A company may have none, and then the page shows none.
- Under an answer the page shows nothing else: the block of sources that #60's body asked for was dropped. Only when the LLM fails (`degraded`) the related commitments are listed, as before.
- The note on the extraction is behind the "!" and names only the model; the company, the date and the number of failed documents are not on the page (the log says how many failed).
- 3 to 5 example questions, hidden after the first question; the document groups are in a fixed order (meetings, emails, chats); the user is found in the catalog by name, which is what the store keeps; the form stays disabled until the texts arrive, and stays so with no notice if they never do.
- La Manija's model label is "Claude": the repo does not record which version made that extraction.

**Location:** `app/static/chat.html`, `app/static/locales/`, `app/main.py`, `app/ingestion/sample.py`, `data/*/demo_questions.json`, `data/*/extracted/` (the `model` field), `scripts/dataset/check_dataset.py`, `scripts/operate/save_extraction.py` (help text), `scripts/quality/checks/smoke_test.py`, `smoke_test_docker.py`, `Dockerfile` (copies `lamanija`'s `demo_questions.json`), `README.md`, `docs/DATASET.md`, `docs/demo/answers.md`. Commits `3aa6595`, `0682382`, `b666eee`.

**Tests:** `tests/test_answering.py` (both languages have the same keys; `/page-texts` answers the language of the app) and `tests/test_sample.py` (`/sample` carries the example questions; `/company` describes the sample, with the user and the managers, and is empty without one; `/documents/<id>` gives the text, 404 for an unknown id). Both smoke tests check the new endpoints. What the page does on a click has no test (#73): it was walked once with headless Chrome over six cases (English, Spanish, no company, extraction at startup, LLM down, server error), all as expected.

**Issues:** closed #60. Opened #73.

## 2026-12-03 — Globex is the default company, and the scripts read which companies to work on from a file

**Purpose:** #64: make the English company (Globex Games) the one the demo shows and the app uses by default, with both companies in the Docker image, and stop naming `lamanija` by hand in the scripts and the CI, so switching company or language is one change. Includes a review of the whole change and the fixes it found.

**Input:** `data/companies.jsonl` (new); the `language` of each `data/<company>/company.json`; `APP_LANGUAGE` and `SAMPLE_COMPANY`.

**Output:**
- `data/companies.jsonl` lists the companies with an `active` flag; both are active. `scripts/companies.py` reads it. Format in `docs/DATASET.md`.
- The scripts take the company as an optional argument: with none, the checks (`check_dataset.py`, `evaluate_retrieval.py`, `smoke_test.py`) run over every active company, and the one-company scripts use the single active one or ask for a name. The CI has one `evaluate_retrieval.py` line without a company.
- `APP_LANGUAGE` defaults to `en`. The image sets `SAMPLE_COMPANY=globex` and `APP_LANGUAGE=en` and carries both companies.
- `build_prompt`, `LLMAnswerer`, `answer_from_commitments` and `due_state` require the language; `PROMPT_PATH`, `NO_PROJECT`, `DEGRADED_TEXT` and `TOO_LONG_TEXT` are gone.
- `evaluate_extraction.py` says which company the database holds when it is not the one asked for, instead of a `KeyError`.
- README, `docs/DATASET.md`, `docs/MEASUREMENTS.md`, `docs/demo/answers.md` and `.env.example` follow Globex as the default.
- Decisions: "The companies the scripts and the CI act on are listed in `data/companies.jsonl`; both are active", "The answering code takes the language as a required argument", "The Docker image sets the sample company; the app does not read the list of companies", and the note "Refined 2026-12-03" on "The language of the app is the `APP_LANGUAGE` setting".

**Logic:**
1. Two different things decide a company: `data/companies.jsonl` says which companies are checked on every change; `SAMPLE_COMPANY` (set by the `Dockerfile`) says which one the app loads into its database at startup. The image carries the files of both, but the database holds one at a time (several at once is #66).
2. A script resolves its company in this order: the name on the command line, else the active ones. Scripts that start the app or build the chat take the language from that company's `company.json`, not from the environment, so a company never runs in the other language.
3. The app checks that `APP_LANGUAGE` and the sample's language agree only when it loads the sample itself; a company loaded by hand with `load_dataset.py` is not checked (README, "Known limitations"; storing each company's language is noted in #66).
4. The Docker smoke test asks the running container which company it loaded, checks that it is active in the list, and starts the container again in the other language to see it refuse to start.

**Important assumptions:**
- `check_dataset.py` fails if a folder of `data/` with a `company.json` is not listed in `data/companies.jsonl`, so a new company cannot be left out of the list by accident.
- `evaluate_extraction.py` tells the company of the database by the prefix of the people's ids (`<company>-pNN`).
- The scripts ignore `APP_LANGUAGE` from the environment: the language is the company's.
- `save_extraction.py` still requires the company, since its argument is followed by a list of files and it writes into the company's folder.
- `evaluate_chat.py`, `chat_bank.py`, `measure_latency.py`, their usage examples, the README and `docs/MEASUREMENTS.md` commands, and `tests/test_evaluate_chat.py` and `tests/test_measure_latency.py` stay on `lamanija`: it is the only company with a chat bank (#68, with a comment listing them).
- The README keeps `lamanija` in the extraction evaluation steps (its reference numbers are of `lamanija`) and in the bank sensitivity check (its text lists Spanish phrases).
- The README example is the Edna question answered by Claude Sonnet 5.5 (`docs/demo/answers.md`), as the decision on the demo answers set.
- Someone running the app outside Docker with `SAMPLE_COMPANY=lamanija` and no `APP_LANGUAGE` now gets a startup error, since the default is `en`; the error says to set both.

**Location:** `data/companies.jsonl`, `scripts/companies.py`, `.github/workflows/ci.yml`, `app/config.py`, `app/answering/` (`prompt.py`, `llm_answerer.py`, `ordering.py`), `Dockerfile`, `.env.example`, every script under `scripts/` that takes a company, `scripts/quality/checks/smoke_test.py`, `smoke_test_docker.py`, `scripts/quality/evals/evaluate_chat.py`, `evaluate_ingestion.py`, `evaluate_extraction.py`, `README.md`, `docs/DATASET.md`, `docs/MEASUREMENTS.md`, `docs/demo/answers.md`. Commits `0e00f79`, `8a17f78`, `6c9970c`, `73504fa`, `9257b7c`, `ac04dfd` (code) and `acd0724`, `7a47eb8`, `423724a` (docs).

**Tests:** `tests/test_companies.py` (new: the errors of the file and how a company is resolved); `tests/test_sample.py` (moved to Globex, plus a test that every company of the list loads as the sample in its own language); `tests/test_saved_extraction.py` and `tests/test_evaluate_ingestion.py` moved to Globex; `tests/test_answering.py` passes the language explicitly. 329 tests pass, and every CI command was run on the final state: the dataset check, the judge check, the retrieval check and the smoke test on both companies, and the Docker smoke test. La Manija was also started as the sample by hand in Spanish: it loads its saved extraction and answers "esta semana" as before.

**Issues:** closed #64. Opened #74.

## 2026-12-03 — Audit of the whole codebase before tagging v0

**Purpose:** #69: review `app/`, `scripts/` and `tests/` on purpose, as a reader of the public repo would, instead of piece by piece as each unit closed. Look for bugs, dead or duplicated code, names and docstrings that no longer match, broken conventions, security issues, and user-facing text written outside its per-language table. Every finding is fixed on the spot when it is small, or goes to an issue.

**Input:** the code at `2f2896c`. Criterion agreed before starting: a finding is fixed on the spot if it fits in one commit, needs no design decision and does not change what the app does for the user; anything else goes to an issue.

**Output:**
- `app/`: an answer of the model with a list, an object or a number where the response contract asks for text crashed the validation (`TypeError`), which failed `POST /documents` and stopped the app at startup with `COMMITMENTS_SOURCE=extraction` or a hand-edited saved extraction; such an item is now left out and logged like any other invalid one. `CompanyInfo` declares `language`. The unused `DocumentSource` Protocol and the Python tutorial comments of `config.py` are gone. No user-facing text was found outside its per-language table.
- `scripts/`: question versions are compared by number (`v10` after `v9`) in the chat bank and the retrieval evaluation. The Docker smoke test reads the saved extraction the app loads and checks "this week" with the app's range. `measure_latency.py` no longer gives a question that never reached the LLM the tokens of the previous one. Stale docstrings and comments fixed in `evaluate_chat.py` (which also writes "no date" in the company's language), `run_log.py` and `check_dataset.py`; `orgchart.py` reads and writes UTF-8.
- `tests/`: `test_config.py` no longer depends on the shell (an exported `OWNER_ID` or `<TASK>_LLM_*` failed four of its tests); two duplicated tests removed; `test_evaluate_ingestion.py` typed so it needs no `type: ignore`.
- README: a known limitation, that changing `SAMPLE_COMPANY` on a database that holds another company mixes both.
- Findings left for other issues, as comments: #66 (two companies in one database mix: measured, 48 documents and 145 commitments of both), #59 (a raw error for an invalid `REFERENCE_DATE`; the page says "server unreachable" for any failed `/chat` and stays disabled silently if `/page-texts` fails; `check_llm.py` prints a traceback if Ollama's `/api/ps` fails), #40 (`POST /documents` has no limits on id or text), #68 (the chat judge reads Spanish only), #13 (the Ollama and OpenAI-compatible clients have no tests).
- Decisions: the note "Refined 2026-12-03" on "One ingestion path for every source; the dataset is an adapter".

**Logic:**
1. Three passes, one folder at a time, in order of how much a reader looks at it and how much can break: `app/`, then `scripts/`, then `tests/`. Each pass listed its findings with a label (fix now, new issue, comment on an existing issue) and was approved before anything changed.
2. Suspected bugs were confirmed by running them before being listed: the parser crash with a small script, the mixing of two companies by loading both into one database, the shell dependence of `test_config.py` by exporting the variables.
3. Each fix is its own commit; a fix that changes behaviour comes with a test that fails without it.
4. Most of what was found in `scripts/` was latent: it holds today only because of the data (every version is `v1`, each company has one saved extraction, both reference dates are a Monday) and would fail the day that changes.

**Important assumptions:**
- An extracted item with a value of the wrong type is treated like any other item that breaks the response contract: left out and logged, not an error of the whole document ("The response contract is a list of five fields; ids are assigned by the app").
- Question versions follow the `vN` format of `docs/DATASET.md`; `version_number` in `scripts/dataset/retrieval_bank.py` raises `ValueError` on any other shape.
- The Docker smoke test checks the app against its own definitions (`find_saved_extraction`, `WEEK_DAYS_AFTER_TODAY`), not against a copy of them, so it tests the container, not the rules.
- `test_config.py` clears the LLM variables with the same pattern as `test_llm_settings.py`, plus the fixed list of the other variables `Settings.from_env` reads.
- Not changed on purpose: the `ROOT` and `sys.path` lines at the top of each script (they let a script run by path; removing them means packaging `scripts/`); `check_dataset.py` keeping its own document parser (a checker should not depend on the code it checks); `save_extraction.py` raising on an answer file that is not JSON (a maintainer's tool); the tests reading the real `data/globex` and `data/lamanija` (they check what ships).
- Not reviewed line by line: the question specifications `scripts/dataset/*_globex.py` and `*_lamanija.py` (data, checked by `check_dataset.py` in CI).

**Location:** `app/extraction/parse.py`, `app/ingestion/dataset.py`, `app/ingestion/__init__.py`, `app/config.py`, `scripts/dataset/` (`retrieval_bank.py`, `chat_bank.py`, `check_dataset.py`, `orgchart.py`), `scripts/quality/checks/smoke_test_docker.py`, `scripts/quality/evals/` (`evaluate_retrieval.py`, `evaluate_chat.py`, `measure_latency.py`), `scripts/quality/run_log.py`, `tests/`, `README.md`. Commits `49dc6c4` to `0e0f6e8` (code and tests) and `0da17c1` (README).

**Tests:** new: wrong-type values in an extracted item (`tests/test_saved_extraction.py`), `v10` against `v9` (`tests/test_chat_bank.py`, `tests/test_evaluate_retrieval.py`), a question that does not reach the LLM reports no tokens (`tests/test_measure_latency.py`); the two behaviour fixes with a test were checked to fail without the fix. Removed: two duplicated tests (one of them parametrized three times). 332 tests pass; the dataset check, the smoke test on both companies and the Docker smoke test pass on the final state.

**Issues:** closed #69. Opened #75.
