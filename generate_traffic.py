"""Generate successful and unsuccessful requests for the monitoring demo."""

import argparse
import json
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen


def send(base_url, method, path, expected_status, body=None):
    data = None if body is None else json.dumps(body).encode()
    request = Request(
        base_url + path, data=data, method=method,
        headers={"Content-Type": "application/json"},
    )
    try:
        with urlopen(request, timeout=5) as response:
            status = response.status
            result = json.load(response)
    except HTTPError as error:
        status = error.code
        result = json.load(error)

    if status != expected_status:
        raise RuntimeError(f"{method} {path}: expected {expected_status}, got {status}")
    print(f"{method} {path} -> {status}", flush=True)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:5000")
    parser.add_argument("--duration", type=int, default=60)
    args = parser.parse_args()
    if args.duration <= 0:
        parser.error("duration must be positive")

    deadline = time.monotonic() + args.duration
    cycle = 0
    while time.monotonic() < deadline:
        cycle += 1
        send(args.base_url, "GET", "/todos", 200)
        task = send(args.base_url, "POST", "/todos", 201, {"title": f"Demo task {cycle}"})
        send(args.base_url, "PATCH", f"/todos/{task['id']}", 200)
        if cycle % 3 == 0:
            send(args.base_url, "POST", "/todos", 400, {"title": ""})
            send(args.base_url, "PATCH", "/todos/999999", 404)
        time.sleep(1)


if __name__ == "__main__":
    main()
