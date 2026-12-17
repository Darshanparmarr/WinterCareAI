"""Cold-Wave Radar engine (app/ai/coldwave.py): IMD's criteria applied to a city's forecast."""

from datetime import date, timedelta

import pytest

from app.ai.coldwave import COLD_WAVE, NORMAL, SEVERE, WATCH, Forecast, Night, assess, day, night_level, temp
from app.core.locations import get_city

START = date(2026, 12, 18)  # a Friday


def forecast(*lows, start=START, source="live"):
    return Forecast(source, tuple(Night(start + timedelta(days=i), low) for i, low in enumerate(lows)))


@pytest.mark.parametrize(
    ("low", "normal", "expected"),
    [
        (10.5, 20, NORMAL),  # plains: above 10 °C is never a cold wave, whatever the departure
        (8.0, 13, COLD_WAVE),  # departure -5.0
        (8.0, 14.4, SEVERE),  # departure -6.4 counts as severe
        (6.0, 7, NORMAL),  # 10 °C or less, but only 1 °C below normal and above 4 °C
        (4.0, 7, COLD_WAVE),  # actual minimum 4 °C or less
        (2.0, 7, SEVERE),  # actual minimum 2 °C or less
        (3.5, 9, COLD_WAVE),  # both criteria say cold wave
        (3.5, 10, SEVERE),  # departure -6.5: severe beats the actual-temperature cold wave
    ],
)
def test_plains_criteria(low, normal, expected):
    assert night_level(low, normal, hilly=False) == expected


@pytest.mark.parametrize(
    ("low", "normal", "expected"),
    [
        (0.5, -8, NORMAL),  # hills: above 0 °C is never a cold wave
        (-1.0, 2, NORMAL),  # 2 °C or less would be severe on the plains; hills use departures only
        (-4.5, 0, COLD_WAVE),
        (-6.4, 0, SEVERE),
        (-19.2, -14, COLD_WAVE),  # Leh: -5.2 below normal
    ],
)
def test_hill_criteria(low, normal, expected):
    assert night_level(low, normal, hilly=True) == expected


def test_hilly_is_1000_m_and_above():
    assert get_city("Dharamshala").hilly and get_city("Leh").hilly
    assert not get_city("Dehradun").hilly and not get_city("Delhi").hilly


def test_severe_cold_wave_needs_two_consecutive_severe_nights():
    delhi = get_city("Delhi")  # plains, typical January low 7 °C
    result = assess(delhi, forecast(8.2, 6.1, 3.6, 1.9, 1.6, 3.2, 5.8))
    assert result["level"] == SEVERE
    assert result["label"] == "Severe cold wave"
    assert result["spell"] == {"start": "2026-12-20", "end": "2026-12-23", "nights": 4, "low_c": 1.6}
    assert result["coldest"] == {"date": "2026-12-22", "low_c": 1.6, "departure_c": -5.4}
    assert [n["level"] for n in result["nights"]] == [NORMAL, NORMAL, COLD_WAVE, SEVERE, SEVERE, COLD_WAVE, NORMAL]
    assert result["summary"] == (
        "Severe cold wave expected Sun 20 Dec to Wed 23 Dec: lows down to 1.6 °C "
        "(5.4 °C below the typical January low). IMD criteria met on 4 nights in a row."
    )


def test_one_severe_night_inside_a_spell_makes_a_cold_wave():
    chandigarh = get_city("Chandigarh")
    result = assess(chandigarh, forecast(7.0, 5.2, 3.1, 2.4, 1.8, 4.4, 6.0))
    assert result["level"] == COLD_WAVE
    assert result["spell"]["nights"] == 3


def test_a_single_qualifying_night_is_only_a_watch():
    jaipur = get_city("Jaipur")
    result = assess(jaipur, forecast(9.5, 8.1, 6.0, 4.6, 3.9, 5.2, 7.4))
    assert result["level"] == WATCH
    assert result["spell"]["start"] == result["spell"]["end"] == "2026-12-22"
    assert result["summary"].startswith("Cold-wave conditions possible on Tue 22 Dec (one night): low of 3.9 °C")


def test_nights_must_be_consecutive_dates():
    delhi = get_city("Delhi")
    gap = Forecast("live", (Night(START, 1.0), Night(START + timedelta(days=2), 1.0)))
    assert assess(delhi, gap)["level"] == WATCH


def test_most_severe_spell_wins_and_order_does_not_matter():
    delhi = get_city("Delhi")
    nights = forecast(3.5, 3.8, 6.0, 1.5, 1.2, 6.0).nights
    result = assess(delhi, Forecast("live", tuple(reversed(nights))))
    assert result["level"] == SEVERE
    assert result["spell"]["start"] == "2026-12-21"


def test_mild_forecast_reports_the_coldest_night():
    gangtok = get_city("Gangtok")
    result = assess(gangtok, forecast(5.2, 4.8, 5.0, 4.6, 4.1, 4.4, 5.1))
    assert result["level"] == NORMAL and result["spell"] is None
    assert result["summary"] == "No cold wave in the 7-night forecast; the coldest night is Tue 22 Dec at 4.1 °C."


def test_without_a_forecast_the_typical_low_is_reported():
    result = assess(get_city("Leh"), None)
    assert result["source"] == "typical"
    assert result["level"] == NORMAL and result["label"] == "No forecast"
    assert result["nights"] == [] and result["coldest"] is None
    assert "−14 °C" in result["summary"]


def test_formatting_helpers():
    assert temp(-1.5) == "−1.5 °C" and temp(7.0) == "7 °C" and temp(2) == "2 °C"
    assert day(date(2026, 12, 17)) == "Thu 17 Dec"
