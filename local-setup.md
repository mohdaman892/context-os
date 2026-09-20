# Local setup

This is a **local-first** Engineering Continuity Graph. Each machine runs its own MCP server and SQLite graph. Cursor does **not** scrape chats. The agent must call tools to retrieve and ingest memory.

Retrieval is **query-based and budget-limited**. A new chat gets a compact package of related decisions, constraints, and a few messages (~3k tokens by default), not the full history of every prior session.

## Prerequisites

- Python **3.11+** (3.12–3.14 work)
- Cursor (or any MCP host)
- Disk space for the embedding model `BAAI/bge-small-en-v1.5` (downloaded once, then offline)

## 1. Install

From this repository:

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

Confirm the CLI:

```bash
contextos --help
```

## 2. Smoke-test the CLI

Ingest the demo corpus, then retrieve:

```bash
contextos ingest demo/context-os/conversations
contextos retrieve "Why did we not use Neo4j?" --project context-os --budget 3000
contextos stats
```

`--project` must match the JSON `"project"` field (here `context-os`). It is **not** a filesystem path.

First retrieve that uses the real embedder downloads BGE. Unit tests use hash embeddings unless you set `CONTEXTOS_SLOW=1`.

## 3. Enable MCP in Cursor

This repo already includes:

- [`.cursor/mcp.json`](.cursor/mcp.json) — stdio server
- [`.cursor/rules/contextos-mcp.mdc`](.cursor/rules/contextos-mcp.mdc) — always-on agent instruction

Default MCP config:

```json
{
  "mcpServers": {
    "contextos": {
      "command": "${workspaceFolder}/.venv/bin/python",
      "args": ["-m", "contextos.mcp"],
      "env": {
        "CONTEXTOS_PROJECT": "context-os"
      }
    }
  }
}
```

Then:

1. Open this folder as the Cursor workspace.
2. Confirm **Settings → MCP** shows `contextos` as connected (not errored).
3. Restart Cursor or reload MCP if the server was updated.
4. In a new chat, ask the agent to call `contextos_stats`. You should see node/edge counts.

If `${workspaceFolder}` is not expanded, set `command` to the absolute path of `.venv/bin/python`.

Equivalents on PATH: `contextos-mcp` or `contextos mcp serve`.

### Other MCP hosts

Paste this instruction into the host’s always-on rules:

> If ContextOS MCP tools are available: (1) at the start of engineering work call `retrieve_context` with the user's ask; (2) use `context_text` as prior memory; (3) after a meaningful user+assistant exchange call `ingest_messages` with those turns; (4) skip secrets, `.env`, and empty chitchat.

## 4. Daily use

| When | What the agent should do |
|------|---------------------------|
| Start of a real engineering task | `retrieve_context` with your current ask and `project_id` (default: `CONTEXTOS_PROJECT`) |
| After a meaningful exchange | `ingest_messages` with `[{ "role": "user"\|"assistant", "content": "..." }]` |
| Empty chitchat / secrets / `.env` / huge dumps | Skip ingest |

Tools:

- `retrieve_context` — compact continuity package for this query
- `ingest_messages` — append turns to the local graph
- `ingest_file` — ingest a conversation JSON file from disk
- `contextos_stats` — graph size and embedding model

Live sessions default to `live-{project}-{YYYYMMDD}` (UTC).

CLI equivalents:

```bash
contextos retrieve "Fix payment retry logic" --project payment-service --budget 3000
contextos ingest path/to/session.json
```

## 5. Use it on another product repo

1. Install ContextOS into that repo’s venv (`pip install -e /path/to/context-os` or `pip install git+https://github.com/<you>/context-os.git`).
2. Copy `.cursor/mcp.json` and `.cursor/rules/contextos-mcp.mdc`.
3. Set `CONTEXTOS_PROJECT` to a **stable product id** (same string on every machine).
4. In the Cursor rule, use that same `project_id`.
5. Restart Cursor and confirm MCP is connected.

Optional shared memory folder in the product repo (committed JSON, not the SQLite db):

```text
memory/conversations/*.json
```

After `git pull`:

```bash
contextos ingest memory/conversations
```

Minimal JSON:

```json
{
  "session_id": "session-001",
  "project": "your-product-id",
  "objective": "Short objective",
  "messages": [
    { "role": "user", "content": "..." },
    { "role": "assistant", "content": "Decision: ...\n\nConstraint: ..." }
  ]
}
```

See [`demo/context-os/conversations/`](demo/context-os/conversations/) for examples.

## 6. Where data lives

| Path | Purpose | Git |
|------|---------|-----|
| `.contextos/data/` | SQLite graph, embeddings, raw session JSON | gitignored |
| `contextos.toml` | Retrieval/graph/embedding knobs | commit |
| Demo JSON under `demo/` | Walkthrough corpus | commit |

Override store location with `CONTEXTOS_DATA_DIR`. Token counts are a **character/4 estimate**.

Do **not** commit `.venv/`, `.contextos/`, or `*.sqlite`.

## 7. What a new chat will (and will not) see

- **Will see:** ingested decisions, constraints, related files/errors, and a small number of messages that rank well for the current query.
- **Will not see:** chats that were never ingested; secrets the agent skipped; the entire transcript of every past session.

Default packer caps (see `contextos.toml`): token budget ~3000, max 12 nodes, max 6 message nodes, max 4 items per conversation.

## 8. Troubleshooting

**MCP: `No module named 'mcp.server.fastmcp'`**  
The SDK is mcp 2.x (`FastMCP` → `MCPServer`). This repo requires `mcp>=2.0`. Reinstall with `pip install -e ".[dev]"` and restart MCP.

**MCP connected but the agent never retrieves**  
Confirm [`.cursor/rules/contextos-mcp.mdc`](.cursor/rules/contextos-mcp.mdc) is present and `alwaysApply: true`. MCP cannot see the chat unless the agent calls tools.

**Retrieve returns nothing useful**  
Check `project_id` / `--project` matches the ingested JSON `"project"` field. Run `contextos stats` or `contextos_stats`.

**First retrieve is slow**  
Normal: BGE model download. Later runs are local.

**`${workspaceFolder}` not expanded**  
Use the absolute path to `.venv/bin/python` in `.cursor/mcp.json`.

## Tests

```bash
pytest
```

Set `CONTEXTOS_SLOW=1` to load BGE in tests.

## Out of scope

LLM extraction, loop detection, chat-log scraping, Cursor hooks, remote MCP, FAISS/Qdrant. Team sharing today is **export conversation JSON → commit → teammates ingest**.
