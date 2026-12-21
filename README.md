# To-Do List API

A small Flask REST API for the ESOF401 deployment and observability project.

## Architecture

![System architecture showing GitHub Actions, the Docker Compose stack, Prometheus metrics, and log collection through Alloy and Loki](architecture.png)

GitHub Actions builds and tests the repository, packages a Docker image and verifies the application in its runner. The local demonstration starts all five services from the repository with Docker Compose. Prometheus scrapes the application, Alloy forwards its JSON log records to Loki, and Grafana reads both data sources.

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

Prometheus scrapes `app:5000/metrics` every five seconds and evaluates the `TodoApiDown` alert. Grafana provisions the Prometheus data source and the dashboard from files in this repository, displaying total requests, HTTP errors, average response time, request rates and latency over time. All published ports bind to localhost. Grafana allows anonymous access for the local demonstration.

Generate a normal request with `curl http://localhost:5000/todos` and an error with `curl -X PATCH http://localhost:5000/todos/999`. To generate ongoing demo traffic for one minute, run `python generate_traffic.py --duration 60`. Wait for Prometheus to scrape the metrics before refreshing Grafana.

### Test the availability alert

1. With the Compose services running, open http://localhost:9090/alerts and verify that `TodoApiDown` is inactive.
2. Run `docker compose stop app` to simulate an application outage. Prometheus continues to run and detects the failed scrape.
3. Refresh the alerts page. The rule enters `PENDING` and, after the failure persists for 30 seconds, enters `FIRING` with severity `critical`.
4. Run `docker compose start app` and verify that the API returns to a healthy state at http://localhost:5000/health. The alert returns to `INACTIVE` when Prometheus scrapes the application successfully and reevaluates the rule.

The controlled outage test on December 22, 2026 produced the following observations (local time, UTC+3):

| Time | Prometheus target | Alert state |
| --- | --- | --- |
| 00:30:55 | UP | INACTIVE |
| 00:31:07 | DOWN | PENDING |
| 00:31:38 | DOWN | FIRING |
| 00:32:08 | UP | INACTIVE |

The API health endpoint returned `healthy` after recovery. The application stores its tasks in memory, so stopping it clears the current task list.

## Logging with Loki

Docker Compose starts Loki and Grafana Alloy as well. The application writes structured JSON logs to its console and to `/var/log/todo/app.jsonl` when `APP_LOG_FILE` is configured. Alloy tails the file through a read-only shared volume, extracts the log level as a label and forwards the records to Loki. Loki stores logs in a local Docker volume using the TSDB index. Its readiness endpoint is http://localhost:3100/ready, and Alloy's status UI is at http://localhost:12345.

Open the provisioned log dashboard at http://localhost:3000/d/esof401-todo-logs and use the **Log level** and **Search logs** filters. Equivalent LogQL queries can be run through the Loki data source in Grafana Explore when signed in:

```logql
{job="todo-api"}
{job="todo-api", level="WARNING"}
{job="todo-api", level="ERROR"} |= "Task completion failed"
```

An empty title produces a warning (HTTP 400). Attempting to complete a missing task produces an application-level error log and an HTTP 404 response. The demo traffic script automatically generates normal requests and both kinds of failure.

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
