# src/glfm/plurals.py
#
# GLFM Project
# Copyright (c) 2026 Tuomas Lähteenmäki
#
# https://codeberg.org/lahtis/GLFM
# Licensed under the MIT License.
#
"""Choose the plural form of a number with the rules of CLDR.

The rules are in plural_rules.json, from glfm.tools.build_language_formats.
Their syntax is in https://unicode.org/reports/tr35/tr35-numbers.html
"""

import re
from decimal import Decimal

OTHER = "other"

# 12, 1.50 or the compact 1.2c6, which means 1.2 million
_NUMBER = re.compile(r"-?([0-9]+)(?:\.([0-9]+))?(?:[ce]([0-9]+))?", re.ASCII)
# For example "i % 100 != 12..14"
_RELATION = re.compile(
    r"([nivwftce])(?: % ([0-9]+))? (=|!=) ([0-9]+(?:(?:\.\.|,)[0-9]+)*)"
)


def _operands(number: int | str | Decimal) -> dict[str, Decimal]:
    """Return the properties of the number that the rules use."""
    if isinstance(number, (bool, float)):
        # 1.0 and 1.00 can have different forms, and a float cannot tell them.
        raise TypeError("Give a number with decimals as text, such as '1.50'")
    text = format(number, "f") if isinstance(number, Decimal) else str(number)
    match = _NUMBER.fullmatch(text)
    if not match:
        raise ValueError(f"Not a number: {number!r}")
    whole, fraction, exponent = match[1], match[2] or "", int(match[3] or 0)
    # 1.2c6 is 1200000
    moved = fraction[:exponent].ljust(exponent, "0")
    whole, fraction = whole + moved, fraction[exponent:]
    without_zeros = fraction.rstrip("0")
    return {
        "n": Decimal(f"{whole}.{fraction or 0}"),
        "i": Decimal(whole),
        "v": Decimal(len(fraction)),
        "w": Decimal(len(without_zeros)),
        "f": Decimal(fraction or 0),
        "t": Decimal(without_zeros or 0),
        "c": Decimal(exponent),
        "e": Decimal(exponent),
    }


def _is_true(relation: str, operands: dict[str, Decimal]) -> bool:
    match = _RELATION.fullmatch(relation.strip())
    if not match:
        raise ValueError(f"Unknown plural rule: {relation!r}")
    value = operands[match[1]]
    if match[2]:
        value %= int(match[2])
    found = False
    for item in match[4].split(","):
        first, _dots, last = item.partition("..")
        # A range has only whole numbers.
        if value == value.to_integral_value() and (
            int(first) <= value <= int(last or first)
        ):
            found = True
    return found == (match[3] == "=")


def choose_form(rules: dict[str, str], number: int | str | Decimal) -> str:
    """Return the plural form of the number, such as "one" or "few".

    The rules are the cardinal or the ordinal rules of a locale. Without
    rules, the result is an empty string. Give a number with decimals as text,
    because "1" and "1.0" can have different forms.
    """
    operands = _operands(number)
    if not rules:
        return ""
    for form, rule in rules.items():
        if form != OTHER and any(
            all(_is_true(part, operands) for part in condition.split(" and "))
            for condition in rule.split(" or ")
        ):
            return form
    return OTHER
