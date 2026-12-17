import pytest

from app.ai.classifier import classify_donation, parse_description


def parsed(text):
    items, damage, _overall = parse_description(text)
    return [(i.category.value, i.quantity, i.condition.value if i.condition else None) for i in items], damage


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        # The blueprint's example: a condition stated once applies to every item.
        ("I have 10 warm blankets and 5 woollen sweaters in good condition.", [("blanket", 10, "good"), ("sweater", 5, "good")]),
        ("10 double blankets, used only a few times.", [("blanket", 10, "like_new")]),
        ("25 thermal inner-wear sets, new with tags.", [("thermal_wear", 25, "new")]),
        ("6 winter jackets in kids' sizes and 12 pairs of woollen gloves, all brand new.", [("jacket", 6, "new"), ("gloves", 12, "new")]),
        ("2 oil-filled room heaters in working condition.", [("heater", 2, "good")]),
        ("5 hand-knitted woollen sweaters for adults.", [("sweater", 5, None)]),
        # Measurements are not counts; local terms and number words are understood.
        ("4 sleeping bags rated to -10 °C and 10 pairs of socks, unused.", [("sleeping_bag", 4, "new"), ("socks", 10, "new")]),
        ("Two dozen monkey caps and a razai", [("woollen_cap", 24, None), ("blanket", 1, None)]),
        ("twenty five gloves", [("gloves", 25, None)]),
        ("Blankets x 10", [("blanket", 10, None)]),
        # Each item keeps its own condition; nothing is guessed when conditions are mixed.
        ("2 new jackets and 3 old blankets", [("jacket", 2, "new"), ("blanket", 3, "fair")]),
        # A condition written after its item stays with that item, not the next one.
        ("12 woollen caps, brand new, and 3 blankets in good condition", [("woollen_cap", 12, "new"), ("blanket", 3, "good")]),
        ("10 blankets, good condition, and 5 sweaters, like new", [("blanket", 10, "good"), ("sweater", 5, "like_new")]),
        # Vague amounts are left unknown rather than invented.
        ("A few blankets for 5 years old kids", [("blanket", None, None)]),
        ("2 boxes of blankets", [("blanket", None, None)]),
    ],
)
def test_parses_items_quantities_and_conditions(text, expected):
    assert parsed(text)[0] == expected


def test_flags_possible_damage():
    items, damage = parsed("8 old blankets, some with tears.")
    assert items == [("blanket", 8, "fair")]
    assert damage == ["tears"]


def test_unrecognised_description_is_unclear():
    result = classify_donation("Some clothes for the needy")
    assert result["status"] == "unclear"
    assert result["confidence"] == 0
    assert result["items"] == []


def test_preview_without_lines_reports_what_was_understood():
    result = classify_donation("10 warm blankets and 5 woollen sweaters in good condition")
    assert result["status"] == "parsed"
    assert [i["category"] for i in result["items"]] == ["blanket", "sweater"]
    assert result["confidence"] > 0.9


def test_matching_lines_are_consistent():
    result = classify_donation("15 warm blankets, freshly washed and in good condition.", [("blanket", "good", 15)])
    assert result["status"] == "consistent"
    assert result["confidence"] >= 0.95
    assert [c["level"] for c in result["checks"]] == ["ok"]


def test_disagreements_are_reported_for_review():
    result = classify_donation(
        "6 jackets and 12 pairs of gloves, all brand new, plus 10 pairs of socks",
        [("jacket", "new", 6), ("gloves", "fair", 10)],
    )
    messages = [c["message"] for c in result["checks"] if c["level"] == "warning"]
    assert result["status"] == "review"
    assert "Gloves: the description says 12, but 10 are listed." in messages
    assert "Gloves: the description suggests new, but the form says fair." in messages
    assert any("also mentions socks (10)" in m for m in messages)
    assert result["confidence"] < 0.8


def test_listed_items_missing_from_description_are_flagged():
    result = classify_donation("15 blankets in good condition", [("blanket", "good", 15), ("heater", "good", 2)])
    assert result["status"] == "review"
    assert any("Room heaters (2) are listed but not mentioned" in c["message"] for c in result["checks"])
