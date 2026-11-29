import socket
import time
from urllib.parse import urlparse

from django.db import transaction

import httpx

from net_trace.models import NetworkEvent, NetworkRequest
from net_trace.results import TraceResult
from net_trace.trace import measure_tcp, measure_tls


def trace_url(url: str) -> TraceResult:
    parsed = urlparse(url)

    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise ValueError("URL must include a hostname and use http:// or https://")

    try:
        port = parsed.port or (443 if parsed.scheme == "https" else 80)
    except ValueError as exc:
        raise ValueError(f"URL contains an invalid port: {exc}") from exc

    trace = TraceResult(url=url)
    total_started = time.perf_counter()
    host = parsed.hostname

    try:
        dns_started = time.perf_counter()
        ip_address = socket.gethostbyname(host)
        dns_duration_ms = (time.perf_counter() - dns_started) * 1000

        trace.dns_time_ms = dns_duration_ms
        trace.add_event(
            "DNS",
            f"{host} resolved to {ip_address}",
            duration_ms=dns_duration_ms,
            success=True,
        )

        measure_tcp(ip_address, port, trace)

        if parsed.scheme == "https":
            measure_tls(ip_address, port, host, trace)

        http_started = time.perf_counter()

        with httpx.Client(timeout=10.0, follow_redirects=True) as client:
            response = client.get(url)

        http_duration_ms = (time.perf_counter() - http_started) * 1000
        trace.http_time_ms = http_duration_ms
        trace.status_code = response.status_code
        trace.final_url = str(response.url)
        trace.http_version = response.http_version
        trace.response_headers = dict(response.headers)
        trace.response_body_bytes = len(response.content)

        trace.add_event(
            "HTTP",
            f"Received status {response.status_code}",
            duration_ms=http_duration_ms,
            success=response.is_success,
        )
        trace.add_event("HTTP", f"Final URL: {response.url}")

        for redirect in response.history:
            location = redirect.headers.get("location", "(no Location header)")
            trace.add_event(
                "REDIRECT",
                f"{redirect.status_code} {redirect.url} -> {location}",
            )

        trace.add_event("HTTP", f"Protocol: {response.http_version}")
        trace.add_event(
            "HTTP",
            f"Decoded response body: {len(response.content)} bytes",
        )

    except (OSError, httpx.HTTPError) as exc:
        trace.add_event("ERROR", str(exc), success=False, error=str(exc))

    finally:
        trace.total_time_ms = (time.perf_counter() - total_started) * 1000

    return trace


@transaction.atomic
def save_trace(trace: TraceResult) -> NetworkRequest:
    request = NetworkRequest.objects.create(
        url=trace.url,
        method=trace.method,
        status_code=trace.status_code,
        dns_time_ms=trace.dns_time_ms,
        tcp_time_ms=trace.tcp_time_ms,
        tls_time_ms=trace.tls_time_ms,
        http_time_ms=trace.http_time_ms,
        total_time_ms=trace.total_time_ms,
        final_url=trace.final_url,
        http_version=trace.http_version or "",
        response_headers=trace.response_headers,
        response_body_bytes=trace.response_body_bytes,
    )

    events = [
        NetworkEvent(
            request=request,
            sequence=sequence,
            stage=event.stage,
            message=event.message,
            duration_ms=event.duration_ms,
            success=event.success,
            error=event.error,
        )
        for sequence, event in enumerate(trace.events, start=1)
    ]

    NetworkEvent.objects.bulk_create(events)

    return request
