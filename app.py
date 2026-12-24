import hashlib
import socket
import time
from flask import Flask, request, jsonify, Response, g
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest

app = Flask(__name__)
HOST = socket.gethostname()
MAX_MS = 2000

REQUESTS = Counter(
    "http_requests_total",
    "Total HTTP requests",
    ["method", "endpoint", "status"],
)

LATENCY = Histogram(
    "http_request_duration_seconds",
    "Request duration in seconds",
    ["endpoint"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10),
)

IN_FLIGHT = Gauge(
    "http_requests_in_flight",
    "Requests being handled right now",
)

@app.before_request
def start_timer():
    if request.path == "/metrics":
        return
    g.start = time.perf_counter()
    IN_FLIGHT.inc()

@app.after_request
def record_metrics(response):
    start = g.get("start")
    if start is not None:
        endpoint = request.url_rule.rule if request.url_rule else "unmatched"
        LATENCY.labels(endpoint).observe(time.perf_counter() - start)
        REQUESTS.labels(request.method, endpoint, str(response.status_code)).inc()
        IN_FLIGHT.dec()
    return response

@app.get("/health")
def health():
    return jsonify(status="ok", host=HOST)

@app.get("/load")
def load():
    try:
        ms = int(request.args.get("ms", 200))
    except ValueError:
        return jsonify(error="ms must be an integer"), 400
    ms = max(1, min(ms, MAX_MS))
    deadline = time.perf_counter() + ms / 1000
    digest = b"load"
    iterations = 0
    while time.perf_counter() < deadline:
        digest = hashlib.sha256(digest).digest()
        iterations += 1
    return jsonify(message="burned some CPU", ms=ms, iterations=iterations, host=HOST)

@app.get("/metrics")
def metrics():
    return Response(generate_latest(), mimetype=CONTENT_TYPE_LATEST)


if __name__ == "__main__":
    app.run(debug=True)