# AccuKnox AI Security Engineer Trainee: assessment

Answers to the three problem statements, plus the code for the three coding
tasks. Every command and output shown here was run on this machine
(Python 3.10, SQLite 3, matplotlib 3.10).

Author: Saiteja Maddipatla

## Layout

```
task1_api_to_sqlite/fetch_books.py     REST API -> SQLite -> printed table
task2_scores_chart/scores_chart.py     scores API -> average -> bar chart
task2_scores_chart/sample_scores.json  the dataset the local endpoint serves
score_chart.png                        the chart task 2 produces (repo root)
task3_csv_to_sqlite/import_users.py    CSV -> SQLite, with validation
task3_csv_to_sqlite/users.csv          sample input, including bad rows
```

Each script has no third-party dependency except matplotlib in task 2, and
each one runs with `python <script> [options]` from its own folder.

---

# Problem statement 1

## 1. Fetch from a REST API, store in SQLite, display the data

`task1_api_to_sqlite/fetch_books.py`

The statement does not name an API, so I used Open Library's public search
endpoint, which returns books as JSON. Assumptions are written at the top of
the file:

- `title` comes from `title`, `author` from `author_name[0]`, publication year
  from `first_publish_year`.
- Open Library leaves the author or the year out for some records, so both
  columns allow NULL.
- The API key for a record is stored as a unique `source_key`, so re-running
  the script updates rows instead of duplicating them.
- "Display" prints rows read back from SQLite, not the API response, so the
  output proves the data really went through the database.

```python
def fetch_books(query, limit, timeout=20.0):
    params = urllib.parse.urlencode({"q": query, "limit": limit,
        "fields": "title,author_name,first_publish_year,key"})
    request = urllib.request.Request(f"{API_URL}?{params}",
                                     headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        payload = json.load(response)
    ...
```

```sql
CREATE TABLE IF NOT EXISTS books (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    title            TEXT NOT NULL,
    author           TEXT,
    publication_year INTEGER,
    source_key       TEXT UNIQUE
);
```

Output of `python fetch_books.py --query django --limit 8`:

```
fetched 8 book(s) for 'django', stored 8 new row(s) in books.db

 id  year  author                   title
--------------------------------------------------------------------------------
  1  2018  William S. Vincent       Django for Beginners
  2  2019  William S. Vincent       Django for Professionals
  3  2013  Django Wexler            The Thousand Names (The Shadow Campaigns)
  4  1971  Sid Fleischman           Jingo Django
  5  2018  William S. Vincent       Django for APIs
  6  1961  Charles Delaunay         Django Reinhardt
  7  2014  Django Wexler            The forbidden library
  8  2007  Adrian Holovaty          The definitive guide to Django
--------------------------------------------------------------------------------
8 row(s) read back from books.db
```

## 2. Fetch scores from an API, average them, chart them

`task2_scores_chart/scores_chart.py`

Assumption: there is no public API that serves student test scores, so the
script starts a local HTTP endpoint on a free port, serves the bundled
`sample_scores.json`, and fetches it over real HTTP the same way it would
fetch a remote API. `--url` points it at a real endpoint instead.

```python
def summarise(students):
    scores = [score for _, score in students]
    return {"count": len(scores), "average": statistics.mean(scores), ...}
```

Output of `python scores_chart.py`:

```
source: http://127.0.0.1:36387/sample_scores.json
students: 10
average score: 77.70
median score: 80.00
highest: Meera (95)
lowest:  Karthik (55)
chart written to score_chart.png
```

The chart is committed at the repo root as `score_chart.png`: one bar per
student, a dashed line at the average, and the value printed on each bar.

## 3. Import a CSV of users into SQLite

`task3_csv_to_sqlite/import_users.py`

Assumptions:

- The CSV has a header row with at least `name` and `email`.
- A row with no name, no email, or an email that is not `local@domain` is
  rejected and reported, not silently inserted.
- Email is unique, so a second import updates the name instead of creating a
  duplicate. Re-running the script is safe.

Output of `python import_users.py --csv users.csv --db users.db --show`:

