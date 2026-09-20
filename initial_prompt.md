# Engineering Continuity Graph — POC

You are helping me build a local-first Python POC called **Engineering Continuity Graph (ECG)**.

## 1. Problem

I am a software engineer who uses AI coding agents extensively.

I have three major problems:

1. Long AI conversations become increasingly expensive and inefficient because too much historical context is repeatedly carried forward.
2. AI agents can sometimes enter repetitive loops, wasting AI credits.
3. When I start a new AI conversation, I lose the useful engineering context accumulated in previous conversations and have to explain decisions, constraints, architecture, failed attempts, etc. again.

The goal of this project is to solve the third problem first and eventually use the same architecture to solve the first two.

### Core thesis

A conversation should NOT be treated as the fundamental unit of memory.

A conversation is an **execution trace**.

The durable memory should be an **Engineering Continuity Graph** containing the important knowledge and relationships extracted from conversations.

When a new AI conversation starts, the system should retrieve the smallest amount of historical context necessary to make the new agent behave as if it remembers the relevant previous engineering work.

The goal is:

> **Maximum engineering continuity with minimum context.**

---

# 2. Critical architectural constraint

This system must be **IDE-independent**.

Do NOT build it specifically for Kiro.

Do NOT depend on Kiro internals.

Do NOT depend on OpenAI, Anthropic, Gemini, Ollama, or any other LLM provider.

The existing IDE's AI agent remains responsible for reasoning and code generation.

Our system is a **context/memory layer around the existing AI agent**.

Future integrations may include MCP, IDE hooks, CLI integrations, etc., but the core system must remain independent.

---

# 3. Core architecture

The initial system should conceptually look like:

Developer
↓
Existing IDE AI Agent
↓
Engineering Continuity Graph
↓
Relevant historical context
↓
Existing IDE AI Agent

The ECG system itself should contain:

* Session Manager
* Conversation Ingestion
* Engineering Knowledge Graph
* Embedding / semantic retrieval layer
* Graph retrieval engine
* Context compiler
* Persistent storage
* Retrieval telemetry

Do not build loop detection, dashboards, or automatic IDE integrations yet.

Focus on proving the graph-memory thesis first.

---

# 4. Core idea: conversations become graph-connected memory

A conversation should NOT simply become one vector/document.

Instead, represent conversations and extracted engineering concepts as nodes in a graph.

Possible node types:

* Conversation
* Message
* Task
* Problem
* Decision
* Constraint
* Solution
* Error
* Experiment
* File
* Function
* Technology
* Architecture
* Project

Example:

Conversation #42
|
├── discusses → Payment Retry
|
├── modifies → payment_service.py
|
├── encounters → RedisTimeoutError
|
├── produces → Decision #17
|
└── belongs_to → Payment Service

Decision #17
|
└── supersedes → Decision #11

Decision #17
|
└── applies_to → Payment Retry

The graph must support relationships between nodes.

---

# 5. Embeddings

Conversations, messages, and important knowledge nodes should have embeddings.

However:

**Do NOT rely exclusively on vector similarity.**

Vector similarity answers:

> "What is semantically similar?"

The graph answers:

> "What is related?"

The retrieval system must eventually combine both.

For the POC, design the abstraction so the embedding implementation can be swapped.

Use a local/mock embedding implementation initially if necessary.

Do not introduce external hosted LLM APIs.

---

# 6. Graph retrieval thesis

Given a new task such as:

"Fix the payment retry logic."

The system should:

### Step 1 — Semantic retrieval

Find initial seed nodes based on semantic similarity.

For example:

Conversation #91
Decision #17
Problem #22
File: payment_service.py

### Step 2 — Graph expansion

Traverse connected nodes from those seeds.

Do NOT blindly use BFS/DFS.

Implement a **weighted graph traversal** abstraction.

Relationships should have different strengths.

For example:

same_task              = high
same_file              = high
explicit_reference     = very high
decision_for_task      = high
same_entity            = high
semantic_similarity    = medium
same_project           = lower

### Step 3 — Candidate ranking

Rank candidate memories based on multiple signals:

* semantic similarity
* graph relationship strength
* path strength
* task similarity
* entity overlap
* file overlap
* recency
* node type
* confidence
* token cost

### Step 4 — Context packing

Given a fixed context budget, select the highest-value information.

Example:

Instead of returning:

40,000 tokens of historical conversation

return:

* relevant decision
* relevant constraint
* relevant previous failure
* relevant architecture
* small relevant conversation excerpts

Total:

~2,000–4,000 tokens.

---

# 7. Important concept: context continuity

The system should optimize for:

> "What information would I need to know to continue this engineering task?"

