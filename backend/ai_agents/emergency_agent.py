"""Emergency Agent: Analyses emergency reports and classifies priority."""

from __future__ import annotations

import sqlite3
from typing import Any

from .base import BaseAgent


class EmergencyAgent(BaseAgent):
    name = "Emergency Agent"
    role_title = "Triage & Priority Classifier"

    def classify_request(
        self,
        conn: sqlite3.Connection,
        emergency_type: str,
        people_affected: int,
        required_supplies: dict[str, int],
        description: str,
        weather_risk: str = "Moderate",
    ) -> tuple[str, str]:
        """Classify request into Low, Medium, High, or Critical with transparent reasoning."""
        score = 0
        factors: list[str] = []

        # 1. Headcount severity
        if people_affected >= 350:
            score += 4
            factors.append(f"large impacted population ({people_affected})")
        elif people_affected >= 150:
            score += 3
            factors.append(f"significant affected group ({people_affected})")
        elif people_affected >= 50:
            score += 2
            factors.append(f"moderate headcount ({people_affected})")
        else:
            score += 1
            factors.append(f"localized headcount ({people_affected})")

        # 2. Disaster type severity
        etype = emergency_type.lower()
        if any(k in etype for k in ("earthquake", "landslide", "tsunami", "dam")):
            score += 3
            factors.append(f"high-lethality {emergency_type} event")
        elif any(k in etype for k in ("flood", "cyclone", "storm", "fire")):
            score += 2
            factors.append(f"fast-escalating {emergency_type} incident")
        else:
            score += 1
            factors.append(f"{emergency_type} relief event")

        # 3. Medical & urgent keywords
        desc_l = description.lower()
        if any(k in desc_l for k in ("trapped", "collapsed", "critical", "cut off", "stranded", "breach", "urgent")):
            score += 2
            factors.append("urgent distress indicators in report")
        if required_supplies.get("Medicines", 0) > 0 or required_supplies.get("First-aid kits", 0) > 0:
            score += 1
            factors.append("medical supplies requested")

        # 4. Weather compound risk
        if weather_risk in ("High", "Severe"):
            score += 1
            factors.append(f"{weather_risk.lower()} regional weather risk")

        if score >= 8:
            priority = "Critical"
        elif score >= 6:
            priority = "High"
        elif score >= 4:
            priority = "Medium"
        else:
            priority = "Low"

        fallback_reason = (
            f"Auto-classified {priority} (score {score}/11) due to "
            + ", ".join(factors)
            + "."
        )
        prompt = (
            f"In 1 concise sentence, justify why a {emergency_type} emergency affecting {people_affected} people "
            f"with notes '{description}' and weather risk '{weather_risk}' is classified as {priority} priority."
        )
        reason, engine = self.generate_ai_summary(prompt, fallback_reason)
        full_reason = f"[{engine}] {reason}"

        self.update_state(
            conn,
            status="Active",
            current_task=f"Triaged {emergency_type} report as {priority} priority",
            metrics={"last_priority": priority, "score": score, "engine": engine},
        )
        self.log(
            conn,
            f"Emergency triage: {emergency_type} ({people_affected} people) classified as {priority}. {full_reason}",
            level="ALERT" if priority == "Critical" else "INFO",
        )
        return priority, full_reason
