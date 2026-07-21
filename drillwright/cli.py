from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table

from drillwright import __version__
from drillwright.client import InferenceError, OpenAICompatClient
from drillwright.dataset import (
    append_jsonl,
    new_record,
    read_jsonl,
    to_prompt_completion,
    to_sft_messages,
    write_jsonl,
)
from drillwright.evaluate import score_record
from drillwright.packs_loader import list_packs, load_pack

app = typer.Typer(
    add_completion=False,
    no_args_is_help=True,
    help="Drillwright — collect training data and run inference for cybersecurity sub-disciplines.",
)
console = Console()


@app.command("version")
def version() -> None:
    """Print version."""
    console.print(__version__)


@app.command("packs")
def packs_cmd() -> None:
    """List available discipline packs."""
    table = Table(title="Drillwright discipline packs")
    table.add_column("ID", style="cyan")
    table.add_column("Name")
    table.add_column("Summary")
    for pack in list_packs():
        table.add_row(pack.get("id", ""), pack.get("name", ""), pack.get("summary", ""))
    console.print(table)


@app.command("collect")
def collect(
    discipline: str = typer.Option(..., "--discipline", "-d", help="Discipline pack id"),
    out: Path = typer.Option(Path("./data/collected.jsonl"), "--out", "-o"),
    task: Optional[str] = typer.Option(None, "--task", "-t"),
) -> None:
    """Interactively collect one labelled example into a JSONL dataset."""
    pack = load_pack(discipline)
    task_name = task or (pack.get("tasks") or ["default"])[0]
    console.print(f"[bold]{pack.get('name')}[/bold] — task={task_name}")
    console.print(pack.get("summary", ""))
    input_obj: dict = {}
    for field in pack.get("input_fields", []):
        value = typer.prompt(f"input.{field}")
        input_obj[field] = value
    output_obj: dict = {}
    for field in pack.get("output_fields", []):
        value = typer.prompt(f"output.{field} (JSON or text)")
        try:
            output_obj[field] = json.loads(value)
        except json.JSONDecodeError:
            if "," in value and field.endswith("s"):
                output_obj[field] = [part.strip() for part in value.split(",") if part.strip()]
            else:
                output_obj[field] = value
    record = new_record(discipline, task_name, input_obj, output_obj, meta={"source": "interactive"})
    n = append_jsonl(out, [record])
    console.print(f"[green]Appended {n} record[/green] → {out} ({record['id']})")


@app.command("ingest")
def ingest(
    source: Path = typer.Argument(..., exists=True, readable=True, help="File or directory of .txt/.md notes"),
    discipline: str = typer.Option(..., "--discipline", "-d"),
    out: Path = typer.Option(Path("./data/ingested.jsonl"), "--out", "-o"),
    field: str = typer.Option("source_text", "--field", help="Input field name for raw text"),
) -> None:
    """Ingest raw text notes as unlabelled (or weakly labelled) dataset rows."""
    pack = load_pack(discipline)
    paths: list[Path]
    if source.is_dir():
        paths = sorted([*source.glob("*.txt"), *source.glob("*.md")])
    else:
        paths = [source]
    if not paths:
        raise typer.BadParameter("No .txt or .md files found")
    task_name = (pack.get("tasks") or ["ingest"])[0]
    records = []
    for path in paths:
        text = path.read_text(encoding="utf-8", errors="replace").strip()
        if not text:
            continue
        records.append(
            new_record(
                discipline,
                task_name,
                {field: text},
                {},
                meta={"source": "ingest", "filename": path.name},
            )
        )
    n = append_jsonl(out, records)
    console.print(f"[green]Ingested {n} notes[/green] → {out}")


