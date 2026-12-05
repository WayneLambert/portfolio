from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal, TypedDict


class ResolvedAddress(TypedDict):
    family: Literal["IPv4", "IPv6"]
    address: str


@dataclass(slots=True)
class TraceEvent:
    stage: str
    message: str
    duration_ms: float | None = None
    success: bool | None = None
    error: str = ""


@dataclass(slots=True)
class TraceResult:
    url: str
    method: str = "GET"

    dns_time_ms: float | None = None
    tcp_time_ms: float | None = None
    tls_time_ms: float | None = None
    http_time_ms: float | None = None
    total_time_ms: float | None = None

    status_code: int | None = None
    final_url: str | None = None
    http_version: str | None = None
    response_headers: dict[str, str] = field(default_factory=dict)
    response_body_bytes: int | None = None
    resolved_addresses: list[ResolvedAddress] = field(default_factory=list)
    selected_address: str | None = None
    selected_address_family: str | None = None

    events: list[TraceEvent] = field(default_factory=list)

    def add_event(
        self,
        stage: str,
        message: str,
        *,
        duration_ms: float | None = None,
        success: bool | None = None,
        error: str = "",
    ):
        self.events.append(
            TraceEvent(
                stage=stage,
                message=message,
                duration_ms=duration_ms,
                success=success,
                error=error,
            )
        )
