import unittest

from app import create_app


class TodoApiTests(unittest.TestCase):
    def setUp(self):
        self.client = create_app().test_client()

    def test_health(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), {"status": "healthy"})

    def test_create_list_and_complete_task(self):
        response = self.client.post("/todos", json={"title": "Study Docker"})
        self.assertEqual(response.status_code, 201)
        task = response.get_json()
        self.assertFalse(task["completed"])
        self.assertEqual(self.client.get("/todos").get_json(), [task])

        response = self.client.patch(f"/todos/{task['id']}")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.get_json()["completed"])

    def test_invalid_title(self):
        response = self.client.post("/todos", json={"title": " "})
        self.assertEqual(response.status_code, 400)

    def test_missing_task(self):
        response = self.client.patch("/todos/999")
        self.assertEqual(response.status_code, 404)

    def test_metrics_record_requests_and_errors(self):
        self.client.get("/todos")
        self.client.post("/todos", json={"title": ""})
        response = self.client.get("/metrics")
        self.assertEqual(response.status_code, 200)
        metrics = response.get_data(as_text=True)
        self.assertIn('http_requests_total{method="GET",route="/todos",status="200"} 1.0', metrics)
        self.assertIn('http_requests_total{method="POST",route="/todos",status="400"} 1.0', metrics)
        self.assertIn('http_request_duration_seconds_count{method="GET",route="/todos"} 1.0', metrics)


if __name__ == "__main__":
    unittest.main()