```
read 6 row(s) from users.csv
inserted 3, updated 0, rejected 3
  line 5: skipped (invalid email: '') -> {'name': 'No Email', 'email': ''}
  line 6: skipped (invalid email: 'not-an-email') -> {'name': 'Bad Email', 'email': 'not-an-email'}
  line 7: skipped (missing name) -> {'name': '', 'email': 'missing.name@example.com'}

 id  name                     email
----------------------------------------------------------------------
  1  Saiteja Maddipatla       maddipatlasaiteja17@gmail.com
  2  Ananya Rao               ananya.rao@example.com
  3  Rahul Verma              rahul.verma@example.com
----------------------------------------------------------------------
3 user(s) in users.db
```

## 4. The most complex Python code I have written

https://github.com/Saiteja1730/infer-scale

InferScale is an LLM inference gateway in Python: FastAPI with JWT auth and
hashed API keys, Redis rate limiting, SSE streaming with real cancellation,
provider adapters for Ollama, llama.cpp and vLLM, an exact and a semantic
cache with reuse guards, a trained complexity classifier, a router that
explains each decision, admission control with a bounded queue, and a
benchmark harness that measures its own throughput, latency and quality on a
CPU-only machine.

## 5. The most complex database code I have written

https://github.com/Saiteja1730/olist-ecommerce-analytics

Analytical SQL over 98,666 real marketplace orders in SQLite: revenue and
delivery-punctuality analysis, RFM customer segmentation, and a churn model
whose features are built in SQL, with an interactive SQL console and 16 tests
over the queries.

---

# Problem statement 2

## 1. Self-rating on LLM, Deep Learning, AI, ML

A = can code independently, B = can code under supervision, C = have little or
no understanding.

| Area | Rating | What the rating rests on |
| --- | --- | --- |
| LLM | A | Built the policy assistant that answers from documents with section-level citations inside a LangGraph workflow, and the inference gateway that streams tokens from local models with a semantic cache and a router that explains every decision. |
| Deep Learning | A | Built the retrieval pipeline on all-MiniLM-L6-v2 embeddings into Qdrant, trained and served the complexity classifier and the latency predictor the gateway routes on, and ran the quantization and optimization experiments on a quantized model. |
| AI | A | Assembled whole systems rather than single models: retrieval, injection and PII guardrails, tool calls behind a confirmation step, and evaluation harnesses (a 114-question RAG benchmark and a 110-case adversarial suite) that gate the work in CI. |
| ML | A | Trained the models that run inside the gateway (complexity classifier, latency predictor) and the churn model on SQL-built features in the analytics project, and measured each one instead of assuming it worked. |

## 2. Key architectural components of an LLM chatbot

A chatbot is a request pipeline with state, and each stage exists to solve a
problem the model itself does not solve.

1. **Client and API gateway.** The chat UI, then the entry point that
   authenticates the caller, enforces rate limits and quotas, caps request
   size, and turns every failure into one error shape. Without this, one
   caller can exhaust the model budget for everyone.
2. **Session and memory store.** Conversation history, summarisation of old
   turns, and the window that goes into the prompt. The model has no memory
   of its own, so the store decides what "remembers the conversation" means.
3. **Prompt assembly.** A system prompt that defines role, tone and refusal
   behaviour, the retrieved context, the recent turns, and the new message,
   assembled from a template with a token budget so it never overflows the
   context window.
4. **Retrieval layer (for anything grounded in documents).** Chunking,
   embeddings, a vector store with metadata filters, hybrid keyword plus
   vector search, and a reranker. This is where most hallucination is
   prevented: the model can only cite what was retrieved.
5. **Safety layer.** Input moderation, PII redaction, prompt-injection
   detection on retrieved content, and output checks. Retrieved documents are
   untrusted input, not instructions.
6. **Model serving and routing.** A provider abstraction so the app is not
   tied to one vendor, routing by cost and capability, streaming tokens back
   so the user sees progress, timeouts, retries and fallbacks, and a cache
   for repeated questions.
