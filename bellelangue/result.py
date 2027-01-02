"""User-visible metadata derived only from the current translation."""

from .config import PROVIDERS
from .languages import LANGUAGES


def status(provider, automatic, state):
    """Return the detected source and engine label for one response."""
    detected = state.get("detected", "")
    if not automatic or not isinstance(detected, str) or detected not in LANGUAGES:
        detected = ""
    engine = PROVIDERS[provider][0]
    if detected:
        engine = f"{LANGUAGES[detected]} · {engine}"
    return detected, engine
