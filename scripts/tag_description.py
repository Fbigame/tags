"""Source-only marker for tag descriptions awaiting human review."""

REVIEW_REQUIRED = "<REVIEW_REQUIRED>"

def needs_review(tag: object) -> bool:
    if not isinstance(tag, dict) or "description" not in tag:
        return False
    value = tag["description"]
    return value is None or (
        isinstance(value, str) and (not value.strip() or REVIEW_REQUIRED in value)
    )
