"""Only provider configuration and language preferences are persisted."""

import json
import os
import re
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path
from urllib.parse import urlsplit

from .errors import SettingsError
from .languages import LANGUAGES, OFFLINE, SOURCES

PATH = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "bellelangue/settings.json"
APP_ID = "ch.lkmc.Bellelangue"
UUID = "bellelangue@lkmc.ch"
PROVIDERS = {
    "offline": ("Offline language packs", "", "offline"),
    "deepl-free": ("DeepL API Free", "https://api-free.deepl.com/v2/translate", "deepl"),
    "deepl": ("DeepL API Pro", "https://api.deepl.com/v2/translate", "deepl"),
    "libre": ("LibreTranslate", "http://127.0.0.1:5000/translate", "libre"),
    "ollama": ("Ollama", "http://127.0.0.1:11434/api/chat", "ollama"),
    "llama": ("llama.cpp", "http://127.0.0.1:8080/v1/chat/completions", "chat"),
    "openai": ("OpenAI", "https://api.openai.com/v1/chat/completions", "chat"),
    "anthropic": ("Anthropic", "https://api.anthropic.com/v1/messages", "messages"),
    "venice": ("Venice", "https://api.venice.ai/api/v1/chat/completions", "chat"),
    "openrouter": ("OpenRouter", "https://openrouter.ai/api/v1/chat/completions", "chat"),
    "custom": ("OpenAI compatible", "", "chat"),
}
LOCAL = {"ollama", "llama"}
CONFIGURABLE = LOCAL | {"custom", "libre"}
CHAT = {"messages", "chat", "ollama"}


def valid_model_id(value):
    return (
        isinstance(value, str)
        and 0 < len(value) <= 180
        and value.isprintable()
        and value == value.strip()
    )


def ollama_cloud(value):
    return bool(re.search(r"[:-]cloud(?:$|:)", value, re.IGNORECASE))


@dataclass(frozen=True)
class Settings:
    provider: str = "offline"
    url: str = ""
    model: str = ""
    consent: str = ""
    use_key: bool = False
    source: str = "auto"
    target: str = "en"
    ocr: str = "eng"

    @property
    def protocol(self):
        return PROVIDERS[self.provider][2]

    @property
    def remote(self):
        return self.provider != "offline" and urlsplit(self.url).hostname not in ("127.0.0.1", "::1")

    @property
    def destination(self):
        return json.dumps([self.provider, self.url, self.model])

    def validate(self):
        if any(type(getattr(self, k)) is not type(v) for k, v in vars(Settings()).items()):
            raise SettingsError("Check the settings and try saving again.")
        if self.target not in LANGUAGES or self.source not in SOURCES:
            raise SettingsError("Choose a source and target language.")
        if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]*(?:\+[a-zA-Z0-9][a-zA-Z0-9_-]*)*", self.ocr):
            raise SettingsError("Choose at least one text recognition language.")
        if self.provider == "offline":
            if self.target not in OFFLINE or self.source not in {"auto", *OFFLINE}:
                raise SettingsError(
                    "Choose English, French, German, Italian or Spanish for offline translation."
                )
            if self.url or self.model or self.use_key:
                raise SettingsError("Offline translation needs only a language pack.")
            return self
        self.validate_endpoint()
        if self.protocol in CHAT and not valid_model_id(self.model):
            raise SettingsError("Enter the model ID from your provider.")
        if self.provider == "ollama" and ollama_cloud(self.model):
            raise SettingsError("Choose a locally installed Ollama model.")
        if self.remote and self.consent != self.destination:
            raise SettingsError("Allow sending text to this provider before continuing.")
        if self.provider not in CONFIGURABLE and not self.use_key:
            raise SettingsError("Enter the API key for this provider.")
        return self

    def validate_endpoint(self):
        """Model discovery can validate a destination before a model is selected."""
        if self.provider not in PROVIDERS or self.provider == "offline":
            raise SettingsError("Choose a provider first.")
        if self.provider not in CONFIGURABLE and self.url != PROVIDERS[self.provider][1]:
            raise SettingsError("Use the selected provider’s API address.")
        try:
            parsed = urlsplit(self.url)
            port = parsed.port
        except ValueError:
            raise SettingsError("Check the API address and port.") from None
        if (
            not parsed.hostname
            or parsed.scheme not in {"http", "https"}
            or port == 0
            or parsed.username is not None
            or parsed.query
            or parsed.fragment
            or not parsed.path.strip("/")
            or not re.fullmatch(r"[!-~]+", self.url)
            or "\\" in self.url
        ):
            raise SettingsError("Enter the complete API address without credentials or query parameters.")
        if self.provider in LOCAL and parsed.hostname not in {"127.0.0.1", "::1"}:
            raise SettingsError("For a local server, use 127.0.0.1 or [::1].")
        if self.remote and parsed.scheme != "https":
            raise SettingsError("Use HTTPS for external providers.")
        return parsed


def load():
    try:
        return Settings(**json.loads(PATH.read_text(encoding="utf-8"))).validate()
    except FileNotFoundError:
        return Settings()
    except (ValueError, TypeError, OSError, RecursionError):
        raise SettingsError(
            "Couldn’t read Bellelangue settings. Open Settings and save them again."
        ) from None


def save(settings):
    settings.validate()
    PATH.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=PATH.parent, mode="w", encoding="utf-8", delete=False) as file:
        try:
            json.dump(asdict(settings), file, indent=2)
            file.flush()
            os.replace(file.name, PATH)
        finally:
            Path(file.name).unlink(missing_ok=True)
