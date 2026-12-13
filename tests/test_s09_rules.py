import unittest
from decimal import Decimal
from s09.rules import RuleError, apply_command, discrepancy, evaluate_tank_rules, tank_balance

class S09RuleTests(unittest.TestCase):
    def test_balance_example_is_550_l(self):
        self.assertEqual(tank_balance(500, 100, 50), Decimal("550"))

    def test_negative_balance_is_rejected(self):
        with self.assertRaises(RuleError):
            tank_balance(500, 0, 501)

    def test_discrepancy_10_exceeds_5(self):
        result = discrepancy(100, 90, 5)
        self.assertEqual(result["difference_l"], Decimal("10"))
        self.assertTrue(result["alert"])

    def test_discrepancy_equal_to_threshold_is_not_alert(self):
        self.assertFalse(discrepancy(100, 95, 5)["alert"])

    def test_inlet_level_boundary_is_greater_or_equal_900(self):
        below = evaluate_tank_rules({"tank_level": 899.99})
        at = evaluate_tank_rules({"tank_level": 900})
        self.assertNotIn("INLET-01", below["actuators"])
        self.assertEqual(at["actuators"]["INLET-01"], "closed")

    def test_temperature_boundary_is_strictly_above_40(self):
        at = evaluate_tank_rules({"oil_temperature": 40})
        above = evaluate_tank_rules({"oil_temperature": 40.1})
        self.assertNotIn("COOL-01", at["actuators"])
        self.assertEqual(above["effects"]["oil_temperature"], Decimal("38.1"))

    def test_flow_boundary_is_strictly_below_20(self):
        at = evaluate_tank_rules({"flow_rate": 20})
        below = evaluate_tank_rules({"flow_rate": 19.9})
        self.assertNotIn("PUMP-01", at["actuators"])
        self.assertEqual(below["effects"]["flow_rate"], Decimal("20"))

    def test_pressure_boundary_is_strictly_above_300(self):
        at = evaluate_tank_rules({"pressure": 300})
        above = evaluate_tank_rules({"pressure": 300.1})
        self.assertNotIn("SAFETY-01", at["actuators"])
        self.assertEqual(above["effects"]["flow_rate"], Decimal("0"))

    def test_combined_safety_closes_both_valves_and_stops_flow(self):
        result = evaluate_tank_rules({"tank_level": 900, "pressure": 310})
        self.assertEqual(result["actuators"]["INLET-01"], "closed")
        self.assertEqual(result["actuators"]["SAFETY-01"], "closed")
        self.assertNotIn("PUMP-01", result["actuators"])
        self.assertNotIn("pump_high", result["status"])
        self.assertEqual(result["effects"]["flow_rate"], Decimal("0"))

    def test_all_four_commands_return_expected_state_and_effect(self):
        readings = {"tank_level":900,"oil_temperature":42,"flow_rate":15,"pressure":310}
        self.assertEqual(apply_command("close inlet", readings)["reported_state"], "closed")
        cool = apply_command("cool", readings)
        self.assertEqual(cool["reported_state"], "on")
        self.assertEqual(cool["readings"]["oil_temperature"], Decimal("40"))
        self.assertEqual(apply_command("increase pump speed", readings)["readings"]["flow_rate"], Decimal("20"))
        self.assertEqual(apply_command("close safety valve", readings)["readings"]["flow_rate"], Decimal("0"))

if __name__ == "__main__":
    unittest.main()
