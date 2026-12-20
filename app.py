"""A small To-Do List API for the deployment project."""

import json
import logging
import os
from datetime import datetime, timezone
from logging.handlers import RotatingFileHandler
from threading import Lock
from time import perf_counter

from flask import Flask, Response, g, jsonify, request
from prometheus_client import (
    CONTENT_TYPE_LATEST, CollectorRegistry, Counter, Histogram, generate_latest,
)


class JsonFormatter(logging.Formatter):
    def format(self, record):
        return json.dumps({
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "message": record.getMessage(),
        })


def create_app():
    app = Flask(__name__)
    todos = {}
    todos_lock = Lock()

    registry = CollectorRegistry()
    requests_total = Counter(
        "http_requests_total", "Number of API requests",
        ["method", "route", "status"], registry=registry,
    )
    request_duration = Histogram(
        "http_request_duration_seconds", "API request duration in seconds",
        ["method", "route"], registry=registry,
        buckets=(0.001, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5),
    )

    formatter = JsonFormatter()
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    handlers = [console_handler]

    log_file = os.environ.get("APP_LOG_FILE")
    if log_file:
        file_handler = RotatingFileHandler(log_file, maxBytes=5_000_000, backupCount=2, encoding="utf-8")
        file_handler.setFormatter(formatter)
        handlers.append(file_handler)

    app.logger.handlers = handlers
    app.logger.setLevel(logging.INFO)
    app.logger.propagate = False

    @app.before_request
    def start_request_timer():
        g.request_started_at = perf_counter()

    @app.after_request
    def record_request_metrics(response):
        # Health checks and metrics scrapes should not inflate API traffic.
        if request.path in ("/health", "/metrics"):
            return response

        route = request.url_rule.rule if request.url_rule else "unmatched"
        requests_total.labels(request.method, route, response.status_code).inc()
        request_duration.labels(request.method, route).observe(
            perf_counter() - g.request_started_at
        )
        return response

    @app.get("/metrics")
    def metrics():
        return Response(generate_latest(registry), content_type=CONTENT_TYPE_LATEST)

    @app.get("/health")
    def health():
        return jsonify(status="healthy")

    @app.get("/todos")
    def list_todos():
        with todos_lock:
            response = jsonify(list(todos.values()))
            app.logger.info("Listed %d tasks", len(todos))
        return response

    @app.post("/todos")
    def add_todo():
        data = request.get_json(silent=True)
        title = data.get("title") if isinstance(data, dict) else None
        if not isinstance(title, str) or not title.strip():
            app.logger.warning("Task creation rejected: missing title")
            return jsonify(error="A non-empty title is required"), 400

        with todos_lock:
            task_id = len(todos) + 1
            todo = {"id": task_id, "title": title.strip(), "completed": False}
            todos[task_id] = todo
            response = jsonify(todo)
        app.logger.info("Created task %d", task_id)
        return response, 201

    @app.patch("/todos/<int:task_id>")
    def complete_todo(task_id):
        with todos_lock:
            todo = todos.get(task_id)
            if todo is None:
                app.logger.error("Task completion failed: task %d was not found", task_id)
                return jsonify(error="Task not found"), 404

            todo["completed"] = True
            response = jsonify(todo)
        app.logger.info("Completed task %d", task_id)
        return response

    @app.errorhandler(500)
    def internal_error(error):
        app.logger.error("Unexpected error serving %s %s", request.method, request.path)
        return jsonify(error="Internal server error"), 500

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
