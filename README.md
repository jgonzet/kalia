# KALIA

KALIA is meant to be a copilot for your working day. It lives alongside you, understands the context you work in (who is who, what is going on, what matters now) and uses it to take work off your hands: it reminds you of what you promised, warns you when something deserves your attention, helps you take part in conversations and writes for you, always with your approval. It is a product in progress; this repository is its first slice.

## Status

V0 is the first slice, and it runs locally for a single user on a synthetic dataset. It reads unstructured documents (emails, meeting transcripts, chats), extracts the commitments people made (who promised what to whom, and by when), stores them and answers questions about them in a chat. It has no proactive behavior and does not listen to meetings: it is not yet the product described above. It is not a task manager or a generic chatbot.

## Example

The chat page with the sample company loaded: Globex Games, a fictional game studio. Frank Grimes is the user of the sample. The yellow note, behind the "!" button, says which model extracted the sample's commitments.

![The chat page with the sample company loaded](docs/demo/page.png)

A question and its answer, given by the default local model (`qwen2.5:14b` on Ollama):

![A question about Edna and the chat's answer](docs/demo/answer.png)

Claude Sonnet 5.5, given the same prompts, names the same three commitments. Its answers to the five example questions of the page are in [`docs/demo/answers.md`](docs/demo/answers.md); the local model gets the same commitments in the first four and misses most of the fifth (see "Known limitations").

The Company panel shows who is who, the projects and the documents the commitments come from:

![The Company panel: people](docs/demo/company-panel.png)

![The Company panel: projects and documents](docs/demo/company-documents.png)

## How it works

1. A catalog (people, projects) and documents are ingested one at a time.
2. An LLM extracts commitments from each document and links them to the catalog.
3. Commitments are stored in a SQLite file. Inside Docker the file is deleted with the container, so nothing is kept between runs.
4. A question in the chat retrieves the relevant commitments, and an LLM answers using only those.

The LLM is replaceable: Ollama through its native API (the default), the Claude API or any OpenAI-compatible endpoint, local or API-based (`LLM_BACKEND`). Each task that calls an LLM (extracting commitments, answering the chat) can use a different one.

```mermaid
flowchart LR
    D["Documents + catalog"] --> X["Extractor"]
    X -->|commitments| S[("SQLite")]
    Q["Question in the chat page"] --> R["Rule-based retrieval"]
    S --> R
    R -->|relevant commitments| A["Answerer"]
    A --> OUT["Answer + the commitments it used"]
    X -.-> L["LLM client"]
    A -.-> L
    L -.-> P["Ollama / Claude API / OpenAI-compatible"]
```

Each box is a package of `app/`: `ingestion/` (catalog and documents), `extraction/` (LLM extractor and its prompt), `storage/` (SQLite), `answering/` (retrieval rules, prompt and answerer), `llm/` (one client per backend) and `main.py` (the FastAPI app and the chat page in `static/`).

## Run

Requires Docker with Compose v2 (the `docker compose` command) and an LLM: either [Ollama](https://ollama.com) running on the host with the model pulled (default `qwen2.5:14b`, `ollama pull qwen2.5:14b`), or an API key (see "Use the Claude API instead of Ollama"). Ollama must listen on an address the container can reach, not only on `127.0.0.1` (for example, set `OLLAMA_HOST=0.0.0.0`). Loading the sample and opening the page need no LLM; only asking questions does.

```bash
git clone https://github.com/jgonzet/kalia.git
cd kalia
docker compose up --build
```

Defaults need no setup. To override any setting, copy `.env.example` to `.env` and uncomment the lines you want to change.

The app listens on <http://localhost:8000> (`/health` answers when it is up). The SQLite file lives inside the container: `docker compose down` deletes it.

The chat page is at <http://localhost:8000/>. It says who the user of the sample is, offers example questions and has a Company panel with the people, projects and documents of the loaded company. It talks to `POST /chat` (`{"question": "..."}`; 1 to 1000 characters). The answer has the text, the commitments it was built from (with names) and `degraded`: true when the LLM failed and only those commitments came back. "Today" for questions such as "this week" is `REFERENCE_DATE` if set, otherwise the sample company's date when a sample is loaded (see "The sample company"), otherwise the system date. Outside the sample, to ask as of the dataset's day, set it to the `reference_date` in `data/<company>/company.json`. Scripts run with `uv run` read `.env` and `.env.secrets` from the project root (variables already set in the shell win); Docker Compose reads `.env`.

### Use the Claude API instead of Ollama

No Ollama needed. Copy `.env.secrets.example` to `.env.secrets` and `.env.example` to `.env`, then:

1. In `.env.secrets`, set `LLM_API_KEY` to your key. It is the only file that holds secrets; it is git-ignored and Docker Compose passes it to the container as an environment variable, it is never copied into the image.
2. In `.env`, set `LLM_BACKEND=anthropic` and `LLM_MODEL` to the Claude model you want (the app refuses to start without a model for this backend).
3. `docker compose up --build`.

Any other OpenAI-compatible endpoint is the same with `LLM_BACKEND=openai_compatible`, plus `LLM_BASE_URL` and `LLM_MODEL`. To give one task a different LLM from the other (the extractor with Claude and the chat with Ollama, say), use the `EXTRACTOR_LLM_*` and `ANSWERER_LLM_*` variables described in `.env.example`: a task that sets any of them takes all its settings from them, including its own key.

### Clean up

Nothing stays on your machine except the image. `docker compose down` removes the container and its database; `docker compose down --rmi local` also removes the image.

## Using the app

### The sample company

When the database does not hold the sample yet, the app loads a sample company by itself: Globex Games, a fictional game studio, in English, with its people and projects and 24 of its 25 documents (the 25th is kept out on purpose, for tests). Its commitments come from an extraction that a real model made once and that is saved in the repo (`data/globex/extracted/`: Claude Sonnet 5.5, 2026-11-29), so nothing is extracted at startup and no LLM is needed to load it. It is a real extraction, so it has the errors of that model (see the reference numbers in "Evaluate the extraction"). The "!" button at the top of the chat page says which model made it. Asking questions does need Ollama or another LLM.

"Today" for the sample is `REFERENCE_DATE` if you set it, otherwise 2026-10-12 (the sample's own date), otherwise the system date. Documents you send are read against that same date.

To have your own LLM extract the sample's commitments instead, set `COMMITMENTS_SOURCE=extraction` in `.env` (see `.env.example`). The app then waits until the 24 documents are done before it answers (minutes with a local model), and it repeats this on every `docker compose up` because nothing is kept between runs; with a paid API that costs money each time. A document whose extraction fails is left without commitments and the rest goes on, unless three fail in a row: the LLM is then taken as unreachable and the others are not tried. The log says how many failed. Each attempt at a call to the LLM waits at most `LLM_TIMEOUT_SECONDS` (default 120); the clients of `openai_compatible` and `anthropic` retry a failed call twice more, so one call can take about three times that.

### What a paid API costs

The app only calls the LLM in two places: once per document it extracts and once per question in the chat. Nothing else is sent.

- **Extraction of the sample** (`COMMITMENTS_SOURCE=extraction`): 24 calls, one per document. The 24 documents have about 6,200 words in total, plus the instructions of the prompt in every call. By rough estimate (not measured) that is tens of thousands of tokens in all. With a paid backend the app writes a warning to the log at startup saying how many documents it is about to send.
- **Chat**: one call per question. The prompt carries the commitments the retrieval picked, so a broad question ("¿Qué prometí?", which brings every commitment) costs more than a specific one.
- **Repeats**: the database is destroyed with the container, so the extraction is paid again on every `docker compose up`.

The app does not count tokens or money yet; measuring it is issue #42.

### Send a document of your own

The page has no form for this yet. Send the document to `POST /documents`; it is stored and its commitments are extracted with the LLM you configured. The participants should be people of the sample catalog, written as in `data/globex/people.jsonl`: a commitment whose people the catalog does not know is discarded.

```bash
curl -X POST http://localhost:8000/documents \
  -H 'Content-Type: application/json' \
  -d '{
    "id": "my-document-1",
    "type": "email",
    "date": "2026-10-12",
    "participants": ["Lalo Landa", "Waylon Smithers"],
    "text": "Hola Lalo, te confirmo que el 16 de octubre te paso el presupuesto actualizado de Jimboland. Saludos, Waylon"
  }'
```

`type` is `email`, `meeting` or `chat`. The answer is `{"id": "my-document-1", "stored": true, "extracted": true}`; `extracted: false` means the document is stored but no commitments came out (the LLM failed, or the backend is the fake one). Sending the same `id` again replaces the document. Then ask the chat about it.

## Known limitations

- `POST /documents` extracts commitments only with a real LLM backend (not the fake one). With the fake one, or if the call fails, the document is stored and the response says `extracted: false`.
- The Docker image carries only the files needed to load the two sample companies (`data/globex/` and `data/lamanija/`: catalog, documents, demo questions and saved extraction), not the question banks or the scripts (except `scripts/operate/check_llm.py`). The evaluation and loading scripts run on the host.
- The database inside Docker is deleted with the container (`docker compose down`): nothing you send is kept between runs. Outside Docker, `DB_PATH` is a file that stays.
- The database holds one company. Changing `SAMPLE_COMPANY` on a database that already has another one mixes both; use a different `DB_PATH` per company, or delete the file first (#66).
- Only Ollama has been tried against a real model. The `anthropic` and `openai_compatible` backends have not been tried with a real API key.
- Single user, no authentication.
- Content is synthetic. The default sample is in English; a second one, La Manija Games, has the same commitments in Spanish, with its own names and tone. To try it set `SAMPLE_COMPANY=lamanija` and `APP_LANGUAGE=es` together: the app does not start if the two disagree. That check runs only when the app loads the sample itself; a company loaded by hand (`scripts/operate/load_dataset.py`) is not checked, so set `APP_LANGUAGE` to its language or the questions are read in the wrong one. The retrieval rules, the answering prompt and the chat page follow `APP_LANGUAGE`; the page cannot switch language by itself. The answer is in the language of the question, not of the company: a Spanish question to the English company gets a Spanish answer built from English lines.
- Commitments have no status: all extracted commitments are treated as open. The chat marks each one as `overdue` (its due date is before "today"), `pending` or with no date (`atrasado`, `pendiente`, `sin fecha` in Spanish), computed by the code; `overdue` only says the date passed, not that nothing was done.
- Extraction with a local model finds about half of the commitments (see "Evaluate the extraction"): it skips some documents altogether, writes a short name ("Burns") where the catalog has the full one, so that commitment is discarded, and gets the relative dates wrong more than half of the time. What the chat can answer starts from there (#26).
- The chat is only as good as its model. With `qwen2.5:14b` it says about two thirds of the commitments a question needs (365 to 384 of 564 in four runs of the chat bank, 2026-10-19), adds some that were noise, and sometimes inverts the direction of a line or changes a person. It does worst on the whole list ("¿Cómo viene todo?") and on "mi jefe". On the English company it keeps mostly the commitments that involve the user: "What commitments are due this week?" gets 3 or 4 of 15, and questions about another person between half and three quarters of what they need (2026-12-02). Given the same prompts, Claude Sonnet 5.5 named all of them, so the gap is the local model's, not the retrieval's or the prompt's (#72). It cannot answer questions about the hierarchy ("¿quién es el jefe de mi jefe?"): the prompt carries the commitments, not the org chart. The page shows the `##` headings of an answer as titles but any other Markdown (`**`) appears raw. The answering prompt has one version per language, chosen with `APP_LANGUAGE` (`app/prompts/answer_question.md` in Spanish, `answer_question.en.md` in English); only the Spanish one has numbers from the chat bank, the English one was read by hand (#68). The extraction prompt is in English. Numbers per category: "Evaluate the chat".
- With a local model, the time to answer depends on how much the model writes. Measured on 2026-10-21 (RTX 4080 Laptop 12 GB, `qwen2.5:14b`): the median answer took 4 seconds and 9 of 10 took under 13, but a question that brings every commitment ("¿Cómo viene todo?") took from 13 to 72 seconds. Each attempt waits at most 120 seconds by default (`LLM_TIMEOUT_SECONDS`); on a slower machine, or without a GPU, long questions can reach it and come back `degraded`, so raise it there. How it was measured: `docs/MEASUREMENTS.md`; to measure your own machine: `uv run scripts/quality/evals/measure_latency.py`.
- The chat bank (`docs/QUESTION_BANKS.md`) measures how the LLM filters and words a list of at most a few dozen commitments on one synthetic dataset, judging the answers with rules. It does not measure questions that need the org chart, the size of a real list, instructions hidden in a document or what the extraction misses, so a good result there does not mean the chat is tested.
- With Ollama the app asks for a context window of `LLM_CONTEXT_TOKENS` (default 10240, what `qwen2.5:14b` needs to run entirely on a 12 GB GPU) and does not send the LLM a prompt that is estimated not to fit: it answers like when the LLM fails (`degraded`) with a text that says the question brings too many commitments, and the list. The estimate is the length in characters divided by 3 with a 5% margin, not a count with the model's tokenizer, and the room the answer itself needs is not reserved. With `openai_compatible` and `anthropic` there is no check unless `LLM_CONTEXT_TOKENS` is set, as the app cannot make that server use a window (a prompt the API rejects comes back as a failed LLM call, `degraded`). A question that brings every commitment ("¿Qué prometí?" with 72) is about 3900 tokens today (#27).
- The text of every commitment, which comes from the documents, is put in the prompt as it is. With sources that are not your own, a document could carry instructions for the model (#28).
- Each commitment points to a single source document. The same commitment mentioned in later documents is stored again as a new one, so near-duplicates can appear.
- Retrieval works with rules over the question text, not with a model. The rules read the language of `APP_LANGUAGE` only (`es` or `en`; the same phrases in each, e.g. "esta semana" and "this week"), so the sample company and the setting must agree. It understands a person (full name, first name, or a surname no one else shares), "jefe"/"jefa" (the user's boss, or someone's boss: "el jefe de Edna") and the phrases "esta semana", "en la semana" and "la semana que viene". Anything else leaves the result wider: a question with none of the rules gets every commitment, and the LLM has to discard what is not needed. It does not understand days ("hoy", "el viernes", exact dates), months, overdue or undated commitments, projects, areas, roles, topics or typos. A surname shared by two people ("Bouvier") picks no one, silently; a name that is also an ordinary word ("Rosa") would be read as that person. A person named with a word that speaks of the user ("prometí", "me prometió", "con Frink") brings all of their commitments, not only those shared with the user. What each kind of question measures: `docs/QUESTION_BANKS.md` ("Retrieval bank").
- The chat has no memory between questions: each question is answered on its own, so a follow-up such as "and Milhouse's?" does not work. Name the person again.
- Every document must come with its type, date and participants as metadata. Sources that do not carry them (meetings, group chats) are not supported yet.

## Development

Tools for checking and measuring the project. None of them is part of the app.

### Checks

`scripts/` is grouped by role: `operate/` loads the data, extracts the commitments and checks the LLM; `dataset/` checks the synthetic dataset and builds its question banks; `quality/` holds the checks that need no LLM (`checks/`), the measurements that use a real one (`evals/`), the judge of the chat and the run log.

- Smoke test (fake LLM, needs no Ollama, also what CI runs): `uv run scripts/quality/checks/smoke_test.py`
- Docker smoke test (starts the container with the fake LLM, checks the sample is loaded and removes everything; needs Docker, also what CI runs): `uv run scripts/quality/checks/smoke_test_docker.py`
- Unit tests: `uv run pytest`
- Dataset and retrieval checks (the CI runs both): `uv run scripts/dataset/check_dataset.py` and `uv run scripts/quality/evals/evaluate_retrieval.py --strict --no-log`

Without a company on the command line, the scripts act on the active companies of `data/companies.jsonl` (`docs/DATASET.md`); today both are active, so a script that works on one company asks you to name it.
- Manual check against the real LLM: `docker compose run --rm app python scripts/operate/check_llm.py`
- Read the chat's answers to the questions of a company, to try a prompt or pick demo questions (not a measurement; needs the LLM of `.env`): `uv run scripts/quality/checks/try_questions.py globex --repeat 2`
- How long the chat takes with your LLM and your machine: `uv run scripts/quality/evals/measure_latency.py lamanija` (prints a report in the format of `docs/MEASUREMENTS.md`)

### Configuration

Environment variables are listed in `.env.example` (settings) and `.env.secrets.example` (API keys), which are the only source.

### Load the synthetic dataset

Inside Docker the app does this by itself (see "The sample company"). Outside Docker, `uv run scripts/operate/load_dataset.py globex` stores the catalog and every document except the held-out one in the SQLite file (`DB_PATH`), without commitments. A further document is added with `POST /documents`.

### Extract commitments with an external Claude session

Besides the LLM the app is configured with, the commitments of the stored documents can be extracted by a Claude session opened outside the repo (the flow that made the saved extraction of the sample):

1. Load the dataset (see above).
2. `uv run scripts/operate/manual_extraction.py export` writes `requests/batch-NN.md` (git-ignored).
3. Copy a batch to an empty folder outside the repo, open Claude there and ask it to read the file and save its JSON answer.
4. Save the answer as `responses/batch-NN.json` and run `uv run scripts/operate/manual_extraction.py import responses/batch-*.json`.

`import` validates the answers, reports problems and stores the valid commitments (importing again replaces them). `uv run scripts/operate/manual_extraction.py status` says where the process stands and which command comes next.

To keep an extraction with the repo so the sample loads it, `uv run scripts/operate/save_extraction.py globex responses/batch-*.json --model "Claude" --slug claudemanual --date 2026-10-09` writes `data/globex/extracted/20261009-claudemanual.json` (naming and format in `docs/DATASET.md`). It checks the answers first and writes nothing if one fails.

### Evaluate the extraction

`scripts/quality/evals/evaluate_extraction.py` compares the commitments stored in a database with the answer key of a synthetic dataset (`data/<company>/expected/`). It is a development tool, not part of the app: documents of real users have no answer key. To measure a model or a prompt:

1. Use a database of its own, so runs do not overwrite each other: `mkdir -p runs` and `export DB_PATH=runs/<name>.db` (`runs/` is git-ignored).
2. Load the dataset: `uv run scripts/operate/load_dataset.py lamanija`.
3. Fill in the commitments, either with the manual steps above or with a local model: `uv run scripts/operate/extract_dataset.py lamanija --db runs/<name>.db --model <model>` creates the database (steps 1 and 2 are included, it refuses to write into one that exists) and extracts the 24 documents one by one through the same code as `POST /documents` (the app's prompt, `LLMExtractor`, `extract_and_store`), so it measures what the app would do. For a database that already has its documents (for example one filled with `scripts/operate/load_dataset.py`), use `uv run scripts/operate/extract_dataset.py --db <file> --existing`: it extracts every stored document and replaces its commitments, so work on a copy to keep the old ones. The backend, the endpoint and the key are those of the extractor (`EXTRACTOR_LLM_*` if set, else `LLM_*`); `--model` picks the model. It prints one line per document (commitments found, seconds) and lists the ones whose LLM call failed (exit code 1; their stored commitments stay as they were).
4. Evaluate: `DB_PATH=runs/<name>.db uv run scripts/quality/evals/evaluate_extraction.py lamanija --model <model> --out runs/<name>.json`.

The output has a table per document (worst first), the detail of each document with errors (missing, extra, wrong due date or project) and totals. The totals add up the counts of all the documents. `--doc <id>` shows one document in full. Each full evaluation is also appended to `runs/metrics.jsonl` (git-ignored) with the commit, the database file, the model you name with `--model` (the stored commitments do not say which model made them) and a hash of the prompt file as it is now, which is not the prompt that made them if the file changed since. `uv run scripts/quality/run_log.py --stage extraction` lists the runs, so models and prompts can be compared over time; `--no-log` skips it. The JSON of `--out` is still available for a per-document comparison.

Within a document, an extracted commitment is paired with an expected one when they have the same people and due date, or the same people and another due date (counted as a wrong due date). Extracted commitments that are left over are "extra", expected ones that are left over are "missing". A "valid" extraction is not a "correct" one: validation (`import`) only checks the format. The evaluation does not detect `not_commitments` by itself: it counts the extra commitments of documents that have them and prints the phrases next to them to be read.

Reference numbers on `lamanija` (73 expected commitments, English prompt), to compare any new model or prompt against. The local models run at the server's default temperature, so repeat a run before drawing conclusions: two runs of `qwen2.5:14b` gave 37 and 39 matched, but precision 92% and 80%.

| Extraction | Matched | Recall | Precision | Due correct |
|---|---|---|---|---|
| Claude, manual flow | 70 | 96% | 97% | 68/70 |
| `qwen2.5:14b` (2 runs) | 37 / 39 | 51% / 53% | 92% / 80% | 21/37, 22/39 |
| `llama3.1` (8B) | 37 | 51% | 59% | 18/37 |
| `llama3.2` (3B) | 17 | 23% | 52% | 3/17 |

With the local models the chat starts from about half of the commitments (see "Known limitations").

### Evaluate the retrieval

`scripts/quality/evals/evaluate_retrieval.py` measures how well the retrieval picks the commitments a question needs. Like the extraction evaluation, it is a development tool, not part of the app. Run it with `uv run scripts/quality/evals/evaluate_retrieval.py globex`; `--suite bank` or `--suite acceptance` measures only one of the two sets of questions:
- the **retrieval bank** (`data/<company>/retrieval_bank.jsonl`): many questions grouped by the angle they probe (`docs/QUESTION_BANKS.md`, with how to add questions).
- the **acceptance questions** (`questions.jsonl`): the five questions of the V0 definition of done.

It works on a temporary database built from the `expected` files, so an extraction error cannot count against the retrieval. It prints counts only, per category and in total: expected, retrieved, missing and extra (recall and precision over summed counts), and then the questions that differ. A question that changes once the held-out document is ingested is measured before and after. "Missing" is what the LLM can no longer recover; "extra" is what it has to discard. The unit tests in `tests/test_retrieval.py` cover the rules themselves, with small made-up data. `uv run scripts/dataset/retrieval_bank.py globex --check` verifies that the bank still agrees with the `expected` files (`scripts/dataset/check_dataset.py` does it too).

#### Check that the bank notices a broken rule

A bank is only useful if it fails when the retriever breaks. `uv run scripts/quality/checks/check_bank_sensitivity.py lamanija` breaks one behaviour of `RuleRetriever` at a time, in memory and never on disk (ignoring names, "jefe", "jefe de X", "esta semana", "la semana que viene", the dates, "involucr" or more than one person; reading any "semana" as this week; counting "van" in "Van Houten" as a name; a week one day longer or shorter; no accent folding; the words that tell the question is about the user, "me prometió" and similar, or any "me" at all; "con" before a person, or any "con" at all; a retriever that returns everything or nothing), measures both sets of questions again and counts how many results changed. A mutation that changes none is `NOT DETECTED`: nothing in the bank would notice if that behaviour broke by accident.

- Run it after adding questions to the bank and after adding or changing a rule of the retriever.
- Exit code 1 means a behaviour is not covered and is not listed as a known blind spot. The fix is a new bank question for it (`docs/QUESTION_BANKS.md`, "Adding questions"), not an edit of the script.
- One blind spot is known and listed in the script with its reason: the dataset has no weekend deadlines, so a week one day shorter changes no answer. The script reports it if it starts being detected, so its note can be removed.
- When a rule is added to `app/answering/retrieval.py`, add to `MUTATIONS` the mutation that breaks it. The script patches names of that module, so a refactor that renames them makes it fail with an `AttributeError` until it is updated. It only applies to `RuleRetriever`; a retriever that works differently needs mutations of its own.

Each run is appended to `runs/metrics.jsonl` (git-ignored) with the commit (`*` if the tree had uncommitted changes), the retriever, the dataset, the suite and the questions version. `uv run scripts/quality/run_log.py` lists the runs, so a change can be compared with the ones before it. Use `--no-log` to measure without logging. `--strict` makes the exit code 1 if a question loses commitments without declaring a `known_gap`; it is the line that must hold on every change, and `docs/QUESTION_BANKS.md` ("When a question fails") says what to do with a question that does not pass.

### Evaluate the chat

`scripts/quality/evals/evaluate_chat.py` measures what the LLM of the chat does with a list of commitments that is already chosen, with a real LLM. It is a development tool, not part of the app, and it is how a model or a prompt of the chat is compared: the answering prompt is the one of the company's language (`app/prompts/answer_question.md` in Spanish, `answer_question.en.md` in English), the model is the answerer's (`ANSWERER_LLM_MODEL` if set, else `LLM_MODEL`). The retrieval has its own measurement ("Evaluate the retrieval") and the two together are issue #21.

1. Have the LLM of the answerer reachable (Ollama running with the model, or the key of an API set in `.env.secrets`). No database is needed: the commitments come from the `expected` files of the dataset.
2. `uv run scripts/quality/evals/evaluate_chat.py lamanija` (only `lamanija` has a chat bank; the English one is #68). Useful options: `--model`, `--prompt <file>` to try instructions that are not the app's, `--category` and `--question <text>` to run part of the bank, `--show` to read each answer with what was wrong in it, `--out <file>` for the full results in JSON, `--no-log`.

The questions are those of `data/<company>/chat_bank.jsonl` (`docs/QUESTION_BANKS.md`): each hands the LLM the commitments it needs plus some noise, through the same code the chat runs after it retrieves. Per category and in total it prints counts only: how many commitments were needed, how many the answer says, how many it leaves out (`missing`), how many of the noise it says anyway (`extra`), how many it says with the wrong person or direction (`people`) or the wrong due date (`due`) or with no date, and how many lines look like a commitment nobody gave (`invented`, an upper bound: read them with `--show`). It then lists the questions with something wrong. Three more checks run apart from the bank: the answer when the LLM fails, comes back empty, or the prompt does not fit the context window; the script exits 1 if one fails.

Read the numbers with these limits in mind:
- The answers are judged with rules (`scripts/quality/chat_judge.py`), not by a second LLM: a paraphrase that shares few words with a commitment is not found, and the direction is judged only on lines with an arrow. `uv run scripts/quality/checks/check_chat_judge.py` (no dataset needed; the CI runs it) shows what it tells apart; run it after changing the judge, and read some answers with `--show` before trusting a small difference.
- The LLM runs with the server's default temperature, so the same prompt gives different numbers each time. With `qwen2.5:14b` and the prompt of 2026-10-19, four runs said 365, 370, 383 and 384 of 564 needed commitments (a spread of about 3%); most of it comes from a few long lists ("¿Cómo viene todo?" gave 60, 60 and 28 of 75), and 29 of the 64 questions gave the same count in three runs. Compare prompts with repeated runs, and do not read a smaller difference as a finding.
- The bank is not an exam of the whole chat: what it leaves out is in `docs/QUESTION_BANKS.md` ("Chat bank", "What it does not cover").
- Each run is appended to `runs/metrics.jsonl` (stage `chat_bank`) with the commit, the model, a hash of the prompt file and the bank version; `uv run scripts/quality/run_log.py --stage chat_bank` lists them. Runs of the stage `chat` are from the previous evaluation and are not comparable.
- After measuring a change of the prompt, add a row to `app/prompts/answer_question.history.md`: what changed, why, and what it did to the numbers.

### Evaluate the ingestion

`scripts/quality/evals/evaluate_ingestion.py` checks acceptance question 5 (`docs/SPEC.md`): after a new document is ingested, does a related question return an answer that reflects it? It is a development tool, not part of the app, and it needs a real LLM for the extractor and for the answerer. It uses the `Q5` questions of `data/<company>/questions.jsonl` and the document they declare in `after_held_out`.

1. Have both LLMs reachable (the extractor's, `EXTRACTOR_LLM_*` if set, else `LLM_*`; the answerer's, `ANSWERER_LLM_*` if set, else `LLM_*`).
2. `uv run scripts/quality/evals/evaluate_ingestion.py globex`. Useful options: `--extractor-model`, `--answerer-model`, `--show` to read each answer before and after, `--no-log`. It takes a few minutes with a local model: it extracts only the documents those questions need (14 of 24) plus the new one.

It runs through the code of the app (`POST /documents`, `POST /chat`) on a temporary database: it loads the base documents, asks each question, ingests the new document and asks again. It measures four stages apart, so a loss or an addition can be placed: the extraction of the new document against its `expected` file, the storage (the commitments of the other documents must not change), the retrieval (how many commitments of the new document the chat retrieves, and that it retrieves none before the ingestion) and the answer (how many of the retrieved ones the answer says, with the wrong people or due date, and how many commitments of other documents it leaves out before and after). A commitment is blamed on the first stage that lost it: one the extractor missed is not counted again as lost in retrieval. The script exits 1 if the ingestion changed the commitments of other documents or the chat retrieved the new document before it was ingested, which are pipeline faults and not model quality.

Read the numbers with these limits in mind:
- The answers are judged with the rules of `scripts/quality/chat_judge.py` (see "Evaluate the chat" for what they can and cannot notice). The LLMs run at the server's default temperature, so the numbers move between runs.
- With only the documents the questions need, the retriever has less to choose from than in the full load, so a pass here is a weaker proof of the retrieval than the retrieval bank. The whole load is issue #21.
- Each run is appended to `runs/metrics.jsonl` (stage `ingestion`) with the commit, both models, a hash of both prompts and the questions version; `uv run scripts/quality/run_log.py --stage ingestion` lists them.
- `tests/test_evaluate_ingestion.py` (the CI runs it) checks the accounting of the stages with a scripted extractor that makes the errors on purpose; it says nothing about any model.

## Documentation

`docs/SPEC.md` defines the V0 scope, `docs/VISION.md` the product direction, `docs/DATASET.md` the format of the synthetic dataset, `docs/QUESTION_BANKS.md` the question banks that measure retrieval and chat, `docs/PROGRESS.md` logs closed work, `docs/DECISIONS.md` logs technical decisions and `docs/MEASUREMENTS.md` logs how long the app takes with a real LLM, on which machine. Older entries of both logs are in `docs/PROGRESS_ARCHIVE.md` and `docs/DECISIONS_ARCHIVE.md`, kept apart to save tokens during development: the files read in each session stay short. Pending work is tracked as GitHub Issues.

## License

Shown as a portfolio piece. All rights reserved: no license is granted to use, copy or modify the code.
