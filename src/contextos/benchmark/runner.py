from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from contextos.tokens import TokenCounter

STRATEGIES = ["a", "b", "c", "d", "e"]


def load_queries(dataset: Path) -> list[dict[str, Any]]:
    return json.loads((dataset / "queries.json").read_text())["queries"]


def full_history_tokens(runtime, project_id: str) -> int:
    counter = TokenCounter()
    total = 0
    for node in runtime.graph_repo.list_nodes(project_id):
        if node.type.value == "message":
            total += counter.estimate(node.content)
    return total


def metrics(gold: set[str], retrieved: list[str]) -> dict[str, float]:
    got = set(retrieved)
    tp = len(gold & got)
    precision = tp / len(got) if got else 0.0
    recall = tp / len(gold) if gold else 0.0
    relevant_ratio = tp / len(got) if got else 0.0
    irrelevant_ratio = 1.0 - relevant_ratio if got else 0.0
    return {
        "precision": precision,
        "recall": recall,
        "relevant_context_ratio": relevant_ratio,
        "irrelevant_context_ratio": irrelevant_ratio,
        "true_positives": float(tp),
    }


def run_benchmark(runtime, dataset: Path, project_id: str, token_budget: int) -> Path:
    conversations = dataset / "conversations"
    if conversations.exists():
        for path in sorted(conversations.glob("*.json")):
            runtime.ingest(path)

    queries = load_queries(dataset)
    history_tokens = full_history_tokens(runtime, project_id)
    model = getattr(runtime.provider, "model_name", "unknown")
    rows: list[dict[str, Any]] = []

    for item in queries:
        gold = set(item["gold_node_ids"])
        for strategy in STRATEGIES:
            started = time.perf_counter()
            package = runtime.retrieve(
                item["query"],
                project_id,
                token_budget=token_budget,
                strategy=strategy,
            )
            latency_ms = (time.perf_counter() - started) * 1000
            retrieved_ids = [n.id for n in package.selected_nodes]
            stats = metrics(gold, retrieved_ids)
            stats.update(
                {
                    "query_id": item["id"],
                    "query": item["query"],
                    "strategy": strategy,
                    "latency_ms": latency_ms,
                    "node_count": len(retrieved_ids),
                    "context_token_count": package.estimated_tokens,
                    "full_history_tokens": history_tokens,
                    "token_savings": 1.0 - (package.estimated_tokens / history_tokens)
                    if history_tokens
                    else 0.0,
                    "retrieved_ids": retrieved_ids,
                    "gold_node_ids": sorted(gold),
                    "embedding_model": model,
                }
            )
            rows.append(stats)

    out_dir = Path("benchmark/results")
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out_path = out_dir / f"{stamp}.json"
    payload = {
        "embedding_model": model,
        "project_id": project_id,
        "token_budget": token_budget,
        "full_history_tokens": history_tokens,
        "results": rows,
    }
    out_path.write_text(json.dumps(payload, indent=2))
    _print_table(rows)
    return out_path


def _print_table(rows: list[dict[str, Any]]) -> None:
    header = f"{'query':<12} {'S':<2} {'P':>5} {'R':>5} {'tok':>6} {'n':>3} {'ms':>7} {'save':>6}"
    print(header)
    for row in rows:
        print(
            f"{row['query_id']:<12} {row['strategy']:<2} "
            f"{row['precision']:5.2f} {row['recall']:5.2f} "
            f"{row['context_token_count']:6d} {row['node_count']:3d} "
            f"{row['latency_ms']:7.1f} {row['token_savings']:6.2f}"
        )