rather than:

> "Which previous conversations are most similar?"

This distinction is extremely important.

A historically distant conversation may contain a critical architectural decision.

A very similar conversation may contain irrelevant debugging noise.

Therefore retrieval must be **relationship-aware**, not purely similarity-based.

---

# 8. Temporal memory

Engineering decisions change over time.

The graph must support temporal relationships.

Example:

Decision A:
"Use Redis for caching."

Later:

Decision B:
"Redis caused instability; use internal cache."

Represent:

Decision B
|
└── supersedes → Decision A

When retrieving current context, the system should prefer the current decision while retaining historical knowledge.

Every relevant node should therefore have:

* created_at
* updated_at
* validity_start
* validity_end where applicable
* source conversation

---

# 9. Storage

For the initial POC use a simple local architecture.

Prefer:

* Python
* SQLite
* SQLite FTS5 for keyword retrieval
* local vector index or a simple pluggable vector store
* filesystem for raw conversation artifacts

Do NOT introduce:

* PostgreSQL
* Redis
* Kafka
* Neo4j
* Kubernetes
* microservices
* cloud infrastructure

The goal is to validate the retrieval algorithm, not infrastructure.

Use a modular architecture so storage can be replaced later.

---

# 10. Suggested Python structure

Start with:

contextos/
│
├── pyproject.toml
├── README.md
│
├── src/
│   └── contextos/
│       │
│       ├── domain/
│       │   ├── nodes.py
│       │   ├── edges.py
│       │   ├── sessions.py
│       │   └── context.py
│       │
│       ├── graph/
│       │   ├── graph.py
│       │   ├── traversal.py
│       │   └── ranking.py
│       │
│       ├── retrieval/
│       │   ├── semantic.py
│       │   ├── keyword.py
│       │   ├── hybrid.py
│       │   └── context_packer.py
│       │
│       ├── ingestion/
│       │   ├── conversation.py
│       │   └── extraction.py
│       │
│       ├── storage/
│       │   ├── database.py
│       │   ├── models.py
│       │   └── repositories/
│       │
│       ├── embeddings/
│       │   ├── interface.py
│       │   └── local.py
│       │
│       ├── sessions/
│       │   └── manager.py
│       │
│       └── cli/
│           └── main.py
│
└── tests/

You may improve this structure if there is a strong architectural reason.

---

# 11. Domain model

Design proper domain models before implementing retrieval.

At minimum:

Node:

* id
* type
* content
* metadata
* embedding reference
* project_id
* source_session_id
* created_at
* updated_at
* confidence

Edge:

* id
* source_node_id
* target_node_id
* relationship_type
* weight
* metadata
* created_at

Session:

* id
* project_id
* objective
* status
* created_at
* updated_at

ContextPackage:

* query
* selected_nodes
* selected_edges
* context_text
* estimated_tokens
* retrieval_trace

---

# 12. Ingestion

For the POC, support importing a conversation from a simple JSON format.

Create an example format such as:

{
"session_id": "session-001",
"project": "payment-service",
"messages": [
{
"role": "user",
"content": "..."
},
{
"role": "assistant",
"content": "..."
}
]
}

The ingestion pipeline should:

1. Store the raw conversation.
2. Create Conversation and Message nodes.
3. Generate embeddings through the pluggable embedding interface.
4. Identify obvious engineering entities/relationships using deterministic techniques where possible.
5. Create graph edges.
6. Store everything.

Do NOT build a sophisticated autonomous knowledge extraction model yet.

The first version should favor deterministic, inspectable behavior.

---

# 13. Retrieval API

Create a core API like:

retrieve_context(
query: str,
project_id: str,
token_budget: int
) -> ContextPackage

Internally:

query
↓
semantic seeds
↓
keyword/entity seeds
↓
graph expansion
↓
weighted path ranking
↓
candidate scoring
↓
deduplication
↓
token-aware context packing
↓
ContextPackage

The retrieval engine should expose a detailed trace explaining WHY each node was selected.

Example:

Selected:

Decision #17

Reason:

* semantic similarity: 0.91
* same project: true
* connected to seed Chat #91
* applies_to queried task
* recent
* low token cost

This explainability is important.

---

# 14. Retrieval experiments

Build the architecture so we can compare retrieval strategies.

At minimum support:

### Baseline A

Vector-only retrieval

### Baseline B

Keyword-only retrieval

### Experiment C

Vector + graph

### Experiment D

Vector + graph + temporal relationships

### Experiment E

Vector + graph + temporal + token-aware ranking

We want to empirically answer:

> Does graph traversal actually produce better engineering continuity than vector retrieval alone?

Track:

