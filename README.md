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

## Endpoints

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/health` | Check the application health |
| GET | `/todos` | List all tasks |
| POST | `/todos` | Create a task with a JSON `title` field |
| PATCH | `/todos/{id}` | Mark a task as completed |

For example, create a task by sending `{"title":"Study Docker"}` as the JSON body of a POST request to `/todos`.

## Automated tests

```sh
python -m unittest -v
```

The tests cover application health, task creation and completion, invalid input, and missing tasks.
