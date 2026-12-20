import unittest
from unittest.mock import patch

from api.review import app


class Preview(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        self.names = self.client.get("/api/review").json

    def review(self, name, **kwargs):
        return self.client.post("/api/review", json={"name": name, **kwargs})

    @patch("reader.urllib.request.urlopen", side_effect=AssertionError("Live request"))
    def test_samples_only(self, _):
        self.assertEqual(len(self.names), 6)
        for name in self.names:
            self.assertEqual(self.review(name).status_code, 200)
        self.assertEqual(self.review("../app.py").status_code, 400)
        self.assertEqual(self.client.post("/read").status_code, 404)

    def test_isolated_history(self):
        original, resend = self.names[:2]
        fields = self.review(original).json["fields"]
        history = [
            {
                "id": 1,
                "digest": self.review(original).json["digest"],
                "name": original,
                "fields": fields,
                "status": "Approved",
            }
        ]
        blocked = self.review(resend, history=history, action="Approved")
        self.assertEqual(blocked.status_code, 409)
        self.assertEqual(self.review(resend).json["issues"], {})
        fields["items"][0]["qty"] = "5"
        edited = self.review(original, fields=fields, action="check")
        self.assertIn("Row 1", edited.json["issues"])
