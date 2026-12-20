"""A small To-Do List API for the deployment project."""

import json
import logging
from datetime import datetime, timezone
from threading import Lock

from flask import Flask, jsonify, request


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

    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    app.logger.handlers = [handler]
    app.logger.setLevel(logging.INFO)
    app.logger.propagate = False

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
                app.logger.warning("Task %d was not found", task_id)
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
