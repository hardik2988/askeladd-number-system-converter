"""Deterministic conversion logic for binary, octal, decimal and hexadecimal."""

BASES = {
    "binary": 2,
    "octal": 8,
    "decimal": 10,
    "hexadecimal": 16,
    "hex": 16,
}

VALID_DIGITS = "0123456789ABCDEF"


class ConversionError(Exception):
    """Raised when a number is not valid in the given base."""


def is_valid_in_base(number_str: str, base: int) -> bool:
    number_str = number_str.strip().upper()
    if not number_str:
        return False
    allowed = VALID_DIGITS[:base]
    return all(character in allowed for character in number_str)


def to_decimal(number_str: str, base: int):
    number_str = number_str.strip().upper()
    if not is_valid_in_base(number_str, base):
        allowed = ", ".join(VALID_DIGITS[:base])
        raise ConversionError(
            f"“{number_str}” is not a valid base-{base} number. "
            f"Use only these digits: {allowed}."
        )

    total = 0
    terms = []
    power = len(number_str) - 1

    for character in number_str:
        digit_value = VALID_DIGITS.index(character)
        term = digit_value * (base**power)
        terms.append(f"{character} × {base}^{power} = {term}")
        total += term
        power -= 1

    steps = [
        f"Expand each digit using its base-{base} place value.",
        " + ".join(terms),
        f"Add the terms to get decimal {total}.",
    ]
    return total, steps


def from_decimal(value: int, base: int):
    if value == 0:
        return "0", ["Zero is represented as 0 in every supported base."]

    steps = [f"Repeatedly divide decimal {value} by {base} and record each remainder."]
    digits = []
    current = value

    while current > 0:
        remainder = current % base
        digit = VALID_DIGITS[remainder]
        steps.append(
            f"{current} ÷ {base} = {current // base}, remainder {remainder} ({digit})"
        )
        digits.append(digit)
        current //= base

    digits.reverse()
    result = "".join(digits)
    steps.append(f"Read the remainders from bottom to top: {result}.")
    return result, steps


def convert(number_str: str, from_base_name: str, to_base_name: str):
    from_base = BASES[from_base_name.lower()]
    to_base = BASES[to_base_name.lower()]
    decimal_value, steps_to_decimal = to_decimal(number_str, from_base)

    if to_base == 10:
        return str(decimal_value), steps_to_decimal, decimal_value

    result, steps_from_decimal = from_decimal(decimal_value, to_base)
    if from_base == 10:
        all_steps = steps_from_decimal
    else:
        all_steps = steps_to_decimal + [
            f"Use decimal {decimal_value} as the bridge to base {to_base}."
        ] + steps_from_decimal

    return result, all_steps, decimal_value


if __name__ == "__main__":
    tests = [
        ("101101", "binary", "decimal", "45"),
        ("255", "decimal", "binary", "11111111"),
        ("7A", "hexadecimal", "decimal", "122"),
        ("11011011", "binary", "hexadecimal", "DB"),
        ("777", "octal", "decimal", "511"),
    ]
    for number, source, target, expected in tests:
        actual, _, _ = convert(number, source, target)
        status = "PASS" if actual == expected else "FAIL"
        print(f"[{status}] {number} ({source}) -> {target}: {actual}")
