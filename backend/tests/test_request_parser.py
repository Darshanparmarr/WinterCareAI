"""Bol ke bataiye: the Hindi / Hinglish / English request parser (app/ai/request_parser.py)."""

import pytest

from app.ai import ENGINE_VERSION
from app.ai.request_parser import normalise, parse_request

SHELTER_HINDI = "हमें दिल्ली के रैन बसेरे में 60 लोगों के लिए 40 कंबल और 20 जैकेट चाहिए। आज रात बहुत ठंड है, तुरंत ज़रूरत है।"


def items(result: dict) -> list[tuple]:
    return [(i["category"], i["quantity"]) for i in result["items"]]


def test_hindi_in_devanagari_fills_every_field():
    result = parse_request(SHELTER_HINDI)
    assert result["engine"] == ENGINE_VERSION
    assert (result["language"], result["language_label"]) == ("hi", "Hindi")
    assert items(result) == [("blanket", 40), ("jacket", 20)]
    assert [i["evidence"] for i in result["items"]] == ["40 कंबल", "20 जैकेट"]
    assert (result["people_affected"], result["people_evidence"]) == (60, ["60 लोगों"])
    assert (result["urgency"], result["urgency_evidence"]) == ("critical", "तुरंत")  # outranks "आज रात" (high)
    assert (result["city"], result["city_evidence"], result["place"]) == ("Delhi", "दिल्ली", "night shelter")
    assert result["title"] == "Blankets and jackets for 60 people at a night shelter"
    assert result["summary_en"] == (
        "Needs 40 blankets and 20 jackets for 60 people at a night shelter in Delhi. Urgency: critical (“तुरंत”)."
    )
    assert (result["status"], result["notes"]) == ("parsed", [])


def test_hinglish_adds_up_children_and_elderly_people():
    result = parse_request("Shelter mein 35 bachche aur 10 buzurg hain. 25 sweater aur 35 jodi moze chahiye, jaldi bhejiye")
    assert result["language"] == "hinglish"
    assert items(result) == [("sweater", 25), ("socks", 35)]
    assert result["items"][1]["evidence"] == "35 jodi moze"
    assert (result["people_affected"], result["people_evidence"]) == (45, ["35 bachche", "10 buzurg"])
    assert (result["urgency"], result["urgency_evidence"]) == ("high", "jaldi")


def test_english_uses_the_classifier_lexicon():
    result = parse_request("We need 30 blankets and 2 room heaters for 50 people at the old age home in Shimla, urgent")
    assert result["language"] == "en"
    assert items(result) == [("blanket", 30), ("heater", 2)]
    assert (result["people_affected"], result["urgency"], result["city"], result["place"]) == (50, "high", "Shimla", "old-age home")
    assert result["title"] == "Blankets and room heaters for 50 people at an old-age home"


def test_one_group_names_the_people_in_the_title():
    result = parse_request("बच्चों के अनाथालय में 35 बच्चे हैं, 25 स्वेटर चाहिए")
    assert (result["people_affected"], result["place"]) == (35, "children's home")
    assert result["title"] == "Sweaters for 35 children at a children's home"


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("do sau kambal", [("blanket", 200)]),  # 2 x 100
        ("डेढ़ सौ कंबल", [("blanket", 150)]),  # 1.5 x 100
        ("दो दर्जन मोज़े", [("socks", 24)]),  # 2 x 12
        ("twenty five jackets and a dozen caps", [("jacket", 25), ("woollen_cap", 12)]),
        ("ek sau bees razai", [("blanket", 120)]),
        ("४० कंबल", [("blanket", 40)]),  # Devanagari digits
        ("kambal 40, jacket 20", [("blanket", 40), ("jacket", 20)]),  # count after the noun
        ("blankets x 10", [("blanket", 10)]),
        ("40 garam ooni kambal", [("blanket", 40)]),  # adjectives between count and noun
        ("1,200 blankets", [("blanket", 1200)]),
    ],
)
def test_counts_in_digits_and_words(text, expected):
    assert items(parse_request(text)) == expected


def test_spelling_variants_are_one_word():
    assert normalise("रज़ाई पाँच ३") == "रजाई पांच 3"  # nukta, chandrabindu, Devanagari digit
    for spelling in ("मोज़े", "मोजे", "moze", "mauze", "jurab"):
        assert items(parse_request(f"10 {spelling}")) == [("socks", 10)], spelling
    for spelling in ("कंबल", "कम्बल", "रज़ाई", "रजाई", "razai", "kambalon", "quilts", "blankets"):
        assert items(parse_request(f"10 {spelling}")) == [("blanket", 10)], spelling
    for spelling in ("chalis", "chaalis", "chalees", "chaalees", "चालीस", "forty"):
        assert items(parse_request(f"{spelling} kambal")) == [("blanket", 40)], spelling