@app.command("export")
def export_cmd(
    dataset: Path = typer.Argument(..., exists=True, readable=True),
    out: Path = typer.Option(..., "--out", "-o"),
    format: str = typer.Option("sft", "--format", "-f", help="sft | prompt"),
    discipline: Optional[str] = typer.Option(None, "--discipline", "-d"),
) -> None:
    """Export Drillwright JSONL to SFT chat or prompt/completion format."""
    rows = read_jsonl(dataset)
    if discipline:
        rows = [r for r in rows if r.get("discipline") == discipline]
    if not rows:
        raise typer.BadParameter("No rows to export")
    exported = []
    for row in rows:
        pack = load_pack(row["discipline"])
        system = pack.get("system_prompt", "You are a cybersecurity assistant.")
        if format == "sft":
            exported.append(to_sft_messages(row, system))
        elif format == "prompt":
            exported.append(to_prompt_completion(row, system))
        else:
            raise typer.BadParameter("format must be sft or prompt")
    n = write_jsonl(out, exported)
    console.print(f"[green]Exported {n} rows[/green] ({format}) → {out}")


@app.command("infer")
def infer(
    discipline: str = typer.Option(..., "--discipline", "-d"),
    prompt: Optional[str] = typer.Option(None, "--prompt", "-p", help="Free-text user prompt"),
    input_json: Optional[Path] = typer.Option(None, "--input-json", help="JSON file used as structured input"),
    model: Optional[str] = typer.Option(None, "--model", "-m"),
    base_url: Optional[str] = typer.Option(None, "--base-url"),
    temperature: float = typer.Option(0.2, "--temperature"),
) -> None:
    """Run inference for a discipline against a local OpenAI-compatible SLM server."""
    pack = load_pack(discipline)
    if input_json:
        payload = json.loads(input_json.read_text(encoding="utf-8"))
        user_content = json.dumps(payload, ensure_ascii=False, indent=2)
    elif prompt:
        # Map free text onto the first input field when possible
        fields = pack.get("input_fields") or ["source_text"]
        user_content = json.dumps({fields[0]: prompt}, ensure_ascii=False, indent=2)
    else:
        raise typer.BadParameter("Provide --prompt or --input-json")

    client = OpenAICompatClient(base_url=base_url, model=model)
    messages = [
        {"role": "system", "content": pack.get("system_prompt", "")},
        {"role": "user", "content": user_content},
    ]
    console.print(f"[dim]model={client.model}  endpoint={client.base_url}[/dim]")
    try:
        text = client.chat(messages, temperature=temperature)
    except InferenceError as exc:
        console.print(f"[red]{exc}[/red]")
        raise typer.Exit(code=1) from exc
    console.print(text)


@app.command("evaluate")
def evaluate(
    dataset: Path = typer.Argument(..., exists=True, readable=True),
    discipline: Optional[str] = typer.Option(None, "--discipline", "-d"),
    model: Optional[str] = typer.Option(None, "--model", "-m"),
    base_url: Optional[str] = typer.Option(None, "--base-url"),
    limit: int = typer.Option(0, "--limit", help="Max rows (0 = all)"),
) -> None:
    """Run labelled examples through the model and print simple scores."""
    rows = read_jsonl(dataset)
    if discipline:
        rows = [r for r in rows if r.get("discipline") == discipline]
    if limit > 0:
        rows = rows[:limit]
    if not rows:
        raise typer.BadParameter("No rows to evaluate")

    client = OpenAICompatClient(base_url=base_url, model=model)
    scores = []
    for row in rows:
        pack = load_pack(row["discipline"])
        messages = [
            {"role": "system", "content": pack.get("system_prompt", "")},
            {"role": "user", "content": json.dumps(row.get("input", {}), ensure_ascii=False, indent=2)},
        ]
        try:
            text = client.chat(messages)
        except InferenceError as exc:
            console.print(f"[red]{row.get('id')}: {exc}[/red]")
            continue
        result = score_record(row["discipline"], row.get("output", {}), text)
        result["id"] = row.get("id")
        scores.append(result)
        mark = "✓" if result["ok"] else "✗"
        console.print(f"{mark} {row.get('id')} score={result['score']:.2f} ({result['metric']})")

    if not scores:
        raise typer.Exit(code=1)
    avg = sum(s["score"] for s in scores) / len(scores)
    console.print(f"[bold]Average score: {avg:.3f}[/bold] over {len(scores)} rows")


if __name__ == "__main__":
    app()
