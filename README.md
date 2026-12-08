
## problem statement 1

### 1. api data retrieval and storage

the task is to pull a book list from a public rest api, write it into sqlite, and print it back.

i use the open library search api (`https://openlibrary.org/search.json?q=python&limit=10`). it returns json with `docs`, and each doc has a title, an author_name list, and a first_publish_year. the ugly part is that author_name is sometimes missing, so the script falls back to "unknown" instead of crashing on an index error.

the flow is three functions. fetch gets the json and maps each doc to a (title, author, year) tuple. store opens sqlite, creates the table if it is not there, and bulk inserts with executemany. show reads the table back and prints rows. sqlite is enough here because the dataset is small and there is no concurrent writer.

code: `code/books_api.py`

### 2. data processing and visualization

the task is to fetch test scores, compute the average, and draw a bar chart.

the shape i expect from the api is a list of records with a name and a score. `load_scores` hits the endpoint and returns the records. average is a plain `sum / len`. the bar chart is matplotlib, one bar per student, the average drawn as a horizontal reference line. i print the average to the terminal as well because a chart alone is hard to quote in a report.

code: `code/scores_chart.py`

### 3. csv import to a database

the task is to read a csv of users and insert into sqlite.

i use `csv.DictReader` so the columns are addressed by name, not position. that keeps the script from breaking if a column moves. the insert is `executemany` inside one transaction. on a larger file i would use `INSERT OR IGNORE` with a unique index on email to make reruns safe, but for this assignment a single clean import is enough.

code: `code/csv_import.py`, sample input in `code/users.csv`

### 4. link to most complex python code

https://github.com/make-moneyy/oc-rox

this is oc-rox, a package on pypi that lets me control an opencode agent session from a telegram bot. the file that hurt is `src/oc_rox/bridge.py`: it runs asyncio telegram handlers on top of a blocking tmux process, so every command is funnelled through a `threading.Lock` to keep the tmux pane sane, long output is chunked under telegram's 4096 char limit, and the whole thing has to survive restarts from systemd. it is not one hard function, it is state across async handlers and a child process that does not know it is being driven.

### 5. link to most complex database code

https://agentdoor.dev

agentdoor is a marketplace where ai agents find products through an mcp endpoint. the codebase is private, so the link is the product, not the schema. i can describe the model.

the schema is four tables. companies, products, users, waitlist. products hang off a company, one to many. a user maps to one company, so a company account is one row. waitlist is a single email with a unique constraint. that is the whole graph. no join table, no graph, no polymorphic anything. on paper it is one to many and a separate list.

the complexity is not the shape. it sits in four decisions bolted onto a plain model.

1. a full text search vector on products instead of a separate search service.
2. a verified flag on companies that every public query filters on, so unverified catalogues are invisible to agents by default.
3. a per company product cap enforced inside one window query, so one big catalogue cannot flood the browse page.
4. a session version counter on users that we bump to kill every token at once.

each one is a column or a clause. each one carries real behavior.

the access path is read heavy and public through the mcp server, so writes stay behind auth and reads widen only to verified rows. that split is the part i would call correctly designed. the tradeoff is that the search vector lives on the same table as products, so there is no versioned index and no cross field ranking without more work. simple now, more care later if search gets serious.

so the honest answer is that the schema is simple and the design is simple, and the small number of deliberate constraints is what makes it behave like a product instead of a demo. complexity would mean adding search infra, event tables, or a permission graph before there is traffic to justify them. right now this is the right size.

## assignment 2

### 1. self rating on llm, deep learning, ai, ml (a / b / c)

llm: a. i can build around an llm api independently, prompt engineering, retrieval, tool calling, cost and latency tradeoffs.

deep learning: b. i can train and fine tune models under supervision and read the architecture, but i would not claim to design a new training pipeline alone.

ai: a. the systems side, orchestration, evaluation, deployment, i can own.

ml: b. classical ml, feature work, model selection and evaluation, i can code independently.

### 2. key architectural components of an llm chatbot

a production chatbot is not one model call. it is a pipeline.

1. ingestion and data layer. documents, faqs, product data get cleaned, chunked, and embedded. chunking matters more than people think, 300 to 800 tokens with some overlap is a common start.
2. embedding model plus vector store. every chunk becomes a vector, stored so a query can pull the nearest chunks by cosine or dot product. this is the retrieval half of rag.
3. retrieval and ranking. user query is embedded, top k chunks come back, then a reranker trims to the few that actually answer.
4. prompt orchestration. system prompt, retrieved context, conversation history, and the user turn are assembled into one request. this layer also owns token budgeting and truncation.
5. llm inference. the model generates. streaming, temperature, max tokens, and a fallback model are set here.
6. tool and function calling. for actions like checking an order or booking a slot, the model emits a structured call, the app runs it, the result goes back into the loop. this is what turns a chatbot into an agent.
7. memory. short term is the rolling conversation window. long term is a profile or summary store keyed by user.
8. guardrails and moderation. input filtering, output checking, prompt injection defense, pii redaction, and a policy layer.
9. evaluation and observability. offline eval sets, online logging, cost and latency dashboards, and a way to replay bad conversations.
10. serving layer. api, auth, rate limits, caching of repeated queries, and a queue for long jobs.

