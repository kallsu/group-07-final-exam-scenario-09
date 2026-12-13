import unittest

from s09.repository import S09Repository


class TelemetryStatusTests(unittest.TestCase):
    def test_low_flow_under_safety_pressure_does_not_request_pump_increase(self):
        event = {"metric": "flow_rate", "numeric_value": 0}

        self.assertEqual(S09Repository.telemetry_status(event, pressure_kpa=310), "safety_shutdown")

    def test_low_flow_without_safety_pressure_still_requests_pump_increase(self):
        event = {"metric": "flow_rate", "numeric_value": 15}

        self.assertEqual(S09Repository.telemetry_status(event), "pump_increase_required")


if __name__ == "__main__":
    unittest.main()
