import unicodedata


def normalize_text(value: str) -> str:
    normalized = unicodedata.normalize("NFC", value)
    normalized = normalized.replace("\r\n", "\n").replace("\r", "\n")
    normalized = normalized.replace("\u00a0", " ").replace("\x00", "")
    lines = [line.rstrip() for line in normalized.split("\n")]
    return "\n".join(lines).strip()