* precision
* recall
* retrieval latency
* number of retrieved nodes
* context token count
* relevant context ratio
* irrelevant context ratio

---

# 15. Very important: build a retrieval benchmark

Create a small synthetic dataset of engineering conversations.

For example:

Project: payment-service

Conversations:

1. Authentication architecture
2. JWT implementation
3. JWT refresh bug
4. Payment retry architecture
5. Redis timeout issue
6. Retry policy decision
7. Database transaction discussion
8. API error handling
9. Payment retry implementation
10. Refactoring discussion

Then create queries such as:

"Add retry handling to payment API."

"For authentication, why did we move JWT validation into middleware?"

"What was the decision regarding Redis?"

The benchmark should contain manually defined expected relevant memories.

This will allow us to measure whether our graph actually works.

---

# 16. CLI

Build a minimal CLI.

Commands:

contextos ingest <file>

contextos search "<query>"

contextos retrieve "<query>" --budget 3000

contextos graph <node_id>

contextos session list

contextos session show <id>

contextos benchmark

contextos stats

The most important command should be:

contextos retrieve "Fix payment retry logic" --budget 3000

It should print:

1. Retrieved nodes
2. Graph paths
3. Relevance scores
4. Why each node was selected
5. Final context
6. Estimated token count

---

# 17. Architecture principles

Follow these principles:

### Local first

No external company data.

### Provider independent

No dependency on OpenAI/Anthropic/Gemini/etc.

### IDE independent

No dependency on Kiro/Cursor/etc.

### Explainable

Every retrieval decision should be inspectable.

### Experiment driven

We are trying to validate a retrieval hypothesis.

### Modular

Embedding, storage, graph engine and retrieval algorithms should be replaceable.

### Token conscious

Context size is a first-class constraint.

### Don't overengineer

This is a research-grade POC, not a production platform.

---

# 18. First implementation milestone

Do NOT implement everything at once.

First build:

1. Domain models
2. SQLite storage
3. Conversation ingestion
4. Graph representation
5. Simple local embeddings
6. Vector retrieval
7. Weighted graph traversal
8. Hybrid retrieval
9. Context packing
10. CLI
11. Benchmark dataset
12. Retrieval evaluation

Only after this works should we add:

* automatic memory extraction
* loop detection
* IDE integrations
* MCP
* Kiro hooks
* dashboards

---

# 19. First engineering objective

The first demo should look like this:

I import 10–20 historical engineering conversations.

Then I run:

contextos retrieve "Fix payment retry logic" --budget 3000

The system should discover:

Conversation #4
Decision #6
Problem #5
File #payment_service.py
Conversation #9

and produce a compact context package.

Then I should be able to give that context to a completely new AI coding session and observe:

**The new agent understands the previous engineering decisions without receiving the original conversations.**

That is the first proof that the project works.

---

# 20. Important instruction

Do not blindly implement this entire specification.

First:

1. Analyze the architecture.
2. Identify weaknesses in the proposed graph-memory approach.
3. Identify the minimum viable architecture required to test the core hypothesis.
4. Propose the domain model and retrieval algorithm.
5. Explain any changes you recommend.
6. Then implement Phase 1 only.

I care more about validating the **Engineering Continuity Graph retrieval hypothesis** than about producing a large amount of code.

Treat this as a serious engineering/research POC.

The central question we are trying to answer is:

> **Can a graph of historical engineering conversations reconstruct the minimum relevant context required for an AI coding agent to continue work across independent conversations, while using substantially fewer context tokens than carrying forward the original conversation history?**




### 5.1 Local embedding implementation

For the initial POC, resolve the embedding implementation as follows.

Use **Sentence Transformers** with:

`BAAI/bge-small-en-v1.5`

The embedding system must run entirely locally.

Do NOT use:

* OpenAI embeddings
* Anthropic embeddings
* Gemini embeddings
* Ollama embeddings
* hosted embedding APIs
* any network-dependent embedding service at runtime

Install:

`sentence-transformers`

Use the model through the standard Sentence Transformers interface.

The embedding implementation should be isolated behind an interface so that we can replace the model later without changing the retrieval system.

Example abstraction:

```python
from typing import Protocol, Sequence


class EmbeddingProvider(Protocol):
    @property
    def dimension(self) -> int:
        ...

    def embed_documents(
        self,
        texts: Sequence[str],
    ) -> list[list[float]]:
        ...

    def embed_query(
        self,
        text: str,
    ) -> list[float]:
        ...
```

Implement:

```python
class BGEEmbeddingProvider:
    ...
```

### Embedding configuration

Do not hard-code the model throughout the application.

Use configuration such as:

