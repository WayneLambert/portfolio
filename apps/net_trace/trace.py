import socket
import ssl
import time

from net_trace.results import TraceResult


def measure_tcp(ip_address: str, port: int, trace: TraceResult):
    started = time.perf_counter()

    try:
        with socket.create_connection((ip_address, port), timeout=10.0):
            duration_ms = (time.perf_counter() - started) * 1000
            trace.tcp_time_ms = duration_ms
            trace.add_event(
                "TCP",
                f"Connected to {ip_address}:{port}",
                duration_ms=duration_ms,
                success=True,
            )

    except OSError as exc:
        duration_ms = (time.perf_counter() - started) * 1000
        trace.add_event(
            "TCP",
            f"Connection failed to {ip_address}:{port}: {exc}",
            duration_ms=duration_ms,
            success=False,
            error=str(exc),
        )


def measure_tls(ip_address: str, port: int, host: str, trace: TraceResult):
    started = time.perf_counter()

    try:
        context = ssl.create_default_context()

        with (
            socket.create_connection((ip_address, port), timeout=10.0) as raw_socket,
            context.wrap_socket(raw_socket, server_hostname=host) as tls_socket,
        ):
            duration_ms = (time.perf_counter() - started) * 1000
            trace.tls_time_ms = duration_ms
            trace.add_event(
                "TLS",
                f"TLS handshake completed using {tls_socket.version()}",
                duration_ms=duration_ms,
                success=True,
            )

    except (OSError, ssl.SSLError) as exc:
        duration_ms = (time.perf_counter() - started) * 1000
        trace.add_event(
            "TLS",
            f"TLS handshake failed: {exc}",
            duration_ms=duration_ms,
            success=False,
            error=str(exc),
        )
