# Decisions

Real choices between alternatives, newest at the top. This file is also filled in with each /close-feature.

Superseded decisions are in [DECISIONS_ARCHIVE.md](DECISIONS_ARCHIVE.md); this file keeps the ones still in force.

## V0 is tagged before it is tested on another PC
Date: 2026-12-03
Chose: tag `v0` with points 1–6 of the definition of done in `docs/SPEC.md`; point 7 (runs on another PC) is deferred to #47.
Rejected: running #47 before the tag (it needs another machine and another person, and nothing else blocks V0).
Source: issue #53.

## The Docker image sets the sample company; the app does not read the list of companies
Date: 2026-12-03
Chose: the `Dockerfile` sets `SAMPLE_COMPANY=globex` and `APP_LANGUAGE=en` and carries both companies, so the other one is a setting away. The Docker smoke test reads the company from the running container and fails if it is not active in `data/companies.jsonl`.
Rejected: the app loading the first active company of `data/companies.jsonl` (that file says what is checked, not what is shown: activating a company to check it would change the demo, and two active companies leave the choice to the order of the lines); the image carrying only the default company (#65 lets the page switch between them).
Source: issue #64, commit 6c9970c.

## The answering code takes the language as a required argument
Date: 2026-12-03
Chose: `build_prompt`, `LLMAnswerer`, `answer_from_commitments` and `due_state` have no default language, and the Spanish-only shortcuts (`PROMPT_PATH`, `NO_PROJECT`, `DEGRADED_TEXT`, `TOO_LONG_TEXT`) are gone; the evaluation scripts take the language from the company.
Rejected: defaulting them to `en` like `APP_LANGUAGE` (a caller that forgets the language would get English over Spanish data with no warning, the same trap reversed).
Why: `evaluate_chat.py` had silently measured the Spanish prompt states on any company.
Source: issue #64, commit 8a17f78.

## The companies the scripts and the CI act on are listed in `data/companies.jsonl`; both are active
Date: 2026-12-03
Chose: a file committed to the repo, one line per company with an `active` flag (format in `docs/DATASET.md`); with no company on the command line, the checks run over every active one and the one-company scripts use the single active one or ask for a name. Both `globex` and `lamanija` are active.
Rejected: an environment variable (it does not reach the CI); a constant in `app/config.py` (the dataset scripts do not import `app/`); only the English company active, as #64 first proposed (`lamanija` is in the image and will be in the page, #65, and checking it costs seconds of CI and no tokens).
Source: issue #64, commit 0e00f79.

## The company panel reads the store through `GET /company` and `GET /documents/<id>`
Date: 2026-12-02
Chose: the page's company panel asks `GET /company` (company, user, people with their manager, projects, documents without text) and `GET /documents/<id>` (one document with its text, when it is opened). Both read what the store holds, so documents sent to `POST /documents` show up too.
Rejected: one response with every text (24 documents sent to open a panel); reading the dataset files (the panel would show the sample, not what the chat answers from).
Why: every stored document becomes readable by whoever reaches the port, as the app has no authentication; binding the port to localhost is #55.
Source: issue #60, commit b666eee.

## The chat page's texts are one JSON file per language, asked for with `GET /page-texts`
Date: 2026-12-02
Chose: `app/static/locales/<language>.json`, the same keys in each, `{name}` slots for values; the page asks `GET /page-texts`, which answers the language of `APP_LANGUAGE` and its texts, and fills them in. A test checks that every language has the same keys.
Rejected: the server writing the texts into the HTML before sending it (switching language from the page, #65, would mean reloading it); tables in Python like the answering texts (they are read by the page's script, not by the server).
Source: issue #60, commit b666eee.

## The app is not tuned to the local model; the target is a capable model behind an API
Date: 2026-12-02
Chose: the answers the local model (`qwen2.5:14b`) gets wrong are a known limitation, not work; the demo shows answers from Claude Sonnet 5.5, labeled as such (`docs/demo/answers.md`), until the API backend is tried (#43).
Rejected: tuning prompts or adding retrieval rules until `qwen2.5:14b` answers well (work lost when the model changes, and rules instead of a model go against the product); a demo with the local model's answers (it shows the model's limit, not the app's).
Why: a better model already solves the problems found. Given the same prompts, Claude named every commitment of a week or of another person and filtered by direction without adding any, where `qwen2.5:14b` named from a quarter to three quarters of them (#72); tuning for the local model would work around its limit, not fix the app.
Source: issues #54, #72.
Refined 2026-12-03: the README screenshots show `qwen2.5:14b`'s answer to a question it gets right (the same commitments as Claude), captioned with the model; Claude's answers stay in `docs/demo/answers.md` (#52).

## The answering prompt, its states and its fallback texts are picked with `APP_LANGUAGE`
Date: 2026-12-01
Chose: one prompt file per language (`answer_question.md` in Spanish, `answer_question.en.md` in English) and one table per language for the states of a due date, the words the app writes into the prompt and the fallback texts, all read with `Settings.language`, as the retrieval rules are. The Spanish prompt is unchanged.
Rejected: choosing by the language of the question (a Spanish question to the English company would get the Spanish prompt over English lines); one prompt for both languages (it changes the Spanish one that already works, and only the Spanish one is measured, #68); internal English states translated when the line is built (the model reads and copies the state into the answer, so each language needs its own word anyway).
Source: issue #63, commit ad74e18.

## The language of the app is the `APP_LANGUAGE` setting
Date: 2026-12-01
Chose: `APP_LANGUAGE` (`es` or `en`, default `es`) is read once into `Settings.language` and handed to the retrievers: one language at a time, picked before the app starts. The `language` of `company.json` stays as a fact about the company that the dataset check still requires.
Rejected: the language coming from the loaded company (the person picks the language first and the company within it, and the page cannot choose a language that way later, #65); a variable called `LANGUAGE` (many systems set it for gettext and the environment wins over `.env`).
Source: issue #62, commit 91c92fd.
Refined 2026-12-03: the default is now `en`, the language of the default company (#64, commit 8a17f78).

## The retrieval rules read the phrases of one language, the configured one
Date: 2026-12-01
Chose: the phrases the rules understand are one table per language (`SPANISH`, `ENGLISH` in `app/answering/retrieval.py`) and a question is read only with the table of `Settings.language`. A new language is a new table, a retrieval bank and a company.
Rejected: reading the phrases of both languages at once (a word with another meaning in the other language could narrow a result wrongly); detecting the language of each question (a detector that can fail, and the answering prompt is in one language anyway).
Source: issue #62, commit 1ae2cfa.

## The English demo uses a second company, translated from `lamanija`
Date: 2026-11-29
Chose: `data/globex/` (Globex Games) is `lamanija` translated: the same commitments, dates and document numbering under its own prefix, English texts and new Simpsons-themed names. `lamanija` stays as the Spanish sample; `SAMPLE_COMPANY` picks one.
Rejected: generating new documents (more work, and the two companies would no longer be comparable commitment by commitment); translating `lamanija` in place (the Spanish sample would be lost).
Source: issue #61, commit ad3c637.
Refined 2026-11-29: not a literal translation; the names, the CEO's lines and his trait in `story.md` were rewritten. The commitments are the same.

## Each company states the language of its data in `company.json`
Date: 2026-11-29
Chose: `language` (`es`, `en`) is a required field of `company.json`, checked by `check_dataset.py`; the retrieval rules (#62) and the answering prompt (#63) read it.
Rejected: choosing the language per session or in the page (#65); detecting it in each question (the company and its prompt could disagree).
Source: issue #61, commit 001ba66.
Refined 2026-11-29: the document generator (`data/generation/`) reads it as well.
Superseded in part 2026-12-01: the app no longer reads it; the language of the app is the `APP_LANGUAGE` setting ("The language of the app is the `APP_LANGUAGE` setting"). The field and its check stay.

## No text hash in the dataset: git is the record of edited texts
Date: 2026-11-29
Chose: the `expected` files no longer carry `text_sha256`, and `check_dataset.py` loses `--stamp` and the check that failed when a text changed after being accepted. A reviewed text is simply committed.
Rejected: keeping the hash (in a one-person repo git already records every edit to a text, and the hash added a step every time a document was touched, for a protection git's diff gives too).
Why: what the hash forced, re-checking a text against its `expected` file after an edit, stays as a rule in `CLAUDE.md`.
Source: this commit.

## The sample's commitments come from a saved real extraction, and `expected` leaves the app
Date: 2026-11-13
Chose: `COMMITMENTS_SOURCE` is `saved` (the default) or `extraction`. `saved` loads the extraction described in "A saved extraction is a JSON file..." and the chat page says which model made it and when. `ExpectedCommitmentsReader` is removed; the evaluation scripts still read the `expected` files themselves. The image copies `data/lamanija/extracted/` instead of `expected/`.
Rejected: keeping `expected` as a source (no real use has an answer key, and the demo would show an idealized answer instead of what an extraction gives, errors included).
Why: the saved extraction is Claude's, 70 of the 73 expected commitments (README, "Evaluate the extraction").
Source: issue #58, commit c37f07b.
Superseded 2026-12-03 in part: the image copies the saved extraction of both companies (see "The Docker image sets the sample company..."). The rest holds.

## A saved extraction is a JSON file of names, in `data/<company>/extracted/`
Date: 2026-11-13
Chose: `<YYYYMMDD>-<model>.json` (`-N` if the same model repeats that day) with a header (id, company, model, date) and, per document, what the extractor answered, with names; loading turns names into ids through the same validation as a live answer. The app loads the newest file of the company (the last by name); older ones stay as history. Format in `docs/DATASET.md`.
Rejected: a SQLite file (binary, not reviewable in a diff, tied to the tables of the app).
Rejected: ids in the file (the script that writes it would hide a name the model got wrong, and the live validation could not be reused).
Rejected: a variable to choose between files, or stopping when there are several (a selector is not what the app is for; adding a file is how it gets updated).
Source: issue #58, commits 5af8d0e and c37f07b.

## `scripts/` is grouped by role and is a package with absolute imports
Date: 2026-10-29
Chose: `scripts/operate/` (load, extract, check the LLM), `scripts/dataset/` (dataset checks and the two question banks), `scripts/quality/` (the judge and the run log, `checks/` without an LLM, `evals/` with a real one). `scripts` is a package: scripts import each other as `from scripts.quality import run_log`, and each one puts the repo root in `sys.path` when run by path. The question files of each company load as `scripts.dataset.<bank>_<company>`; pytest's `pythonpath` is only `.`.
Rejected: flat names with every subfolder added to the path (the `sys.path.insert` calls multiply and a repeated name shadows another silently); `python -m scripts...` (changes every documented command and adds nothing over the package).
Why: what is product (`operate/`) is told apart from the quality evidence (`quality/`) at a glance, and the end-to-end evaluation (#21) is written in the final layout.
Source: issue #32, plan in `docs/PLAN.md`.

## The ingestion check is a manual script with a real LLM, plus a CI test with a scripted extractor
Date: 2026-10-29
Chose: `scripts/evaluate_ingestion.py` runs by hand with the extractor and the answerer of the environment and logs its runs; `tests/test_evaluate_ingestion.py` (run by the CI with `pytest`) checks the accounting of its stages with a scripted extractor that makes errors on purpose, and says nothing about any model.
Rejected: the script in the CI (the CI has no Ollama and no API keys).
Rejected: the script alone (a change to the accounting of the stages would go unnoticed until someone ran it with a real LLM).
Source: issue #35, commit a23ef56.

## The ingestion is measured in four stages on the documents the question needs, and a commitment is blamed on the first stage that lost it
Date: 2026-10-29
Chose: extraction, storage, retrieval and answer are measured apart, before and after the new document. Retrieval and answer are asked only for what the previous stages delivered (an expected commitment the extractor missed is not counted again as lost in retrieval), and only the new document is isolated. Only the 14 documents that the two `Q5` questions need are loaded, and both questions are asked.
Rejected: one end-to-end number (a loss could not be placed).
Rejected: counting a loss in every stage it shows in (the same error would weigh several times).
Rejected: loading the 24 documents, or reusing a database extracted earlier (more calls for the same question; a stored database stops representing the app when the extraction prompt or the model changes).
Why: the check exists to place where a commitment is lost or added; the retriever on the full load is measured by the retrieval bank and #21.
Source: issue #35, commit a23ef56.

## The length of the chat's answer is not limited, in the prompt or in the client
Date: 2026-10-21
Chose: the answering prompt carries no length instruction and `OllamaLLM` sends no cap on the tokens written; the only bound is the timeout of each attempt (`LLM_TIMEOUT_SECONDS`, 120 s). The client of Claude needs a cap because the API asks for one, and uses 8192.
Rejected: "respondé en 10 líneas como máximo" in the prompt (the answers said 262 to 287 of the 564 needed commitments, against 365 to 397, and 16 of 64 still passed 10 lines).
Rejected: a cap of tokens in Ollama (4096 would have cut none of the 148 answers measured and bounds the wait at about 95 s, so with a 120 s timeout it adds little).
Why: what makes a question slow is how much the model writes (500 or 2700 tokens for the same question), and a limit trades completeness for time.
Source: issue #38, `docs/MEASUREMENTS.md`.

## Each task that calls an LLM has its own LLM settings, and a task with any of its own inherits nothing
Date: 2026-10-21
Chose: `Settings.llm_for(task)` for the tasks of `LLM_TASKS` (`extractor`, `answerer`), read from `<TASK>_LLM_*`. A task without those variables uses the default `LLM_*`; one with any of them takes everything from its own and, if something is missing, the app refuses to start naming the variable. `anthropic` and `openai_compatible` have no default model and need a key. Each task gets its own client.
Rejected: one LLM for the whole app (a model that is better at one task could not be used there).
Rejected: inheriting variable by variable (the key of one provider could reach another, and the error would be an authentication failure far from its cause).
Rejected: a default model for Claude (it assumes a price and an availability the app cannot know).
Why: a wrong configuration should stop at startup with the name of the variable, not fail later in a call that may cost money.
Source: issue #38, `app/config.py`.

## Claude has its own client with the Anthropic SDK, not the OpenAI-compatible one
Date: 2026-10-21
Chose: `LLM_BACKEND=anthropic` builds `AnthropicLLM`; `anthropic` is a new dependency and the other backends do not change.
Rejected: pointing `openai_compatible` at an Anthropic endpoint that speaks the OpenAI protocol (no new dependency, but it was not tried here and the SDK is what Anthropic recommends for Claude).
Source: issue #38, commit 84e676a.

## The app loads a sample company at startup, with its commitments read from the `expected` files
Date: 2026-10-21
Chose: with `SAMPLE_COMPANY` set (the image sets `lamanija`) and an empty database, `create_app` loads the 24 non-held-out documents and their commitments from `data/lamanija/expected/`; `COMMITMENTS_SOURCE=extraction` sends the documents through the configured LLM instead. The image copies only the files that loading needs. "Today" is `REFERENCE_DATE`, else the sample's `reference_date`, else the system date.
Rejected: a loader run on the host (the container stays empty); extracting by default (needs a key or a long wait, and the chat would read as a measure of the extraction); sending the dataset through `POST /documents` (same wait, and the app would depend on a client); loading whenever the database is empty with no variable (tests and local runs would load it).
Source: issue #36, `app/ingestion/sample.py`.
Refined 2026-10-21: it loads whenever a document of the sample is missing from the database, not only when it is empty, so an interrupted load is completed on the next start.
Superseded 2026-11-13 in part: the commitments come from a saved extraction by default, not from the `expected` files (see "The sample's commitments come from a saved real extraction..."). The rest holds.
Superseded 2026-12-03 in part: the image sets `globex` and carries both companies (see "The Docker image sets the sample company..."). The rest holds.

## The database lives and dies with the container
Date: 2026-10-21
Chose: no volume in `compose.yaml`: the SQLite file is inside the container and `docker compose down` deletes it, so every `up` starts from the sample. The README says how to clean up.
Rejected: a named volume (leaves a file on the person's machine and keeps an old sample after an update; trying the app for a while needs no persistence); a host folder mounted (permission problems between the container user and the host's).
Source: issue #36.

## The chat is measured by handing it a list, not by running the retriever
Date: 2026-10-19
Chose: `app/answering/llm_answerer.py` has `answer_from_commitments(llm, question, commitments, catalog, today, ...)`, which `LLMAnswerer.answer` calls once the retriever has chosen; `scripts/evaluate_chat.py` calls it with the list of each question of `chat_bank.jsonl` (needed commitments plus noise, from the `expected` files), so the real prompt, context check and failure handling are measured and the retrieval is not.
Rejected: a stand-in retriever that returns the fixed list (an object that imitates a protocol to get through a door the code does not have); calling `build_prompt` and the LLM from the script (the context check and the failure handling would be copied, and they are what the degradation checks test).
Source: issue #16.

## The answers to the chat are judged with rules, not with a second LLM
Date: 2026-10-19
Chose: `scripts/chat_judge.py` finds each commitment given in the answer by the words of its `what`, then checks people, direction (on lines with an arrow) and due date, and flags lines that claim an unknown commitment. `scripts/check_chat_judge.py` checks it on hand-written answers before its numbers are read.
Rejected: an LLM as judge (its cost grows with every run and every question, its own variability adds to the one measured, and it measures well only if it is stronger than the model under test, which a local model is not); the half-of-the-words heuristic it replaces (it cannot see a changed person or date, or an invented commitment).
Why: a bank of about 75 questions run several times per model needs a judge that costs nothing and gives the same verdict twice; the price is that paraphrases the rules do not see are lost (documented in `docs/DATASET.md`, "Chat bank").
Source: issue #16.

## The chat bank reuses the engine and the questions of the retrieval bank, and adds the noise
Date: 2026-10-19
Chose: `scripts/chat_bank.py` imports the conditions, context and `expected` reader of `scripts/retrieval_bank.py`; the questions of the retrieval bank that the LLM can decide from its prompt are taken by id (their rule stays in one place) and nearly every question gets kinds of noise (not the open question, nor "mi jefe"), each a condition, stored in `chat_bank.jsonl` as ids with their reason. New questions cover what an LLM can get wrong, not what the rules can.
Rejected: a second engine for the chat bank (two copies of the meaning of "esta semana" or "vencidos" would drift); questions that need the org chart, roles or areas (the LLM never sees them, so they test nothing it controls).
Source: issue #16.

## Ollama gets its own client, and the context window is set by the app
Date: 2026-10-17
Chose: `LLM_BACKEND` is `ollama` (default, native `/api/chat`), `openai_compatible` (the previous client, `/v1`) or `fake`. `LLM_CONTEXT_TOKENS` (default 10240 with Ollama) is sent to Ollama as `num_ctx` and is also the limit `LLMAnswerer` compares the prompt with, so both cannot differ. A prompt estimated not to fit (characters / 3, 5% margin) is not sent: the answer is `degraded` with the list of commitments.
Rejected: keeping only the `/v1` client (measured with Ollama 0.19.0: it ignores `num_ctx`, so the app cannot set the window); only reading the window with `/api/ps` (the server's operator decides it and the app cannot guarantee it); counting tokens with the model's tokenizer (a library per model, while `LLM_MODEL` is configurable); cutting the list or splitting the question into several calls (for V0, degrading and saying so is enough).
Why: the right answer for a prompt that does not fit is open. A later version should handle it properly (for example, fewer commitments chosen by relevance, or several calls combined); until then the user gets the list and a clear message, never a silently cut answer.
Source: issue #27.
Refined 2026-10-21: `anthropic` joins the backends (see "Claude has its own client with the Anthropic SDK, not the OpenAI-compatible one").

## Env files are loaded by the app's own code
Date: 2026-10-17
Chose: `Settings.from_env()` reads `.env` and `.env.secrets` from the project root with a few lines of standard library, so the app and every script see them; variables already set in the shell win.
Rejected: `python-dotenv` (a new dependency for a dozen lines); `uv run --env-file` (every invocation must remember the flag, or the setting is ignored); leaving `uv run` without them (`REFERENCE_DATE` ignored in local scripts).
Source: issue #29, commit a6149b5.

## The Docker image carries only `scripts/check_llm.py`
Date: 2026-10-17
Chose: the `Dockerfile` copies `app/` and `scripts/check_llm.py`, the one script documented to run inside the container (`docker compose run --rm app python scripts/check_llm.py`).
Rejected: copying all of `scripts/` (development tools such as the evaluations and the extraction would sit in the production image; the loader cannot run there anyway because `data/` is not in the image).
Source: issue #29, `Dockerfile`.
Superseded 2026-10-21 in part: the image also carries the files of `data/lamanija/` that loading the sample needs (see "The app loads a sample company at startup..."). The rest holds: no development scripts.
Refined 2026-10-29: the script now lives at `scripts/operate/check_llm.py` (#32).

## "Today" is `REFERENCE_DATE`, else the system date
Date: 2026-10-17
Chose: `Settings.today` is `REFERENCE_DATE` if set, else the system date, read on every question. The dataset's date is no longer stored in the database (`dataset_meta` is gone).
Rejected: storing the dataset's date at load time (a database loaded before the table existed had none and fell back to the system date without a sign; a date frozen in the data is wrong for real use).
Source: issue #29.

## The model is spoken to in Spanish, and the overdue state is called `atrasado`
Date: 2026-10-16
Chose: the answering prompt and what the code adds to it (the date, the question, the states `atrasado`, `pendiente`, `sin fecha`) are in Spanish, like the data and the users' questions. `atrasado` and not `vencido`.
Rejected: an English prompt (measured with `scripts/evaluate_chat.py`, it was not better: 72 to 81 of about 140 needed commitments against 82 and 85); `vencido` as the state (the model read "¿qué vence esta semana?" as a question about what is already overdue and answered that nothing was: 0 of 14 needed commitments, twice; the prompt now also says what "vence" means).
Why: the extraction prompt (`app/prompts/extract_commitments.md`) is still in English. It works, and changing a working prompt needs its own measurement; no command extracts the dataset with the real backend yet (#15).
Source: issue #18, commit fee57a4.

## The code orders and labels the commitments; the LLM only filters and writes
Date: 2026-10-16
Chose: after the retriever, `app/answering/ordering.py` groups the commitments by project (nearest project deadline first, then id; no project last), orders each group by due date (undated last) and labels each one `atrasado`, `pendiente` or `sin fecha` against "today". The prompt gets the list already in that shape; the LLM keeps what answers the question and writes the answer in that order.
Rejected: the LLM sorting and labelling (a 14B model drops and misplaces lines, and "overdue" is a date comparison); acting on the LLM's answer to sort it (it would break the natural-language text); sorting inside `RuleRetriever` (any later retriever would have to repeat it).
Why: "atrasado" only says the date passed; V0 has no commitment status, so nothing says whether it was done.
Source: issue #18, commit 94fc9e5.

## `Answerer.answer` returns an `Answer`; an LLM failure is a normal response marked `degraded`
Date: 2026-10-16
Chose: `Answer(text, commitments, degraded, people)`, where `people` maps catalog ids to names so the page shows names. If the LLM raises `LLMError` or answers nothing, `POST /chat` still responds 200, with `degraded: true`, a notice and the retrieved commitments.
Rejected: returning a `str` (a failure could not show the commitments); an error status (the page would show nothing); presenting the retrieved list as a normal answer (it can hold commitments that do not fit, and nothing would say that the LLM failed).
Source: issue #18, commit 94fc9e5.

## The CI runs the dataset check and the strict retrieval evaluation
Date: 2026-10-15
Chose: after the unit tests, `.github/workflows/ci.yml` runs `scripts/check_dataset.py` and `scripts/evaluate_retrieval.py lamanija --strict --no-log`, so a push fails if the dataset and its retrieval bank disagree or if a question loses commitments without declaring a `known_gap`.
Rejected: leaving both checks to be run by hand before pushing (a regression of the retrieval or an edit of the `expected` files could reach main unnoticed).
Why: the cost is a few seconds per push; the price is that a deliberate change of the dataset must also update the bank or declare the gap.
Source: issue #17, commit 154d70a.
Refined 2026-10-20: `ci.yml` also runs `scripts/check_chat_judge.py`, which uses a made-up company defined in the script, so it needs no dataset and no LLM, and fails if the judge of the chat stops telling apart the ways an answer goes wrong (issue #16).
Superseded 2026-12-03 in part: both checks run over the active companies of `data/companies.jsonl` (see "The companies the scripts and the CI act on..."). The rest holds.

## The retrieval is measured on a database built from the `expected` files, not on the extracted commitments
Date: 2026-10-15
Chose: `scripts/evaluate_retrieval.py` loads the commitments of the `expected` files into a temporary database (with and without the held-out document) and runs the retriever on it, so the ids of the questions match and an extraction error cannot count against the retrieval.
Rejected: measuring on the commitments stored from a real extraction (their ids are numbered by the model and do not match the questions, and a missed commitment would be blamed on the retrieval); comparing by content on the real database (that is the end-to-end measurement, issue #21).
Why: the point of the bank is to attribute a failure to one stage.
Source: issue #17, commit 830de17.

## The rule-based retrieval narrows only when it understands the phrase; otherwise it widens
Date: 2026-10-15
Chose: a rule filters only for the phrases it handles ("esta semana", "la semana que viene", "mi jefe", "el jefe de X", a person); a phrase it does not handle ("la semana pasada", "el jefe de QA") applies no filter. A person named with no word about the user means all of their commitments, not only those shared with the user.
Rejected: reading "semana" or "jefe" as this week or my boss whatever surrounds them (the bank measured 35 commitments lost that way); one rule per phrase until every phrase is covered (it does not scale; an LLM reading the question can replace the rules later, see issue #22).
Why: the LLM that answers can discard extra commitments but cannot recover the ones the retrieval dropped.
Source: issue #17.
Refined 2026-10-15: only "esta semana", "en la semana", "durante la semana", "semana actual" and "la semana que viene" (and its variants) filter by date; any other mention of a week applies none. Parts of a name that are also ordinary words ("van") count only inside the full name, "con" speaks of the user only right before a person, and "me" only with a verb of promising or owing ("me prometió"); "mi", "mis" and "yo" do not.

## The retrieval has its own bank of questions, apart from the acceptance questions and from the chat bank
Date: 2026-10-15
Chose: `data/<company>/retrieval_bank.jsonl`, with questions grouped by category (the angle they probe) and measured by `scripts/evaluate_retrieval.py`. `questions.jsonl` stays as the V0 acceptance questions; the chat gets its own bank and script (issue #16), fed with controlled input so the LLM is measured apart from the retrieval.
Rejected: a `v2` of `questions.jsonl` (it mixes the "done" criterion with a stress test; the combined question of #20 is one question of the bank); one bank for retrieval and chat (a wrong answer could not be traced to a stage, and the chat needs inputs the retrieval would not produce).
Source: issues #17, #16 and #20.
Refined 2026-10-15: a question may declare a `known_gap` (an accepted loss, with its issue); it is a status and not part of the question, so it can change without a new version. `--strict` fails only on losses without one.

## The answers of the retrieval bank are computed from conditions, not written by hand or by the retriever
Date: 2026-10-15
Chose: each question is a condition over one commitment (`scripts/retrieval_bank_<company>.py`); `scripts/retrieval_bank.py` applies it to the `expected` files without importing `app/`, stores the condition's text as `rule`, and `check_dataset.py` fails if a published answer changes.
Rejected: answers copied from the retriever's output (circular: the test would approve whatever the code does); answers written by hand (73 commitments and 56 questions invite mistakes that cannot be re-checked when the dataset grows).
Why: the answers stay checkable (the rule is in the file) and a changed dataset cannot silently change a published question.
Source: issue #17.

## Evaluation metrics are logged to a JSONL file, not to MLflow yet
Date: 2026-10-15
Chose: each evaluation run appends one line to `runs/metrics.jsonl` (git-ignored) with the commit, flat `params` (retriever or model, prompt hash, dataset, questions version) and flat `metrics`, through `scripts/run_log.py`. The shape is the one MLflow logs, so the history can be moved there.
Rejected: MLflow now (a large dependency and a server for a history of one or two runs; replacing the file is issue #19); comparing runs by hand from separate JSON files (what `evaluate_extraction.py` did).
Source: issue #17.

## Retrieval is one replaceable function; the first version is rules over the question text
Date: 2026-10-15
Chose: `Retriever.retrieve(question) -> list[Commitment]` in `app/answering` is the only thing the chat will know. `RuleRetriever` finds a person, "jefe"/"jefa" (an alias of the person the user reports to) and "semana", and returns every commitment when it finds none. "Involucr..." in the question means all the commitments of a person, otherwise only those shared with the user.
Rejected: giving the LLM tools to query the database (small local models handle them badly, it is slower and the retrieved set cannot be checked; agents are out of V0); an LLM that reads the question to pick filters (one more call that can fail; it can replace the rules later without touching the chat).
Why: the rules cover the acceptance questions and are checked without an LLM; a surname shared by two people picks no one.
Source: issue #17.
Refined 2026-10-15: a person named with no word about the user means any commitment of theirs, not only those shared with the user (see the entry on rules that narrow only when they understand the phrase).

## The extraction evaluation is a standalone script, not part of the app
Date: 2026-10-09
Chose: `scripts/evaluate_extraction.py` holds the logic and reads the database and `data/<company>/expected/`. It pairs commitments inside each document by people and due date (then people only), and sums counts, not percentages, for the totals.
Rejected: a module in `app/` with a thin script (the answer key exists only for synthetic datasets, so the app has no use for it); an endpoint or a step of the pipeline (real documents have nothing to compare with); pairing by commitment id (the extraction numbers commitments in the order the model lists them).
Source: issue #8 (extraction half).

## Commitments store catalog ids, not names
Date: 2026-10-09
Chose: `Commitment` holds `who_id`, `to_whom_id` and `project_id`. The model still answers with catalog names; `parse` checks them and translates each to its id.
Rejected: storing names (renaming someone in the catalog would break every stored link); storing id and name (two sources of truth).
Why: decided before any real commitment was stored, so no data had to be migrated.
Source: issue #14, commit 80b86a7.

## Extraction runs after the document is stored; if it fails, the document stays
Date: 2026-10-09
Chose: `ingest_document` only stores; `extract_and_store` is a separate step that `POST /documents` runs afterwards. A failed LLM call or a missing catalog is logged, nothing is changed, and the response says `extracted: false`.
Rejected: one all-or-nothing step (an LLM outage would lose the document).
Source: issue #14, commit 3131d62.

## Only the real backend extracts on ingestion; `create_app` takes an optional extractor
Date: 2026-10-09
Chose: `create_app(..., extractor=None)`: without one, `LLM_BACKEND=real` builds an `LLMExtractor` and `fake` extracts nothing (`extracted: false`). Tests pass a stub extractor.
Rejected: extracting with the fake LLM (it returns fixed text, so the table would fill with noise or empty lists).
Source: issue #14, commit 3131d62.

## Saving a document's commitments replaces everything stored for that document
Date: 2026-10-09
Chose: `CommitmentStore.save_document_commitments(document_id, commitments)` deletes the owner's rows for that document and inserts the given list; an empty list clears the document. Re-extracting a document is therefore always safe.
Rejected: upsert by commitment id (a re-extraction that yields fewer commitments would leave stale rows, since ids are `<doc id>-cN`); append-only (duplicates on every re-run).
Source: issue #11, commit 943698d.

## The manual Claude Code backend works on self-contained request files, outside the repo
Date: 2026-10-09
Chose: `scripts/manual_extraction.py export` writes `requests/batch-NN.md` with one full prompt per document (instructions, contract, catalog, text); the owner has an external Claude session, opened in an empty folder, answer `{"<document id>": [...]}`; `import` validates that file. `requests/` and `responses/` are git-ignored.
Rejected: a session inside the repo with a short request (it could read the `expected` files); one file with all 24 prompts (too long to hand over at once).
Why: an LLM only sees what travels in the prompt, so a self-contained request is the same input a paid API would get.
Source: issue #12, commit 3495401.

## The response contract is a list of five fields; ids are assigned by the app
Date: 2026-10-09
Chose: for one document the model answers a JSON list of `{who, to_whom, what, due, project}`; names must be in the catalog. The app assigns the commitment ids. Items that break the contract are reported and left out, never dropped silently.
Rejected: also asking for `due_text` (diagnosis only, the app does not use it) and for ids (they could collide or copy the `expected` ones); failing the whole document on one bad item.
Source: issue #12, commit 3495401; the prompt is `app/prompts/extract_commitments.md`.

## Extraction is three pieces: build the prompt, call the model, parse the answer
Date: 2026-10-09
Chose: `build_prompt` and `parse_response` are shared functions; `LLMExtractor` chains them around `LLMClient.complete`. The manual backend uses only the first and the last, with the owner as the middle step.
Rejected: a fake `LLMClient` that writes the request and raises "answer pending" (an exception standing for something that is not a failure, which the extractor would have to understand).
Source: issue #12, commit 3495401.

## Storage settings live in `compose.yaml`, not in the Dockerfile
Date: 2026-10-09
Chose: `DB_PATH` and the volume mount are set in `compose.yaml`; the Dockerfile only creates a writable `/var/lib/kalia`. Changing the database engine touches compose, not the image.
Rejected: keeping `DB_PATH=/db/kalia.db` in the Dockerfile (the image would carry a SQLite-specific path and change with every storage swap).
Source: issue #10, commit 8c43f03.
Superseded 2026-10-21 in part: `compose.yaml` no longer mounts a volume (see "The database lives and dies with the container"). `DB_PATH` still lives there.

## One ingestion path for every source; the dataset is an adapter
Date: 2026-10-09
Chose: `ingest_document` in `app/ingestion` is the only way a document enters storage; `POST /documents` calls it, and the dataset loader (`DatasetSource`, `DocumentSource` Protocol) feeds it. Held-out documents are ingested afterwards through the endpoint.
Rejected: a standalone loader script that writes to the database (a real incoming mail would need a second path, and the script logic would have to be refactored into the app later).
Source: issue #10, commit 8c43f03.
Refined 2026-12-03: the `DocumentSource` Protocol was removed as unused (#69); `DatasetSource` feeds `ingest_document` directly.

## The generator prompt is a versioned file; new versions go above the old ones
Date: 2026-10-09
Chose: `data/generation/session_prompt.md` holds the prompt given to the generating session, with its version in the header. A new version is added above the previous ones, which stay in the file.
Rejected: one file per version (comparing needs two files open); editing the prompt in place (the previous version is lost, which happened once with v0).
Source: issue #7, commit b45145c.

## Review checks the answer key against the text, not the text against a clean ideal
Date: 2026-10-09
Chose: reviewing a generated document means checking that its `expected` file is true of the text (each commitment present with its `due_text`, nothing else promised, no contradiction with `story.md`). Ambiguous phrases the generator leaves in ("lo miro", "va a estar") stay as material for the evaluation in #8.
Rejected: rewriting texts until they are free of ambiguity (it tunes the test to the extractor; real documents are never that clean).
Source: issue #7, commit b45145c.

## One Claude Code session generates the documents, another reviews and accepts them
Date: 2026-10-09
Chose: the generating session writes the texts, runs `check_dataset.py --allow-pending` and reports; it does not stamp or commit. The reviewing session reads every text against its `expected` file and runs `--stamp`.
Rejected: generating and reviewing in one session (nobody checks the writer's work); one subagent per batch (each starts cold and re-reads all the context, with less consistency between batches).
Source: issue #7, commit b45145c; replaces the external chatbot of `docs/PLAN.md` section 13.
Refined 2026-11-29: there is no `--stamp` any more; the reviewing session accepts the texts by committing them (see "No text hash in the dataset...").

## The synthetic documents are committed to the repo
Date: 2026-10-09
Chose: `data/<company>/documents/` is versioned like the rest of the dataset, so anyone who clones the repo can test the app with the same input.
Rejected: keeping the documents out of git (the `text_sha256` in each `expected` file would point to texts nobody else has, and `check_dataset.py` would have nothing to check outside this machine).
Why: the data is synthetic. This does not cover real or confidential data, which is not decided yet.
Source: issue #6.

## One story file per company, pasted whole into every generation batch
Date: 2026-10-07
Chose: `data/<company>/story.md` lists, per project, a situation and dated facts that no document may contradict. Every batch prompt includes it whole, and new documents add their facts to it before their `expected` files are designed.
Rejected: one story file per project (every batch would need a selection of parts); facts with ids referenced from each `expected` file (ids to maintain and prompts to assemble by hand).
Why: about 60 lines are cheap to paste, and a single file is the one place where consistency between documents is kept.
Source: issue #5, commit 8adbaa5; the rule goes into `data/generation/base.md` in #6.
Refined 2026-10-07: `story.md` has 43 lines today, not about 60.

## Acceptance questions as a versioned JSONL with fixed answer rules
Date: 2026-10-07
Chose: `data/<company>/questions.jsonl`, one line per concrete question with a `version` (`v1`; published questions are never edited, new ones get `v2`), the expected answer as commitment ids, and fixed rules: "this week" is the reference date plus 6 days, without overdue or undated commitments; every commitment counts as open; "my boss" is the user's boss in the catalog.
Rejected: a hand-written table from question to documents (cannot be checked against the data and drifts); one file per version (adding questions stops being adding a line).
Source: issue #5, commit 66925d0; format in `docs/PLAN.md` section 12.
Refined 2026-10-07: the format now lives in `docs/DATASET.md`.

## Expected files carry commitment ids, raw deadline text and negative cases
Date: 2026-10-07
Chose: each commitment in `expected/<document id>.json` has an id (`<document id>-cN`) and both `due` (absolute) and `due_text` (the phrase as written); `mentions` lists commitments of other documents that the text names without promising again; `not_commitments` lists phrases the text must contain that are not commitments.
Rejected: no ids (questions could not cite their answers); only `due` (a failed extraction could not be traced to date arithmetic); leaving out mentions and conditionals (duplicates and false positives would go unmeasured).
Source: issue #5, commit 8adbaa5; format in `docs/PLAN.md` section 12.
Refined 2026-10-07: the format now lives in `docs/DATASET.md`.

## The dataset defines the reference date
Date: 2026-10-07
Chose: `company.json` holds `reference_date` (2026-10-12) and `held_out` (documents left out of the initial load, for question 5); questions do not repeat the date.
Rejected: a date per question (two sources that drift); defining it only in the app configuration (the SPEC says the default comes from the dataset).
Source: issue #5, commit 8adbaa5.

## Synthetic catalog as per-company JSONL files
Date: 2026-10-07
Chose: `data/<company>/` holds `company.json` plus one JSONL file per entity type (`people.jsonl`, `projects.jsonl`); every record has a stable id `<company>-pNN` / `<company>-jNN` and a `company` field. The files are the test fixture; the app stores everything in SQLite.
Rejected: a single JSON file (noisy diffs, any new field touches the whole object); loading the catalog into a database now (the storage module does not exist yet, and the dataset must be readable and reviewable as text).
Why: adding a person, a project or a whole new entity type or company is adding a line or a file.
Source: issue #2, commit eae6c79; layout in `docs/PLAN.md`.
Refined 2026-10-07: the layout is now described in `docs/DATASET.md`.

## LLM failures are raised as `LLMError`
Date: 2026-10-05
Chose: every LLM client raises `LLMError` for failed requests, timeouts and empty answers; callers are expected to catch it and degrade instead of failing the whole request.
Rejected: letting provider exceptions (`openai.OpenAIError`) reach callers (every module would depend on the provider library); returning an empty string on failure (hides the failure).
Source: issue #1, commit 598a918.

## Module contracts are `Protocol` interfaces and frozen dataclasses
Date: 2026-10-05
Chose: each module (ingestion, extraction, storage, answering, llm) exposes a `typing.Protocol`; the shapes passed between them (`Document`, `Commitment`, `Catalog`) are frozen dataclasses in `app/models.py`.
Rejected: abstract base classes (implementations would have to inherit from them); `TypedDict` for the shapes (plain mutable dicts, no attribute access).
Why: any class with the right methods fits, so swapping SQLite or the LLM client needs no change elsewhere.
Source: issue #1, commit 598a918.

## The app is built by a `create_app` factory
Date: 2026-10-05
Chose: `create_app(settings=None, llm=None)` in `app/main.py` builds the app on demand; uvicorn runs it with `--factory`. Without arguments it reads settings from the environment; tests and scripts can pass settings or an LLM directly.
Rejected: a module-level `app = FastAPI(...)` (settings are read when the module is imported, so swapping the LLM in a test needs environment tricks).
Why: the LLM must be replaceable (fake in CI, real locally) without touching the rest of the app.
Source: issue #1, commit 598a918.

## Configuration defaults live in the code only
Date: 2026-10-05
Chose: defaults are written in `app/config.py` (plus the Dockerfile for the two container-specific ones); `.env.example` lists variable names and comments, all commented out and without values.
Rejected: repeating the default values in `.env.example` (two sources that drift, and invites pasting real keys into a committed file).
Why: in Docker an empty variable overrides the default instead of leaving it, so the example lines stay commented.
Source: issue #1, commit 598a918.

## LLM selected by `LLM_BACKEND`, fake injected in code tests
Date: 2026-10-05
Chose: `LLM_BACKEND` (`real`/`fake`, default `real`) picks the client at startup; the smoke test and CI set `fake`. Code-level tests pass the fake directly, with no variable.
Rejected: building the app inside the smoke test with the fake injected (skips the real startup path the container uses); an `openai` backend name (reads as "uses OpenAI").
Source: issue #1, commit 598a918.
Refined 2026-10-17: the values are now `ollama` (default), `openai_compatible` and `fake`; `real` is gone ("Ollama gets its own client...").

## The app runs in Docker from the start; Ollama stays on the host
Date: 2026-10-05
Chose: the app always runs in a container (compose, SQLite in a Docker volume); Ollama runs on the host and is reached as `host.docker.internal`.
Rejected: running the app natively with `uv run` and Docker only for other PCs (the user wants to use it the deployed way from day one); Ollama as a second container (not needed yet).
Source: issue #1, commit 598a918.
Superseded 2026-10-21 in part: SQLite is no longer in a Docker volume (see "The database lives and dies with the container").

## Documents: free-text body plus a metadata header
Date: 2026-10-05
Chose: each document is plain informal text with a small header (id, type, date, participants); the loader only joins header and body, and the LLM extracts commitments only.
Rejected: raw text with the LLM also extracting date and participants (outside V0 scope, error-prone name matching); fully structured documents (unrealistic).
Source: initial approved plan; issue #3 covers sources without headers.
Refined 2026-10-09: the header syntax (a `---` block with `key: value` lines) is defined in `docs/DATASET.md`.

## CI from the first code
Date: 2026-10-05
Chose: GitHub Actions on push/PR to main (uv sync, smoke test, Docker build) with a fake LLM, from the first unit of code.
Rejected: adding CI later (the smoke test and the image would go unchecked for a while); mypy in CI (not needed for a light MVP).
Source: initial approved plan; issue #1.

## Prompts as separate files
Date: 2026-10-05
Chose: one file per prompt in `app/prompts/`.
Rejected: prompts inline in the code (harder to review and compare when they change).
Source: initial approved plan.

## LLM client: OpenAI-compatible endpoint
Date: 2026-10-05
Chose: one OpenAI-compatible client configured with `LLM_BASE_URL`, `LLM_MODEL`, `LLM_API_KEY`; Ollama local as the documented default.
Rejected: a native Anthropic adapter for now (deferred); one adapter per provider (more code for the same swap).
Source: initial approved plan.

## Web layer: FastAPI plus one minimal HTML page
Date: 2026-10-05
Chose: FastAPI serving one HTML page with no build step.
Rejected: CLI chat (less natural for the chat flow); Streamlit (extra dependency).
Source: initial approved plan.

## Storage: SQLite
Date: 2026-10-05
Chose: SQLite with `owner_id` on every table and storage behind an interface; the file lives in a Docker volume.
Rejected: Postgres (a second container and more setup for a single local user; revisit for multi-user or pgvector).
Source: initial approved plan.
Superseded 2026-10-21 in part: the file no longer lives in a Docker volume (see "The database lives and dies with the container").
