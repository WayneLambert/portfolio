from rich import box
from rich.console import Console
from rich.table import Table

from net_trace.results import TraceResult


def print_trace(trace: TraceResult, console: Console | None = None) -> None:
    console = console or Console()

    summary = Table(title="HTTP Request and Response", box=box.SIMPLE, title_justify="left")
    summary.add_column("Field")
    summary.add_column("Value")

    summary.add_row("Requested URL", trace.url)
    summary.add_row("Method", trace.method)
    summary.add_row("Status", str(trace.status_code or "No response"))
    summary.add_row("Final URL", trace.final_url or "—")
    summary.add_row("HTTP version", trace.http_version or "—")
    summary.add_row(
        "HTTPX elapsed",
        f"{trace.http_time_ms:.2f} ms" if trace.http_time_ms is not None else "—",
    )
    summary.add_row(
        "Decoded body size",
        f"{trace.response_body_bytes} bytes" if trace.response_body_bytes is not None else "—",
    )

    trace_events = Table(title="Trace Events", box=box.SIMPLE, title_justify="left")
    columns = ("Stage", "Observation", "Elapsed")
    for column in columns:
        trace_events.add_column(column)

    for event in trace.events:
        elapsed = f"{event.duration_ms:.2f} ms" if event.duration_ms is not None else "—"
        trace_events.add_row(event.stage, event.message, elapsed)

    console.print(summary)
    console.print(trace_events)