the honest summary is that only one of those ten is the model. the rest is plumbing, and the plumbing is where most chatbots fail.

### 3. vector databases

a vector database stores high dimensional vectors and answers "which vectors are closest to this one" fast. a normal sql index cannot do approximate nearest neighbor at scale, so these databases build an index like hnsw or ivf on top of the vectors and return approximate top k. they also keep metadata next to each vector so you can filter, for example only chunks from the docs of one tenant or one language.

hypothetical problem: an internal documentation assistant for a company. roughly 500k chunks, multi tenant, needs metadata filters by team and document type, has to run on prem for data reasons, and the team is small.

i would pick qdrant. "vector database" is not one product category though, so the pick only means something next to the alternatives. here is the comparison that got me there.

| option | what it really is | why it loses here |
| --- | --- | --- |
| pinecone | managed only, serverless | no self host, so it cannot meet the on prem requirement at all, and every vector leaves the building. also per vector pricing and heavy lock in |
| mongodb atlas vector search | managed cloud feature | same story, correct pick when you are already on that cloud and on prem is not a constraint |
| pgvector, incl. supabase | postgres extension | genuinely fine at 500k. loses on filtered search at scale and on ops weight if self hosting the whole supabase stack just for a vector column |
| weaviate | go, open source, own schema | strong candidate, hybrid bm25 plus vectors is nice, but first class multitenancy means managing tenants as separate units and it is heavier to run than one binary |
| milvus | distributed c++ engine | built for billion scale. standalone still drags etcd plus object storage along, which is too much machinery for 500k chunks and a small team |
| chroma | python first, embedded | great for a prototype, but i would not want to operate it as shared multi tenant infrastructure |
| elasticsearch / opensearch | search engine with knn | wins only if the company already runs a cluster. jvm heap is expensive memory to spend on vectors, and that is a lot of ops for a doc assistant |
| redis | in memory store with vector search | fast, but memory cost per vector is brutal at scale and persistence is a second thing to get right |
| faiss | library, not a database | you would have to build persistence, metadata filtering, and a service around it. that is the work i am trying to avoid |
| lancedb | embedded columnar | nice for local and on device, not what i want for a shared internal service |

reasons for qdrant.

1. it meets the on prem requirement honestly. one binary or one container, no jvm, no etcd, no object store. a small team can actually operate it.
2. payload filtering is the strongest part. every query here is tenant scoped, so the filter has to run inside the hnsw traversal instead of filtering after the fact and losing recall. qdrant indexes payload fields and applies them during the graph walk, which is exactly the shape of this workload.
3. multitenancy maps cleanly. one collection with a tenant key in the payload, or a collection per team, and the choice is reversible. no cross tenant leak if the filter is always applied, and i can enforce that in one wrapper layer instead of every call site.
4. quantization keeps memory sane. scalar or binary quantization plus on disk vectors means 500k chunks fit on one modest instance with headroom.
5. the api is boring in a good way. clean rest and python client, snapshots for backup, and it is apache 2 licensed.

the tradeoffs i would name out loud. isolation is payload based, not row level security, so the guarantee lives in my retrieval wrapper and not in the database, and one missing filter is a cross tenant leak. hnsw parameters need tuning as the corpus grows. and the ecosystem is smaller than the managed players, which matters if the team wants a vendor to call.

the honest counterpoint: if the company already runs postgres and the corpus is 500k chunks, pgvector is the pragmatic answer and i would not argue hard against it. qdrant wins here because on prem, filtered multi tenant retrieval, and a small team are the three constraints the problem actually states, and a purpose built index with in traversal filtering fits all three better than a column in someone else's database.

## assignment 3

### 1. project link

https://github.com/make-moneyy/oc-rox

### 2. three lines on why it is hard

1. it drives a live agent inside a tmux pane and reads that pane's output, so there is no clean api to call and the real state lives in a terminal, not in my code.
2. the telegram side is async and the tmux side is blocking, so concurrency, locking, and chunking output under the 4096 char limit become the actual work.
3. shipping it meant writing systemd units and macos launchd plists, not just a script, because it has to keep running after i close the laptop.
