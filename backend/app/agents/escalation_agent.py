from ..services.risk import escalation_guidance


class EscalationAgent:
    def run(self, trigger_category: str) -> dict[str, str]:
        return escalation_guidance(trigger_category)

