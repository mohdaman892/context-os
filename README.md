# Engineering Continuity Graph (ECG)

Local-first Python POC for **maximum engineering continuity with minimum context**.

A conversation is an execution trace. Durable memory is a graph of engineering artifacts (decisions, constraints, failures, files) plus embeddings. A new coding agent should receive a compact, explainable context package instead of a prior chat dump.

## Setup

Step-by-step install, Cursor MCP, daily use, and troubleshooting: **[local-setup.md](local-setup.md)**.

Python 3.11+. First embedding run downloads `BAAI/bge-small-en-v1.5` (offline afterwards).

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

Data defaults to `.contextos/data` (see `contextos.toml`). Override with `CONTEXTOS_DATA_DIR`. Token counts are a **character/4 estimate**.

## MCP (Cursor, Antigravity, any MCP host)

ECG does not scrape IDE transcripts. The agent must call tools. Enable the **local stdio server** and an always-on instruction so that happens automatically.

Host-agnostic config:

```json
{
  "mcpServers": {
    "contextos": {
      "command": "/absolute/path/to/.venv/bin/python",
      "args": ["-m", "contextos.mcp"],
      "env": {
        "CONTEXTOS_PROJECT": "your-project-id"
      }
    }
  }
}
```

Equivalents: `contextos-mcp` or `contextos mcp serve` on PATH.

This repo ships [`.cursor/mcp.json`](.cursor/mcp.json) and [`.cursor/rules/contextos-mcp.mdc`](.cursor/rules/contextos-mcp.mdc). Restart Cursor after enabling MCP. If `${workspaceFolder}` is not expanded, use the absolute path to `.venv/bin/python`.

**Agent instruction (paste into Antigravity / other hosts):**

If ContextOS MCP tools are available: (1) at the start of engineering work call `retrieve_context` with the user's ask; (2) use `context_text` as prior memory; (3) after a meaningful user+assistant exchange call `ingest_messages` with those turns; (4) skip secrets, `.env`, and empty chitchat.

Tools: `retrieve_context`, `ingest_messages`, `ingest_file`, `contextos_stats`. `project_id` defaults to `CONTEXTOS_PROJECT` or the workspace folder name. Live sessions default to `live-{project}-{YYYYMMDD}` (UTC).

## CLI demo

```bash
contextos ingest demo/context-os/conversations
contextos retrieve "Why did we not use Neo4j?" --project context-os --budget 3000
contextos ingest benchmark/payment_service/conversations
contextos retrieve "Fix payment retry logic" --project payment-service --budget 3000
contextos benchmark
```

`--project` is the JSON `project` field, not a filesystem path. `ingest` takes a file or directory path. `retrieve` takes an English query.

## Tests

```bash
pytest
```

Unit tests use hash embeddings (no model download). Set `CONTEXTOS_SLOW=1` to load BGE.

## Out of scope

LLM extraction, loop detection, chat-log scraping, Cursor hooks, remote MCP, FAISS/Qdrant.
