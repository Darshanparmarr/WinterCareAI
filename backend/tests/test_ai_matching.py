from datetime import UTC, datetime, timedelta

from app.ai.matching import Lot, Need, recommend
from app.models.enums import ItemCategory as C
from app.models.enums import ItemCondition as Q

SHELTER = (31.1048, 77.1734)  # Snowline Relief Collective, Shimla
T0 = datetime(2026, 12, 17, 9, 0, tzinfo=UTC)


def need(item_id=1, category=C.BLANKET, remaining=20, score=71.0, at=SHELTER, minutes=0, org="Snowline"):
    return Need(item_id, item_id, category, remaining, score, "high", at[0], at[1], org, T0 + timedelta(minutes=minutes))


def lot(item_id, category=C.BLANKET, condition=Q.GOOD, available=10, at=SHELTER, donation_id=None, city="Shimla"):
    return Lot(item_id, donation_id or item_id, category, condition, available, at[0], at[1], city)


def plan(results):
    return {r.need.request_item_id: [(p.donation_item_id, p.quantity) for p in r.proposals] for r in results}


def test_blueprint_worked_example_recommends_a_15_and_b_5():
    """Request: 20 blankets. A: 15 blankets (~4 km). B: 10 blankets (~9 km). C: 5 sweaters."""
    donation_a = lot(1, condition=Q.GOOD, available=15, at=(31.1408, 77.1734))
    donation_b = lot(2, condition=Q.LIKE_NEW, available=10, at=(31.1048, 77.2677))
    donation_c = lot(3, category=C.SWEATER, available=5, at=(31.0880, 77.1520))

    [result] = recommend([need()], [donation_a, donation_b, donation_c])

    assert [(p.donation_id, p.quantity, p.rank) for p in result.proposals] == [(1, 15, 1), (2, 5, 2)]
    assert result.unmet == 0
    first, second = result.proposals
    assert first.distance_km == 4.0 and second.distance_km == 9.0
    assert first.score > second.score
    assert {f["key"] for f in first.factors} == {"quantity", "proximity", "condition", "urgency"}
    assert first.explanation.startswith("Donation #1 is recommended because it can supply 15 of the 20 blankets")
    assert "4.0 km from Snowline" in first.explanation
    assert "The other 5 stay in stock" in second.explanation
    # Sweaters are never offered for a blanket request.
    assert all(p.donation_id != 3 for p in result.proposals)


def test_urgent_requests_get_scarce_stock_first_and_nothing_is_promised_twice():
    urgent = need(1, remaining=8, score=85.0)
    routine = need(2, remaining=8, score=40.0)
    stock = [lot(10, available=6), lot(11, available=4)]

    results = recommend([routine, urgent], stock)

    assert [r.need.request_item_id for r in results] == [1, 2]  # served in priority order
    allocated = plan(results)
    assert sum(q for _, q in allocated[1]) == 8
    assert sum(q for _, q in allocated[2]) == 2
    assert results[1].unmet == 6
    per_lot = {}
    for proposals in allocated.values():
        for lot_id, quantity in proposals:
            per_lot[lot_id] = per_lot.get(lot_id, 0) + quantity
    assert per_lot == {10: 6, 11: 4}  # never more than each lot holds
    # The routine request is told why the first lot is not offered to it.
    assert [(e["donation_item_id"], e["reason"]) for e in results[1].excluded] == [
        (10, "Its stock is already recommended for higher-priority requests.")
    ]


def test_never_recommends_more_than_needed():
    [result] = recommend([need(remaining=3)], [lot(1, available=50)])
    assert [(p.quantity, p.rank) for p in result.proposals] == [(3, 1)]
    assert "The other 47 stay in stock" in result.proposals[0].explanation


def test_condition_rules_exclude_used_thermal_wear_and_explain_why():
    leh = (34.1526, 77.5771)
    needs = [need(1, category=C.THERMAL_WEAR, remaining=30, at=leh)]
    stock = [
        lot(1, category=C.THERMAL_WEAR, condition=Q.NEW, available=25, at=leh, city="Leh"),
        lot(2, category=C.THERMAL_WEAR, condition=Q.GOOD, available=5, at=SHELTER),
    ]

    [result] = recommend(needs, stock)

    assert plan([result]) == {1: [(1, 25)]}
    assert result.unmet == 5
    assert result.excluded[0]["donation_item_id"] == 2
    assert "hygiene rule" in result.excluded[0]["reason"]


def test_fair_condition_lowers_the_score_but_is_allowed_for_blankets():
    [result] = recommend([need(remaining=10)], [lot(1, condition=Q.FAIR, available=10), lot(2, condition=Q.NEW, available=10)])
    assert [p.donation_item_id for p in result.proposals] == [2]


def test_closer_stock_wins_when_everything_else_is_equal():
    far = lot(1, available=10, at=(30.7333, 76.7794), city="Chandigarh")
    near = lot(2, available=10, at=SHELTER)
    [result] = recommend([need(remaining=10)], [far, near])
    assert [p.donation_item_id for p in result.proposals] == [2]


def test_rejected_pairs_are_not_proposed_again():
    [result] = recommend([need(remaining=10)], [lot(1, available=10), lot(2, available=10)], frozenset({(1, 1)}))
    assert [p.donation_item_id for p in result.proposals] == [2]
    assert result.excluded == [
        {"donation_id": 1, "donation_item_id": 1, "condition": "good", "available": 10, "reason": "An administrator rejected this match earlier."}
    ]


def test_scores_stay_within_0_and_100_and_runs_are_deterministic():
    needs = [need(i, remaining=7 * i, score=20.0 * i, minutes=i) for i in range(1, 5)]
    stock = [lot(10 + i, condition=list(Q)[i % 4], available=5 + i, at=(31.0 + i / 10, 77.0)) for i in range(6)]
    first, second = recommend(needs, stock), recommend(list(reversed(needs)), list(stock))
    assert plan(first) == plan(second)
    assert all(0 <= p.score <= 100 for r in first for p in r.proposals)