def test_the_shelter_request_in_roman_script():
    result = parse_request(
        "Hamein Dilli ke rain basere mein saath logon ke liye chaalees kambal aur bees jacket chahiye. "
        "Aaj raat bahut thand hai, turant zaroorat hai."
    )
    assert result["language"] == "hinglish"
    assert items(result) == [("blanket", 40), ("jacket", 20)]
    assert result["items"][0]["evidence"] == "chaalees kambal"
    assert (result["people_affected"], result["urgency"], result["city"], result["place"]) == (
        60, "critical", "Delhi", "night shelter"
    )
    assert result["status"] == "parsed"


def test_the_same_item_said_twice_is_added_up_and_quoted_as_written():
    result = parse_request("४० कंबल और ३० रज़ाई, श्रीनगर")
    assert items(result) == [("blanket", 70)]
    assert result["items"][0]["evidence"] == "४० कंबल; ३० रज़ाई"
    assert result["city"] == "Srinagar"


@pytest.mark.parametrize(
    ("text", "expected_items", "people"),
    [
        ("please do send blankets", [("blanket", None)], None),  # "do" is not 2 here
        ("bacchon ke saath kambal bhejiye", [("blanket", None)], None),  # "saath" means "with"
        ("do kambal chahiye", [("blanket", 2)], None),  # but "do kambal" is two blankets
        ("saath kambal chahiye", [("blanket", 60)], None),  # and "saath kambal" is sixty
        ("-5 degree mein 3 din se 40 log footpath par hain", [], 40),  # temperatures and days are not counts
        ("kuch kambal aur bahut log", [("blanket", None)], None),  # vague amounts stay empty
        ("kambal 40 log ke liye", [("blanket", None)], 40),  # the 40 belongs to the people
        ("5 saal ke 20 bachche", [], 20),  # "5 saal" is an age
    ],
)
def test_numbers_that_are_not_counts(text, expected_items, people):
    result = parse_request(text)
    assert items(result) == expected_items
    assert result["people_affected"] == people


def test_a_stated_total_is_not_added_to_the_groups_within_it():
    result = parse_request("60 log hain, jinme 20 bachche hain")
    assert result["people_affected"] == 60


def test_families_are_reported_but_not_turned_into_people():
    result = parse_request("40 parivaron ke liye razai chahiye, koi jaldi nahi")
    assert (result["families"], result["people_affected"]) == (40, None)
    assert (result["urgency"], result["urgency_evidence"]) == ("low", "koi jaldi nahi")  # not "jaldi" (high)
    assert result["title"] == "Blankets for 40 families"
    assert "40 families were mentioned. Enter how many people that is." in result["notes"]
    assert "No quantity was said for blankets. Fill in how many are needed." in result["notes"]
    assert result["status"] == "review"


@pytest.mark.parametrize(
    ("text", "urgency"),
    [
        ("कंबल तुरंत चाहिए", "critical"),
        ("emergency, blankets needed", "critical"),
        ("aaj raat tak kambal", "high"),
        ("bahut zaroori hai, kambal", "high"),
        ("kambal zaroori hain", "medium"),
        ("is hafte kambal", "medium"),
        ("jab bhi ho sake kambal bhejiye", "low"),
        ("kambal ki zaroorat hai", None),  # "zaroorat" (need) says nothing about urgency
    ],
)
def test_urgency_cues(text, urgency):
    assert parse_request(text)["urgency"] == urgency


def test_warm_clothes_in_general_are_not_guessed_into_items():
    result = parse_request("garam kapde chahiye 50 logon ke liye lucknow mein")
    assert (result["items"], result["status"], result["people_affected"], result["city"]) == ([], "unclear", 50, "Lucknow")
    assert result["title"] == "Winter items for 50 people"
    assert result["notes"][:2] == [
        "No winter items were recognised. Add the items yourself.",
        "“garam kapde” (warm clothes) is too general to send. Choose the items, such as jackets or sweaters.",
    ]


def test_more_than_one_city_is_flagged():
    result = parse_request("Delhi se Jaipur ke liye 20 kambal")
    assert result["city"] == "Delhi"
    assert result["notes"][0] == "More than one city was mentioned (Delhi and Jaipur); Delhi was chosen. Check the city."


def test_nothing_recognised():
    result = parse_request("hello, kya haal hai")
    assert (result["status"], result["items"], result["people_affected"], result["urgency"], result["city"]) == (
        "unclear", [], None, None, None,
    )
    assert result["title"] == "Winter items needed"


def test_titles_stay_within_the_form_limit():
    text = " ".join(f"{n} {item}" for n, item in zip(range(1, 11), (
        "blankets", "jackets", "sweaters", "thermals", "gloves", "socks", "caps", "scarves", "sleeping bags", "heaters",
    )))
    result = parse_request(text + " for 99999 people at a night shelter")
    assert len(result["items"]) == 10
    assert result["title"] == "Blankets, jackets and 8 more items for 99999 people at a night shelter"
    assert len(result["title"]) <= 120
