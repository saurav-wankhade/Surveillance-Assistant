from typing import Any


_LOCATION_ANCHORS = {
    "main gate": (0.0, 0.0),
    "warehouse perimeter": (18.0, 8.0),
    "perimeter road": (24.0, -6.0),
    "property patrol": (10.0, 14.0),
}


def _location_for_description(description: str) -> str:
    text = description.casefold()

    if "gate" in text or "entrance" in text:
        return "main gate"
    if "warehouse" in text or "yard" in text:
        return "warehouse perimeter"
    if "road" in text or "street" in text or "sidewalk" in text:
        return "perimeter road"
    return "property patrol"


def build_simulated_telemetry(
    observations: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Create illustrative local-coordinate telemetry at analyzed moments."""

    ordered_observations = sorted(
        enumerate(observations),
        key=lambda item: (item[1]["timestamp_seconds"], item[0]),
    )
    samples = []

    for frame_number, (_, observation) in enumerate(
        ordered_observations,
        start=1,
    ):
        location = _location_for_description(observation["description"])
        x_m, y_m = _LOCATION_ANCHORS[location]

        samples.append(
            {
                "frame_number": frame_number,
                "timestamp_seconds": observation["timestamp_seconds"],
                "location": location,
                "x_m": x_m,
                "y_m": y_m,
                "altitude_m": 18.0 + ((frame_number - 1) % 3),
                "heading_deg": ((frame_number - 1) * 45) % 360,
            }
        )

    return samples


def derive_alert(event: dict[str, Any]) -> dict[str, str] | None:
    """Apply deterministic alert rules to one analyzed event."""

    concern_level = event["concern_level"]
    text = f'{event["category"]} {event["description"]}'.casefold()

    if concern_level == "high":
        return {
            "alert_type": "elevated_concern",
            "severity": "critical",
            "message": event["description"],
        }
    if concern_level == "moderate":
        return {
            "alert_type": "elevated_concern",
            "severity": "warning",
            "message": event["description"],
        }
    if "loiter" in text:
        return {
            "alert_type": "loitering",
            "severity": "warning",
            "message": event["description"],
        }
    if "tailgat" in text or "follows closely behind" in text:
        return {
            "alert_type": "vehicle_tailgating",
            "severity": "warning",
            "message": event["description"],
        }
    is_package_or_box = "package" in text or "box" in text
    is_left_unattended = any(
        phrase in text
        for phrase in ("unattended", "walks away", "left behind")
    )
    if is_package_or_box and is_left_unattended:
        return {
            "alert_type": "unattended_object",
            "severity": "warning",
            "message": event["description"],
        }
    if "gate" in text and ("interact" in text or "boundary" in text):
        return {
            "alert_type": "perimeter_interaction",
            "severity": "info",
            "message": event["description"],
        }

    return None
