import socket
import time
from urllib.parse import urlparse

from django.db import transaction

import httpx

from net_trace.models import NetworkEvent, NetworkRequest
from net_trace.results import ResolvedAddress, TraceResult
from net_trace.trace import measure_tcp, measure_tls


def trace_url(url: str) -> TraceResult:
    parsed = urlparse(url)
    host = parsed.hostname

    if parsed.scheme not in {"http", "https"} or not host:
        raise ValueError("URL must include a hostname and use http:// or https://")

    try:
        port = parsed.port
    except ValueError as exc:
        raise ValueError(f"URL contains an invalid port: {exc}") from exc

    if port is None:
        port = 443 if parsed.scheme == "https" else 80

    trace = TraceResult(url=url)
    total_started = time.perf_counter()

    try:
        dns_started = time.perf_counter()

        address_results = socket.getaddrinfo(
            host,
            port,
            family=socket.AF_UNSPEC,
            type=socket.SOCK_STREAM,
        )

        dns_duration_ms = (time.perf_counter() - dns_started) * 1000

        addresses: list[ResolvedAddress] = []

        for family, _, _, _, sockaddr in address_results:
            if family not in {socket.AF_INET, socket.AF_INET6}:
                continue

            address = sockaddr[0]

            if not isinstance(address, str):
                continue

            resolved_address: ResolvedAddress = {
                "family": "IPv6" if family == socket.AF_INET6 else "IPv4",
                "address": address,
            }

            if resolved_address not in addresses:
                addresses.append(resolved_address)

        trace.resolved_addresses = addresses
        trace.dns_time_ms = dns_duration_ms

        trace.add_event(
            "DNS",
            f"{host} resolved to {len(addresses)} address(es): "
            + ", ".join(f"{item['family']} {item['address']}" for item in addresses),
            duration_ms=dns_duration_ms,
            success=bool(addresses),
        )

        if not addresses:
            raise OSError(f"No addresses resolved for {host}")

        selected_address = addresses[0]
        ip_address = selected_address["address"]
        address_family = selected_address["family"]

        trace.selected_address = ip_address
        trace.selected_address_family = address_family

        trace.add_event(
            "ADDRESS SELECTION",
            f"Using first resolver result: {address_family} {ip_address}",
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
        resolved_addresses=trace.resolved_addresses,
        selected_address=trace.selected_address,
        selected_address_family=trace.selected_address_family or "",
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
