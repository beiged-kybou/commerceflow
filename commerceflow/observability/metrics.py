"""Counters and timers that Prometheus collects from the API and the worker."""

from prometheus_client import Counter, Histogram

HTTP_REQUESTS = Counter(
    "commerceflow_http_requests_total", "HTTP requests served", ["method", "route", "status"]
)
HTTP_DURATION = Histogram(
    "commerceflow_http_request_seconds", "Time taken to serve a request", ["method", "route"]
)
EVENTS_PROCESSED = Counter(
    "commerceflow_events_processed_total", "Inbound events handled", ["provider", "result"]
)
