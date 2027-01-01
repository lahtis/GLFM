"""The plural form of a number. The rules are made up."""

from decimal import Decimal

import pytest

from glfm.plurals import choose_form


@pytest.mark.parametrize(
    ("rule", "right", "wrong"),
    [
        ("n = 1", [1, "1", "1.0", -1, Decimal("1.00")], [0, 2, "1.5", 11]),
        ("i = 1 and v = 0", [1], ["1.0", 2]),
        ("i = 0..1", [0, "1.7"], [2]),
        # A range does not have the numbers between the whole numbers.
        ("n = 2..4", [2, 3, 4, "3.0"], [1, 5, "2.5"]),
        ("n % 10 = 1,3..4", [1, 21, 33, 104], [2, 15, "1.5"]),
        ("i % 10 = 2 and i % 100 != 12", [2, 22, 112 + 10], [12, 112, 3]),
        ("n = 5 or n = 7 and v = 1", [5, "5.0", "7.0"], [7, 6]),
        ("v = 2 and f = 50", ["1.50"], ["1.5", "1.05", 50]),
        ("w = 1 and t = 5", ["1.50", "1.5"], ["1.05", 5]),
        # 1.2c6 is a compact number, 1.2 million.
        ("e = 6 and i = 1200000 and v = 0", ["1.2c6", "1.2e6"], [1200000]),
        ("n = 1000 and f = 0", ["1c3"], ["1.0001c3"]),
    ],
)
def test_rules(rule, right, wrong):
    rules = {"some": rule, "other": ""}
    assert {number: choose_form(rules, number) for number in right} == {
        number: "some" for number in right
    }
    assert {number: choose_form(rules, number) for number in wrong} == {
        number: "other" for number in wrong
    }


def test_languages_without_other_forms_or_without_rules():
    assert choose_form({"other": ""}, 1) == "other"
    assert choose_form({}, 1) == ""


@pytest.mark.parametrize("number", ["", "one", "1,5", "1.", ".5", "\u0661", "1 "])
def test_text_that_is_not_a_number(number):
    with pytest.raises(ValueError, match="Not a number"):
        choose_form({"other": ""}, number)


@pytest.mark.parametrize("number", [1.0, True])
def test_float_does_not_tell_the_decimals(number):
    with pytest.raises(TypeError, match="as text"):
        choose_form({"other": ""}, number)


@pytest.mark.parametrize("rule", ["x = 1", "n > 1", "n = a", ""])
def test_unknown_rule_is_an_error(rule):
    with pytest.raises(ValueError, match="Unknown plural rule"):
        choose_form({"one": rule, "other": ""}, 1)
