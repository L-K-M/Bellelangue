"""What the popup and the window offer after a failed translation."""


class SettingsError(ValueError):
    """Only the Settings dialog can fix this: provider, key, consent, pack or language."""


class ChoiceError(ValueError):
    """Another language or another text is needed. Retrying changes nothing."""


def action_of(error):
    """The button for a failed translation: "settings", "retry" or none."""
    if isinstance(error, SettingsError):
        return "settings"
    if isinstance(error, ChoiceError):
        return None
    return "retry"