```toml
[embedding]
provider = "sentence-transformers"
model = "BAAI/bge-small-en-v1.5"
normalize_embeddings = true
batch_size = 32
```

The model should be loaded once and reused rather than instantiated for every embedding request.

### Important: normalize embeddings

Generate normalized embeddings so cosine similarity can be implemented efficiently as a dot product.

The retrieval layer should expose:

```python
similarity(query_embedding, candidate_embedding)
```

rather than coupling itself directly to Sentence Transformers.

### Embedding persistence

Do not regenerate embeddings every time the application starts.

Persist embeddings alongside their node identity.

At the POC scale, storing them as serialized vectors in SQLite is acceptable.

However, keep the storage abstraction separate:

```text
Node
  │
  └── embedding_id
          │
          ▼
   EmbeddingRepository
```

This allows us to move to a dedicated local vector index later without changing the domain model.

### Embedding cache

Implement content-based caching.

Calculate a deterministic hash of the text being embedded:

```text
SHA256(normalized_text)
```

Store:

```text
content_hash
model_name
model_version
embedding_dimension
embedding
created_at
```

If the same content is encountered again with the same model, reuse the existing embedding.

If the model changes, embeddings must be treated as incompatible and regenerated.

### Batch processing

Conversation ingestion must batch embedding requests.

Do NOT do:

```python
for message in messages:
    model.encode(message)
```

Instead:

```python
model.encode(
    texts,
    batch_size=32,
    normalize_embeddings=True,
)
```

This is important because conversations may contain hundreds or thousands of messages.

### What gets embedded

Initially embed:

1. Conversation summaries/content
2. Individual messages
3. Knowledge nodes such as:

   * Decision
   * Problem
   * Constraint
   * Solution
   * Error
   * Architecture
   * Technology

Do NOT embed every graph edge.

Edges are structural relationships, not semantic documents.

### Conversation representation

Do not blindly concatenate an entire large conversation into one embedding.

For the POC:

```text
Conversation
    │
    ├── Message embeddings
    │
    └── Conversation-level embedding
```

The conversation-level embedding should represent the overall conversation topic.

Individual message embeddings allow more precise retrieval.

This distinction is important for testing the hypothesis that graph traversal can recover relevant context without retrieving the entire historical conversation.

### Retrieval baseline

Implement vector-only retrieval first:

```text
query
  ↓
query embedding
  ↓
cosine similarity
  ↓
top-K nodes
```

This becomes our baseline.

Then implement:

```text
vector retrieval
      +
graph expansion
      +
weighted ranking
```

This allows us to experimentally determine whether the graph actually improves retrieval.

### No premature optimization

Do not introduce FAISS, Qdrant, Chroma, pgvector, or another vector database initially.

For the POC, use:

```text
SQLite
+
numpy
+
normalized embeddings
```

For small datasets, cosine similarity can simply be calculated against the stored vectors.

If benchmark results show that retrieval becomes a bottleneck, introduce a local vector index as a separate optimization.

The important thing at this stage is validating the **retrieval algorithm**, not optimizing vector search infrastructure.

### Reproducibility

Record the embedding model and configuration in the database.

Every embedding must be associated with:

```text
model_name
model_version
dimension
normalization
content_hash
```

The benchmark must report which embedding model produced the results.

### Embedding quality experiment

The benchmark should eventually compare:

```text
Vector-only
```

against:

```text
Vector + Graph
```

using the exact same embedding model.

Do not change both the embedding model and retrieval algorithm simultaneously during an experiment.

We want to isolate the effect of the graph.

---

## Updated embedding architecture

The resulting architecture should be:

```text
                    ┌─────────────────────┐
                    │   EmbeddingProvider │
                    │      Interface      │
                    └──────────┬──────────┘
                               │
                               ▼
                  ┌────────────────────────┐
                  │ BGEEmbeddingProvider   │
                  │                        │
                  │ bge-small-en-v1.5     │
                  │ local SentenceTrans.  │
                  └────────────┬───────────┘
                               │
                    ┌──────────┴──────────┐
                    │                     │
                    ▼                     ▼
             Document Embeddings     Query Embedding
                    │                     │
                    ▼                     ▼
             Embedding Repository   Retrieval Engine
                    │                     │
                    └──────────┬──────────┘
                               ▼
                         Hybrid Retrieval
                               │
                    ┌──────────┴──────────┐
                    ▼                     ▼
              Vector Similarity      Graph Traversal
                    │                     │
                    └──────────┬──────────┘
                               ▼
                         Context Ranking
                               │
                               ▼
                         Context Package
```

The embedding model is therefore an implementation detail.

The **Engineering Continuity Graph retrieval algorithm is the thing we are actually evaluating.**
