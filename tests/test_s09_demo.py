import unittest

from s09.demo import fixture_payload


class FixturePayloadTests(unittest.TestCase):
    def test_invalid_variants_preserve_identity(self):
        missing = fixture_payload("S09-X21", "demo-run", "missing")
        invalid = fixture_payload("S09-X25", "demo-run", "invalid")
        self.assertEqual(missing["event_id"], "s09-bad-01")
        self.assertNotIn("value", missing)
        self.assertEqual(invalid["value"], "not-a-number")
        self.assertEqual(invalid["run_id"], "demo-run")

    def test_inlet_attempt_is_explicit_and_scoped(self):
        attempt = fixture_payload("S09-X01", "demo-run", "attempt_increase")
        self.assertEqual(attempt["value"], 950)
        with self.assertRaises(ValueError):
            fixture_payload("S09-X02", "demo-run", "attempt_increase")
