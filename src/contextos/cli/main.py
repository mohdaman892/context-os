from __future__ import annotations

from pathlib import Path

import typer

from contextos.app import ContextOS
from contextos.config import load_config
from contextos.retrieval.strategies import STRATEGIES

app = typer.Typer(help="Engineering Continuity Graph CLI", no_args_is_help=True)
session_app = typer.Typer(help="Session commands")
app.add_typer(session_app, name="session")
mcp_app = typer.Typer(help="Run the local MCP server")
app.add_typer(mcp_app, name="mcp")


def _os(config: Path | None = None) -> ContextOS:
    return ContextOS(load_config(config) if config else load_config())


@app.command()
def ingest(
    file: Path = typer.Argument(..., exists=True, help="Conversation JSON file or directory"),
    config: Path | None = typer.Option(None, "--config", "-c"),
) -> None:
    runtime = _os(config)
    paths = sorted(file.glob("*.json")) if file.is_dir() else [file]
    if not paths:
        raise typer.BadParameter("No JSON files to ingest")
    for path in paths:
        session_id = runtime.ingest(path)
        typer.echo(f"ingested {path.name} -> session {session_id}")


@app.command()
def search(
    query: str = typer.Argument(...),
    project: str = typer.Option(..., "--project", "-p"),
    k: int = typer.Option(10, "--k"),
    config: Path | None = typer.Option(None, "--config", "-c"),
) -> None:
    runtime = _os(config)
    package = runtime.retrieve(query, project, token_budget=4000, strategy="a")
    for i, node in enumerate(package.selected_nodes[:k], start=1):
        typer.echo(f"{i}. [{node.type.value}] {node.id}  {node.title}")


@app.command()
def retrieve(
    query: str = typer.Argument(...),
    project: str = typer.Option(..., "--project", "-p"),
    budget: int = typer.Option(3000, "--budget"),
    strategy: str = typer.Option("experiment_e", "--strategy", "-s"),
    config: Path | None = typer.Option(None, "--config", "-c"),
) -> None:
    runtime = _os(config)
    package = runtime.retrieve(query, project, token_budget=budget, strategy=strategy)
    typer.echo(f"strategy: {package.strategy}")
    typer.echo(f"estimated_tokens: {package.estimated_tokens} (char/4 estimate)")
    typer.echo(f"seeds: {', '.join(package.retrieval_trace.seed_ids)}")
    typer.echo("")
    typer.echo("== retrieved nodes ==")
    for entry, node in zip(package.retrieval_trace.entries, package.selected_nodes, strict=True):
        typer.echo(f"\n{node.type.value}: {node.id}")
        typer.echo(f"  title: {node.title}")
        typer.echo(f"  score: {entry.score:.3f}")
        typer.echo(f"  path: {' -> '.join(entry.path)}")
        typer.echo(f"  why: {entry.reason}")
    typer.echo("\n== graph paths ==")
    for entry in package.retrieval_trace.entries:
        if entry.relations:
            typer.echo(f"  {' -> '.join(entry.path)} ({', '.join(entry.relations)})")
    typer.echo("\n== final context ==")
    typer.echo(package.context_text)


@app.command()
def graph(
    node_id: str = typer.Argument(...),
    config: Path | None = typer.Option(None, "--config", "-c"),
) -> None:
    runtime = _os(config)
    node = runtime.graph_repo.get_node(node_id)
    if not node:
        raise typer.Exit(code=1)
    typer.echo(f"{node.type.value} {node.id}")
    typer.echo(node.title)
    typer.echo(node.content)
    typer.echo("\nneighbors:")
    for edge, other in runtime.graph_repo.neighbors(node_id):
        typer.echo(f"  {edge.relationship_type.value} -> {other} (w={edge.weight})")


@session_app.command("list")
def session_list(
    project: str | None = typer.Option(None, "--project", "-p"),
    config: Path | None = typer.Option(None, "--config", "-c"),
) -> None:
    runtime = _os(config)
    for session in runtime.sessions.list(project):
        typer.echo(f"{session.id}\t{session.project_id}\t{session.objective}")


@session_app.command("show")
def session_show(
    session_id: str = typer.Argument(...),
    config: Path | None = typer.Option(None, "--config", "-c"),
) -> None:
    runtime = _os(config)
    session = runtime.sessions.get(session_id)
    if not session:
        raise typer.Exit(code=1)
    typer.echo(f"id: {session.id}")
    typer.echo(f"project: {session.project_id}")
    typer.echo(f"objective: {session.objective}")
    typer.echo(f"status: {session.status.value}")
    conv = runtime.graph_repo.get_node(f"conversation:{session_id}")
    if conv:
        typer.echo(f"conversation: {conv.id}")
        typer.echo(conv.content)


@app.command()
def stats(config: Path | None = typer.Option(None, "--config", "-c")) -> None:
    runtime = _os(config)
    counts = runtime.graph_repo.counts()
    info = runtime.embed_repo.model_info()
    typer.echo(f"nodes: {counts['nodes']}")
    typer.echo(f"edges: {counts['edges']}")
    typer.echo(f"sessions: {counts['sessions']}")
    typer.echo(f"retrieval_runs: {runtime.telemetry.count()}")
    if info:
        typer.echo(f"embedding_model: {info.get('model_name')} dim={info.get('dimension')}")
    typer.echo(f"strategies: {', '.join(sorted({s.name for s in STRATEGIES.values()}))}")


@app.command()
def benchmark(
    dataset: Path = typer.Option(
        Path("benchmark/payment_service"),
        "--dataset",
        help="Dataset directory with conversations/ and queries.json",
    ),
    project: str = typer.Option("payment-service", "--project", "-p"),
    budget: int = typer.Option(3000, "--budget"),
    config: Path | None = typer.Option(None, "--config", "-c"),
) -> None:
    from contextos.benchmark.runner import run_benchmark

    runtime = _os(config)
    result_path = run_benchmark(runtime, dataset, project, budget)
    typer.echo(f"wrote {result_path}")


@mcp_app.command("serve")
def mcp_serve() -> None:
    """Start the ContextOS MCP server on stdio (for Cursor, Antigravity, etc.)."""
    from contextos.mcp.server import run

    run()


def main() -> None:
    app()


if __name__ == "__main__":
    main()
