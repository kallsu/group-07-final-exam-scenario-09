
import copy
import unittest

from fixture_runner import (
    load_fixtures,
    find_fixture,
    validate_run_id,
    prepare_fixture
)


class TestFixtureRunner(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.fixtures = load_fixtures()
        cls.run_id = "g07-unit-test-001"

    def test_load_fixtures(self):
        self.assertEqual(len(self.fixtures), 18)

    def test_unknown_fixture(self):
        with self.assertRaises(ValueError):
            find_fixture(self.fixtures, "S09-X99")

    def test_valid_run_id(self):
        validate_run_id("g07-test_001")

    def test_invalid_run_id(self):
        invalid_ids = [
            "",
            "invalid/run",
            "invalid+run",
            "invalid#run",
            "invalid run",
            "a" * 65
        ]

        for run_id in invalid_ids:
            with self.subTest(run_id=run_id):
                with self.assertRaises(ValueError):
                    validate_run_id(run_id)

    def test_valid_telemetry(self):
        fixture = find_fixture(
            self.fixtures, "S09-X20"
        )

        result = prepare_fixture(
            fixture, self.run_id, "original"
        )

        payload = result["payload"]

        self.assertEqual(payload["device_id"], "TANK-01")
        self.assertEqual(payload["sensor_field"], "tank_level")
        self.assertEqual(payload["value"], 900)
        self.assertEqual(payload["unit"], "L")
        self.assertEqual(result["qos"], 1)

        self.assertEqual(
            result["topic"],
            f"128-354/s09/{self.run_id}/telemetry/TANK-01"
        )

        self.assertEqual(
            result["execution_status"], "NOT RUN"
        )

    def test_missing_value_variant(self):
        fixture = find_fixture(
            self.fixtures, "S09-X21"
        )

        result = prepare_fixture(
            fixture, self.run_id, "missing-value"
        )

        self.assertNotIn("value", result["payload"])

        self.assertTrue(
            result["payload"]["event_id"].endswith("-missing")
        )

    def test_invalid_value_variant(self):
        fixture = find_fixture(
            self.fixtures, "S09-X25"
        )

        result = prepare_fixture(
            fixture, self.run_id, "invalid-value"
        )

        self.assertEqual(
            result["payload"]["value"], "bad"
        )

        self.assertTrue(
            result["payload"]["event_id"].endswith("-invalid")
        )

    def test_original_fixture_preserved(self):
        fixture = find_fixture(
            self.fixtures, "S09-X25"
        )

        original = copy.deepcopy(fixture)

        prepare_fixture(
            fixture, self.run_id, "invalid-value"
        )

        self.assertEqual(fixture, original)
        self.assertEqual(fixture["payload"]["value"], 900)

    def test_event_id_scoping(self):
        fixture = find_fixture(
            self.fixtures, "S09-X20"
        )

        result = prepare_fixture(
            fixture, self.run_id, "original"
        )

        self.assertEqual(
            result["payload"]["run_id"],
            self.run_id
        )

        self.assertEqual(
            result["payload"]["event_id"],
            f"{self.run_id}-s09-trace-01"
        )

        self.assertEqual(
            result["original_event_id"],
            "s09-trace-01"
        )

    def test_fresh_event_id_scoping(self):
        fixture = find_fixture(
            self.fixtures, "S09-X24"
        )

        result = prepare_fixture(
            fixture, self.run_id, "original"
        )

        self.assertEqual(
            result["payload"]["fresh_event_id"],
            f"{self.run_id}-s09-failure-02-fresh"
        )

    def test_command_topic(self):
        fixture = find_fixture(
            self.fixtures, "S09-X22"
        )

        result = prepare_fixture(
            fixture, self.run_id, "original"
        )

        self.assertEqual(
            result["topic"],
            f"128-354/s09/{self.run_id}/command/TANK-01"
        )

        self.assertEqual(
            result["payload"]["command"],
            "close inlet"
        )

        self.assertEqual(
            result["payload"]["role"],
            "operator"
        )

    def test_incorrect_variant_selection(self):
        fixture = find_fixture(
            self.fixtures, "S09-X20"
        )

        for variant in ["missing-value", "invalid-value"]:
            with self.subTest(variant=variant):
                with self.assertRaises(ValueError):
                    prepare_fixture(
                        fixture, self.run_id, variant
                    )


    def test_maximum_run_id_length(self):
        validate_run_id("a" * 64)

    def test_excessive_run_id_length(self):
        with self.assertRaises(ValueError):
            validate_run_id("a" * 65)


    def test_maximum_event_id_length(self):
        fixture = copy.deepcopy(
            find_fixture(self.fixtures, "S09-X20")
        )

        fixture["payload"]["event_id"] = "a" * (
            128 - len(self.run_id) - 1
        )

        result = prepare_fixture(
            fixture, self.run_id, "original"
        )

        self.assertEqual(
            len(result["payload"]["event_id"]), 128
        )

    def test_excessive_event_id_length(self):
        fixture = copy.deepcopy(
            find_fixture(self.fixtures, "S09-X20")
        )

        fixture["payload"]["event_id"] = "a" * (
            129 - len(self.run_id) - 1
        )

        with self.assertRaises(ValueError):
            prepare_fixture(
                fixture, self.run_id, "original"
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)