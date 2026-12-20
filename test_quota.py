import io
import os
import unittest
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from api.review import app
from quota import reserve, LimitReached


@patch.dict(os.environ, NEBIUS_API_KEY="unit-test-only")
class QuotaTests(unittest.TestCase):
    def setUp(self):
        self.slots = set()
        self.clock = self.enterContext(patch("quota.datetime"))
        self.clock.now.return_value = datetime(2026, 12, 20, 12, tzinfo=timezone.utc)
        self.enterContext(
            patch(
                "vercel.blob.sync.query_blobs",
                side_effect=lambda prefix: [
                    SimpleNamespace(pathname=s) for s in self.slots
                ],
            )
        )
        self.enterContext(patch("vercel.blob.sync.put_blob", side_effect=self.claim))

    def claim(self, slot, body, **options):
        self.assertEqual(
            options,
            dict(access="private", allow_overwrite=False, add_random_suffix=False),
        )
        if slot in self.slots:
            raise RuntimeError("Already claimed")
        self.slots.add(slot)
        return SimpleNamespace(pathname=slot)

    def test_hourly_and_daily(self):
        for i in range(4):
            ip = f"192.0.2.{i}"
            for _ in range(5):
                reserve(ip)
            with self.assertRaises(LimitReached):
                reserve(ip)
        with self.assertRaisesRegex(LimitReached, "Daily"):
            reserve("192.0.2.45")
        self.clock.now.return_value = datetime(2026, 12, 21, tzinfo=timezone.utc)
        reserve(ip)
        self.assertNotIn(ip, str(self.slots))

    def test_lifetime(self):
        for i in range(60):
            self.clock.now.return_value = datetime(
                2026, 12, 20 + i // 20, tzinfo=timezone.utc
            )
            reserve(f"192.0.2.{i}")
        self.clock.now.return_value = datetime(2027, 1, 1, tzinfo=timezone.utc)
        with self.assertRaisesRegex(LimitReached, "budget"):
            reserve("192.0.2.88")

    def upload(self, data):
        response = app.test_client().post(
            "/api/review",
            data={"file": (io.BytesIO(data), "invoice.pdf")},
            headers={"X-Review": "1", "X-Vercel-Forwarded-For": "192.0.2.2"},
        )

        response.request.input_stream.close()
        return response

    @patch("api.review.extract")
    def test_upload_guards(self, extract):
        sample = Path("samples/01-Alder.pdf").read_bytes()
        replay = self.upload(sample)
        self.assertEqual(replay.status_code, 200)
        self.assertEqual(self.upload(b"bad").status_code, 400)
        self.assertEqual(self.upload(b"x" * (4 * 1024**2 + 1)).status_code, 413)
        self.assertFalse(self.slots)
        with patch(
            "vercel.blob.sync.put_blob", side_effect=RuntimeError("unavailable")
        ):
            self.assertEqual(self.upload(sample + b"\n").status_code, 503)
        extract.assert_not_called()
        extract.return_value = replay.json["original"]
        for _ in range(5):
            self.assertEqual(self.upload(sample + b"\n").status_code, 200)
        self.assertEqual(self.upload(sample + b"\n").status_code, 429)
        self.assertEqual(extract.call_count, 5)

    def test_stale_list_cannot_reuse_slots(self):
        reserve("192.0.2.1")
        with patch("vercel.blob.sync.query_blobs", return_value=[]):
            with self.assertRaisesRegex(RuntimeError, "Already claimed"):
                reserve("192.0.2.2")
