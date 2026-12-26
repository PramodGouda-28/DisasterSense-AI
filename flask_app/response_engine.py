import math


def emergency_response_engine(
    damage_prediction,
    damage_probabilities,
    humanitarian_category
):
    """
    Assign emergency priority using damage and humanitarian predictions.
    """

    confidence_threshold = 0.60
    margin_threshold = 0.10

    classes = [
        "little_or_no_damage",
        "mild_damage",
        "severe_damage"
    ]

    valid_humanitarian_categories = {
        "affected_individuals",
        "infrastructure_and_utility_damage",
        "injured_or_dead_people",
        "not_humanitarian",
        "other_relevant_information",
        "rescue_volunteering_or_donation_effort"
    }

    # Validate damage prediction
    if not isinstance(damage_prediction, str) or damage_prediction not in classes:
        raise ValueError("Unknown damage prediction.")

    # Validate probability structure
    if not isinstance(damage_probabilities, dict):
        raise ValueError("Probabilities must be a dictionary.")

    if set(damage_probabilities.keys()) != set(classes):
        raise ValueError("Expected exactly the three damage classes.")

    # Validate probability values
    values = []

    for class_name in classes:
        value = damage_probabilities[class_name]

        if isinstance(value, bool):
            raise ValueError("Boolean probabilities are not allowed.")

        try:
            value = float(value)
        except (TypeError, ValueError):
            raise ValueError("Probabilities must be numeric.")

        if not math.isfinite(value):
            raise ValueError("Probabilities must be finite.")

        if not 0 <= value <= 1:
            raise ValueError("Probabilities must be between 0 and 1.")

        values.append(value)

    if not math.isclose(sum(values), 1.0, abs_tol=1e-5):
        raise ValueError("Probabilities must sum to 1.")

    # Check prediction consistency
    highest_index = values.index(max(values))
    expected_prediction = classes[highest_index]
    confidence = max(values)

    if damage_prediction != expected_prediction:
        return {
            "priority": "Needs Verification",
            "recommended_action": (
                "Request human review of inconsistent predictions."
            ),
            "reason": (
                "Predicted class does not match the highest probability."
            ),
            "confidence": round(float(confidence), 4)
        }

    # Calculate probability margin
    sorted_values = sorted(values, reverse=True)
    margin = sorted_values[0] - sorted_values[1]

    # Handle uncertain predictions
    if confidence < confidence_threshold or margin < margin_threshold:
        return {
            "priority": "Needs Verification",
            "recommended_action": (
                "Request human review and verify the reported "
                "damage before assigning an emergency priority."
            ),
            "reason": (
                "Prediction confidence or class separation is low."
            ),
            "confidence": round(float(confidence), 4)
        }

    # Handle unknown humanitarian categories safely
    warning = None

    if (
        not isinstance(humanitarian_category, str)
        or humanitarian_category not in valid_humanitarian_categories
    ):
        warning = (
            "Unknown humanitarian category. "
            "Treated as non-urgent."
        )
        humanitarian_category = "other_relevant_information"

    # Assign emergency priority
    if damage_prediction == "severe_damage":

        if humanitarian_category == "injured_or_dead_people":
            priority = "Immediate"
            action = (
                "Prioritize urgent field assessment and notify "
                "appropriate emergency response personnel."
            )
            reason = (
                "Severe damage with a predicted injured/dead "
                "people category. Urgent verification required."
            )

        else:
            priority = "High"
            action = (
                "Arrange urgent field assessment and evaluate "
                "the need for emergency assistance."
            )
            reason = "Severe damage detected."

    elif damage_prediction == "mild_damage":
        priority = "Medium"
        action = (
            "Monitor the affected area and arrange further "
            "damage assessment."
        )
        reason = "Mild damage detected."

    else:
        priority = "Low"
        action = (
            "Continue monitoring and review if new evidence "
            "of damage is reported."
        )
        reason = "Little or no damage detected."

    result = {
        "priority": priority,
        "recommended_action": action,
        "reason": reason,
        "confidence": round(float(confidence), 4)
    }

    if warning:
        result["warning"] = warning

    return result
