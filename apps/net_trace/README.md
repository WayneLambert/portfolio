# Network Trace

`net_trace` is an educational diagnostics app in the Portfolio Django project. It runs an HTTP
request, records DNS, TCP, TLS, and HTTP observations, and can persist the result in the database.

## Run a trace

From the project root, run the command inside the Docker `web` service:

```bash
docker compose exec web python manage.py trace_url https://example.com
```

The command prints a Rich summary and event table, then saves a `NetworkRequest` row and its ordered
`NetworkEvent` rows. Use an `http://` or `https://` URL.

## What a trace records

The trace service:

1. Validates the URL scheme, hostname, and port.
2. Resolves the hostname with `socket.getaddrinfo()` for stream sockets, recording IPv4 and IPv6
   results and the resolver's first result.
3. Opens a diagnostic TCP connection to that first address and the URL's port.
4. For HTTPS, opens a separate diagnostic connection and attempts a verified TLS handshake using the
   hostname for SNI.
5. Makes a GET request with HTTPX, following redirects.
6. Records the response status, final URL, HTTP version, headers, decoded response-body size, and
   elapsed HTTPX call time.
7. Saves summary fields on `NetworkRequest` and ordered events on `NetworkEvent`.

The HTTP request is performed even if the diagnostic TCP or TLS probe fails, provided DNS resolution
succeeded. The HTTP client performs its own resolution and connection setup.

## Interpreting timings and addresses

DNS, TCP, TLS, and HTTPX timings are not phases of one shared connection:

- DNS is measured with Python's resolver call.
- TCP and TLS are diagnostic probes using sockets opened by the tracer.
- HTTPX independently resolves and connects for the actual HTTP request.
- `total_time_ms` covers the whole trace, including diagnostic probes and the HTTPX call.
- `http_time_ms` is the elapsed time around the HTTPX request call. It includes connection setup,
  redirects, and waiting for the response body; it is not only HTTP protocol processing time.

Consequently, stage timings should not be expected to sum to the total. The recorded
`selected_address` is the first resolver result used for the diagnostic probes; it is not evidence
that HTTPX connected to that address.

The response-body size is based on `response.content`, so it is the decoded body size after HTTPX
has read the full response. The current implementation reads the complete body into memory.

## Data model

- `NetworkRequest` stores one trace summary: submitted URL, method, response status, stage timings,
  final URL, HTTP version, response headers, decoded body size, resolver results, and the diagnostic
  probe address.
- `NetworkEvent` stores ordered observations with a stage, message, optional duration, outcome, and
  error detail.

`TraceResult` and `TraceEvent` in `results.py` are the in-memory data structures. `trace.py`
contains the TCP and TLS probe helpers. `services.py` coordinates resolution, probes, the HTTPX
request, and persistence. The `trace_url` management command handles CLI input and output.

## Scope and limitations

This is an application-level educational trace, not packet capture. It does not show individual DNS
packets, TCP flags or retransmissions, TLS handshake messages, or the exact socket used by HTTPX.
For packet-level inspection, use a tool such as `tcpdump` or Wireshark alongside this app.

The observed network path depends on where the command runs. Running it in Docker measures
resolution and connectivity from the container's network environment.
