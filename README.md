# To-Do List API

A small Flask REST API for the ESOF401 deployment and observability project.

## Run locally

Python 3.12 is recommended. From this directory, run:

```sh
python -m pip install -r requirements.txt
python app.py
```

The application listens on port 5000. It stores tasks in memory, so restarting it clears the list.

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
