from ..services.privacy import redact_public_text


class RedactionAgent:
    def run(self, category: str, user_text: str) -> str:
        return redact_public_text(user_text, category)

