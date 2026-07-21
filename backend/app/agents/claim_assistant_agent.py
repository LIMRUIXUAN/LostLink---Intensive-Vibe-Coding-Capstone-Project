def question_for_category(category: str) -> str:
    # Policy prompts describe a category of hidden evidence, never the answer.
    from ..services.taxonomy import resolve_category

    policy = resolve_category(category)
    return policy.proof_prompt if policy else "Describe one unique feature that is not visible in the public summary."