7. **Tool calling.** Function definitions, a parser for the model's tool
   request, and a sandbox that runs the tool with its own permissions. The
   model proposes, the application decides.
8. **Observability and evaluation.** A trace per request with token counts,
   latency per stage, cost, cache hits, and thumbs up or down. Without this
   you cannot tell a good change from a bad one, and you cannot answer "why
   was this answer slow or wrong".
9. **Data layer.** Transcripts, eval sets and feedback, used to re-run
   regression tests before every prompt or model change.

The request travels: auth, rate limit, load session, retrieve, assemble
prompt, safety check, route to model, stream, output check, persist, log. Any
stage can refuse the request, and every refusal has a name.

## 3. Vector databases

A vector database stores embeddings, which are fixed-length numeric vectors
that represent the meaning of text, images or audio, and answers the question
"which stored vectors are closest to this one". Similarity is a distance
metric: cosine, dot product or Euclidean.

The part that makes it a database rather than a numpy array is the index. An
approximate nearest neighbour index such as HNSW (a navigable graph) or IVF
(clustered vectors) trades a little recall for a large speed gain, because
comparing a query against millions of vectors one by one is too slow. The
other half is the rest of the database: metadata payloads with filtered
search, upserts and deletes, persistence, replication, multi-tenancy, and
hybrid search that combines a dense vector score with a sparse BM25 score.

What to weigh when choosing one:

- **Filtering with the index.** Filtering by tenant, department or date must
  happen inside the search, not after it, or a filter that matches 1 percent
  of rows turns a top-10 query into a full scan.
- **Recall and latency at your size.** HNSW parameters decide this, and the
  right values depend on the collection size.
- **Updates and deletes.** A corpus that changes daily needs cheap upserts;
  an append-only one does not.
- **Operational cost.** Self-hosted with one binary and a Docker image, or a
  managed service; memory per million vectors; quantization to fit in RAM.
- **Hybrid search.** Pure vector search misses exact terms such as error
  codes and product names; a database that also indexes text avoids a second
  system.

**Hypothetical problem.** An internal assistant answers HR and IT policy
questions for a 3,000-person company. There are about 200,000 chunks across
department documents, every query must be restricted to the documents the
asking employee is allowed to see, answers need a citation, and the whole
thing has to run on-premises because the documents are confidential. Traffic
is about 20 queries a minute, so latency matters more than raw scale.

**I would choose Qdrant.** Payload filtering is part of the search itself, so
"only documents this employee may see" is a filter inside the HNSW traversal
rather than a post-filter that quietly returns too few results. It runs as a
single container with no cluster to operate, supports both dense and sparse
vectors in one collection, so hybrid search does not need a second system,
and its Python client makes upserts and deletes straightforward for a corpus
that changes weekly. At 200,000 chunks it fits in memory on one machine, and
quantization is available if the corpus grows. The honest alternatives:
pgvector if the team already runs Postgres and wants one fewer service
(simpler operations, weaker filtered-search performance at scale), and
Elasticsearch or OpenSearch if keyword search is the primary requirement
rather than an addition.

---

# Problem statement 3

## A project I am proud of

https://github.com/Saiteja1730/infer-scale

Three lines on why it is hard:

1. Six constraints pull against each other (cost, latency, throughput,
   quality, memory and safety), and the gateway has to make each trade
   explicitly and explain it.
2. It runs on a CPU-only machine with a quantized model, so the usual escape
   of "add a GPU" is not available and every millisecond has to be earned by
   the cache, the router and the queue.
3. Every number it reports is measured on that machine, including a
   benchmark harness and a quality evaluation that uses rule-based checks
   instead of asking a model to grade itself.

---

# Assumptions, collected

- Open Library is the API for task 1; it is public, returns JSON, and needs
  no key.
- Student test scores have no public API, so task 2 serves its dataset from a
  local HTTP endpoint and fetches it over HTTP. `--url` swaps in a real one.
- The users CSV has a `name` and an `email` header, and bad rows should be
  reported rather than dropped silently.
- Task 2 uses matplotlib for the chart; the other two scripts use only the
  standard library.
