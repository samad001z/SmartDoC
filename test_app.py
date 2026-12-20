import io
import os
import tempfile
import unittest
from pathlib import Path

from app import app, examples
from checks import reference


class Review(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        os.environ["INVOICE_DB"] = str(Path(temp.name) / "db")
        self.c = app.test_client()
        self.headers = {"X-Review": "1"}

    def sample(self, i):
        name = list(examples.values())[i - 1]["name"]
        return self.c.post("/read", headers=self.headers, data={"sample": name}).json

    def save(self, d, action="Approved"):
        return self.c.post(
            "/invoice/" + str(d["id"]),
            headers=self.headers,
            json={"fields": d["fields"], "action": action},
        )

    def test_cases(self):
        self.assertEqual(len(examples), 6)
        for i, expected in enumerate(
            [set(), set(), {"Invoice number"}, {"Total"}, {"AI"}, {"Dates", "Scan"}], 1
        ):
            d = self.sample(i)
            self.assertEqual(set(d["issues"]), expected)
            self.assertEqual(len(d["pages"]), 2 if i == 5 else 1)
            self.assertEqual(len(d["fields"]["items"]), 3)
            if expected:
                self.assertEqual(self.save(d).status_code, 409)

    def test_duplicate(self):
        self.assertEqual(reference("0042"), reference("INV-0042"))
        a, b = self.sample(1), self.sample(2)
        self.assertEqual(self.save(a).status_code, 200)
        self.assertEqual(self.save(b).status_code, 409)
        for i, pattern in [
            (1, "Identical"),
            (2, "Same supplier"),
            (6, "Possible duplicate"),
        ]:
            self.assertIn(pattern, self.sample(i)["issues"]["Match 1"])
        self.assertEqual(self.save(a, "Held").status_code, 409)

    def test_edit(self):
        a = self.sample(1)
        a["fields"]["vendor"] = "Unknown"
        a["fields"]["items"][1]["qty"] = "9"
        self.assertEqual(self.save(a).status_code, 409)
        saved = self.save(a, "Held").json
        self.assertEqual(set(saved["issues"]), {"Supplier", "Row 2"})
        self.assertEqual(saved["original"]["vendor"], "Alder & Co")

    def test_upload(self):
        def upload(data):
            return self.c.post(
                "/read",
                headers=self.headers,
                data={"file": (io.BytesIO(data), "invoice.pdf")},
            )

        self.assertEqual(upload(b"invalid").status_code, 400)
        self.assertEqual(
            upload(Path("samples/01-Alder.pdf").read_bytes()).json["status"], "Pending"
        )
        self.assertEqual(len(self.c.get("/history").json), 1)
        self.assertEqual(self.c.post("/read").status_code, 403)
