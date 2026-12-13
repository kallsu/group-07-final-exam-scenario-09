import unittest
from datetime import datetime
from unittest.mock import patch

from s09.run_case import get_fixture, stamp


class S09RunCaseTests(unittest.TestCase):
    def test_fixture_is_stamped_with_the_active_run_and_utc_timestamp(self):
        with patch("s09.run_case.RUN_ID", "contract-run-01"):
            payload = stamp(get_fixture("S09-X20"))

        self.assertEqual(payload["event_id"], "s09-trace-01")
        self.assertEqual(payload["run_id"], "contract-run-01")
        self.assertEqual(payload["value"], 900)
        self.assertIsNotNone(datetime.fromisoformat(payload["timestamp"].replace("Z", "+00:00")).tzinfo)

    def test_unknown_fixture_id_is_reported(self):
        with self.assertRaisesRegex(KeyError, "Fixture missing-case not found"):
            get_fixture("missing-case")


if __name__ == "__main__":
    unittest.main()
