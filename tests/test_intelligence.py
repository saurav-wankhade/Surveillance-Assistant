import unittest

from src.intelligence import build_simulated_telemetry, derive_alert


class IntelligenceRulesTests(unittest.TestCase):
    def test_unattended_package_event_raises_warning(self):
        alert = derive_alert(
            {
                "category": "package drop-off",
                "description": (
                    "A person sets the box down by the gate and walks away."
                ),
                "concern_level": "low",
            }
        )

        self.assertEqual(alert["alert_type"], "unattended_object")
        self.assertEqual(alert["severity"], "warning")

    def test_ordinary_pedestrian_movement_does_not_raise_alert(self):
        alert = derive_alert(
            {
                "category": "pedestrian movement",
                "description": "A person walks along the sidewalk.",
                "concern_level": "none",
            }
        )

        self.assertIsNone(alert)

    def test_package_handoff_without_unattended_evidence_does_not_alert(self):
        alert = derive_alert(
            {
                "category": "package delivery",
                "description": "A courier hands a package to a resident.",
                "concern_level": "none",
            }
        )

        self.assertIsNone(alert)

    def test_telemetry_is_ordered_and_uses_local_zone_anchors(self):
        samples = build_simulated_telemetry(
            [
                {
                    "timestamp_seconds": 12,
                    "description": "A vehicle enters through the gate.",
                },
                {
                    "timestamp_seconds": 4,
                    "description": "A person walks along the street.",
                },
            ]
        )

        self.assertEqual(
            [sample["timestamp_seconds"] for sample in samples],
            [4, 12],
        )
        self.assertEqual(
            [sample["location"] for sample in samples],
            ["perimeter road", "main gate"],
        )
        self.assertEqual(
            [sample["frame_number"] for sample in samples],
            [1, 2],
        )


if __name__ == "__main__":
    unittest.main()
