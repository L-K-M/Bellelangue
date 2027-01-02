"""Translation and Tesseract codes with display names."""

CODES = (
    ("ar", "ara", "Arabic"),
    ("bg", "bul", "Bulgarian"),
    ("ca", "cat", "Catalan"),
    ("zh", "chi_sim", "Chinese"),
    ("cs", "ces", "Czech"),
    ("da", "dan", "Danish"),
    ("nl", "nld", "Dutch"),
    ("en", "eng", "English"),
    ("et", "est", "Estonian"),
    ("fi", "fin", "Finnish"),
    ("fr", "fra", "French"),
    ("de", "deu", "German"),
    ("el", "ell", "Greek"),
    ("he", "heb", "Hebrew"),
    ("hi", "hin", "Hindi"),
    ("hu", "hun", "Hungarian"),
    ("id", "ind", "Indonesian"),
    ("it", "ita", "Italian"),
    ("ja", "jpn", "Japanese"),
    ("ko", "kor", "Korean"),
    ("lv", "lav", "Latvian"),
    ("lt", "lit", "Lithuanian"),
    ("nb", "nor", "Norwegian"),
    ("pl", "pol", "Polish"),
    ("pt", "por", "Portuguese"),
    ("ro", "ron", "Romanian"),
    ("ru", "rus", "Russian"),
    ("sk", "slk", "Slovak"),
    ("sl", "slv", "Slovenian"),
    ("es", "spa", "Spanish"),
    ("sv", "swe", "Swedish"),
    ("th", "tha", "Thai"),
    ("tr", "tur", "Turkish"),
    ("uk", "ukr", "Ukrainian"),
    ("vi", "vie", "Vietnamese"),
)
LANGUAGES = {code: name for code, _, name in CODES}
OCR = {ocr: name for _, ocr, name in CODES}
SOURCES = {"auto": "Detect language", **LANGUAGES}
OFFLINE = {code: name for code, name in LANGUAGES.items() if code in {"en", "fr", "de", "it", "es"}}


def swap_direction(source, target, detected=""):
    """Return a reversible direction, or None when detection is unresolved."""
    original = detected if source == "auto" else source
    if original not in LANGUAGES or target not in LANGUAGES or original == target:
        return None
    return target, original
