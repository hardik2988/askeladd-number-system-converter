"""Rule-based natural-language parser for number-system requests."""

import re


BASE_KEYWORDS = {
    "binary": "binary",
    "bin": "binary",
    "base 2": "binary",
    "base-2": "binary",
    "octal": "octal",
    "oct": "octal",
    "base 8": "octal",
    "base-8": "octal",
    "decimal": "decimal",
    "dec": "decimal",
    "base 10": "decimal",
    "base-10": "decimal",
    "hexadecimal": "hexadecimal",
    "hex": "hexadecimal",
    "base 16": "hexadecimal",
    "base-16": "hexadecimal",
}

_SORTED_KEYS = sorted(BASE_KEYWORDS, key=len, reverse=True)
_BASE_PATTERN = re.compile(
    r"\b(?:" + "|".join(re.escape(key) for key in _SORTED_KEYS) + r")\b"
)


def _find_bases_in_order(text: str) -> list[str]:
    seen = []
    for match in _BASE_PATTERN.finditer(text.lower()):
        base = BASE_KEYWORDS[match.group(0)]
        if not seen or seen[-1] != base:
            seen.append(base)
    return seen


def _find_number(text: str) -> str | None:
    prefixed = re.search(r"\b0([boxBOX])([0-9A-Fa-f]+)\b", text)
    if prefixed:
        return prefixed.group(2)
    match = re.search(r"\b(?=[0-9A-Fa-f]*\d)[0-9A-Fa-f]+\b", text)
    return match.group(0) if match else None


def parse_query(text: str) -> dict:
    text_clean = text.strip()
    lowered = text_clean.lower()
    result = {
        "intent": "unknown",
        "number": None,
        "from_base": None,
        "to_base": None,
        "reference": None,
        "raw_text": text_clean,
    }

    if any(
        phrase in lowered
        for phrase in (
            "explain",
            "why",
            "how did you",
            "show me the steps",
            "step by step",
            "working",
        )
    ):
        result["intent"] = "explain"
        return result

    bases = _find_bases_in_order(lowered)
    number = _find_number(text_clean)

    if any(phrase in lowered for phrase in ("valid", "is it correct", "is this a")):
        result.update(
            intent="validate",
            number=number,
            from_base=bases[0] if bases else None,
        )
        return result

    refers_to_previous = any(
        phrase in lowered
        for phrase in ("same number", "that number", "the result", "convert it", "now in")
    )
    if refers_to_previous and len(bases) == 1:
        result.update(intent="convert", to_base=bases[0], reference="last_result")
        return result

    if number and len(bases) >= 2:
        result.update(
            intent="convert",
            number=number,
            from_base=bases[0],
            to_base=bases[1],
        )
        return result

    if number and len(bases) == 1:
        upper_number = number.upper()
        if any(character in "ABCDEF" for character in upper_number):
            source = "hexadecimal"
        elif set(upper_number) <= {"0", "1"}:
            source = "binary"
        else:
            source = "decimal"
        result.update(
            intent="convert",
            number=number,
            from_base=source,
            to_base=bases[0],
        )
        return result

    return result
