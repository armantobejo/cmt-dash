"""Jinja template helpers — made available in every template context."""

# DESIGN.md badges: tinted `-subtle` background + matching text pair, never a
# solid fill or a light-only treatment. Each map holds the semantic variant;
# the helpers below assemble the Bootstrap/CoreUI class pair from it.
_ANOMALY_VARIANT = {
    "unbalanced": "warning",
    "orphan": "danger",
    "bad_date": "info",
    "bad_dk": "secondary",
}
_ROLE_VARIANT = {
    "superadmin": "danger",
    "admin": "warning",
    "management": "info",
    "staff": "secondary",
    "customer": "primary",
}


def badge_class(type_name: str) -> str:
    """Map an anomaly type to its `bg-*-subtle` badge background class."""
    return f"{_ANOMALY_VARIANT.get(type_name, 'secondary')}-subtle"


def badge_text_class(type_name: str) -> str:
    """Matching `text-*` foreground class for `badge_class`."""
    return f"text-{_ANOMALY_VARIANT.get(type_name, 'secondary')}"


def role_badge_class(role: str) -> str:
    """Map a user role to its `bg-*-subtle` badge background class."""
    return f"{_ROLE_VARIANT.get(role, 'secondary')}-subtle"


def role_text_class(role: str) -> str:
    """Matching `text-*` foreground class for `role_badge_class`."""
    return f"text-{_ROLE_VARIANT.get(role, 'secondary')}"


def anomaly_label(type_name: str) -> str:
    """Map an anomaly type to its translatable label key."""
    return {
        "unbalanced": "Unbalanced",
        "orphan": "Orphan",
        "bad_date": "Bad date",
        "bad_dk": "Bad DK flag",
    }.get(type_name, type_name)
