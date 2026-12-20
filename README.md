# To-Do List API

A small Flask REST API for the ESOF401 deployment and observability project.

## Run locally

Python 3.12 is recommended. From this directory, run:

```sh
python -m pip install -r requirements.txt
python app.py
```

The application listens on port 5000. It stores tasks in memory, so restarting it clears the list.

## Run with Docker Compose

With Docker Desktop or Docker Engine and Compose installed, run:

```sh
docker compose up --build -d
docker compose ps
```

Open `http://localhost:5000/health` to check the application. The Docker health check calls this endpoint every ten seconds. Inspect application logs with `docker compose logs app`.

To stop the container, run `docker compose down`.

The image uses a slim Python 3.12 base and runs Flask through Gunicorn as a non-root user. Gunicorn uses one worker with four threads because tasks are stored in the process's memory.

## Monitoring

Docker Compose also starts Prometheus and Grafana:

- Application metrics: http://localhost:5000/metrics
- Prometheus target status: http://localhost:9090/targets
- Grafana dashboard: http://localhost:3000/d/esof401-todo-api

The Prometheus counter tracks requests by HTTP method, route and status. The histogram measures response times. The `/health` and `/metrics` endpoints are excluded from the request statistics so automatic checks and scrapes do not inflate user traffic.

Prometheus scrapes `app:5000/metrics` every five seconds and evaluates the `TodoApiDown` alert. Grafana provisions the Prometheus data source and the dashboard from files in this repository, displaying total requests, HTTP errors, average response time, request rates and latency over time. All three published ports bind to localhost. Grafana allows anonymous viewing for the local demonstration.

Generate a normal request with `curl http://localhost:5000/todos` and an error with `curl -X PATCH http://localhost:5000/todos/999`. To generate ongoing demo traffic for one minute, run `python generate_traffic.py --duration 60`. Wait for Prometheus to scrape the metrics before refreshing Grafana.

## CI pipeline

GitHub Actions runs the workflow in `.github/workflows/ci.yml` on updates to `main` and pull requests. The jobs compile the Python files, run automated tests and build and verify the Docker image in that order. The package job starts the application container and checks its health endpoint.

## Endpoints

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/health` | Check the application health |
| GET | `/metrics` | Expose Prometheus metrics |
| GET | `/todos` | List all tasks |
| POST | `/todos` | Create a task with a JSON `title` field |
| PATCH | `/todos/{id}` | Mark a task as completed |

For example, create a task by sending `{"title":"Study Docker"}` as the JSON body of a POST request to `/todos`.

## Automated tests

```sh
python -m unittest -v
```

The tests cover application health, task creation and completion, invalid input, missing tasks and request metrics.
