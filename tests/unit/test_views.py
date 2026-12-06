"""View checks that don't need a screen."""
from model.item import Item, Recommendation
from view.confirm_dialog import corrections_from
from view.result_dialog import RECOMMENDATION_STYLE


def jacket():
    return Item(item_id="j1", domain="vintage_clothing", name="Levi's jacket",
                attributes={"brand": "Levi's", "era": "1980s"})


def test_corrections_only_include_changed_fields():  # FR-10, FR-11
    assert corrections_from(jacket(), "Levi's jacket", {"brand": "Levi's", "era": "1980s"}) == {}
    assert corrections_from(jacket(), "Levi's 70505", {"brand": "Levi's", "era": "1970s "}) == \
        {"name": "Levi's 70505", "era": "1970s"}


def test_blank_name_is_not_a_correction():
    assert corrections_from(jacket(), "   ", {"brand": "Levi's", "era": "1980s"}) == {}


def test_every_recommendation_has_a_style():
    assert set(RECOMMENDATION_STYLE) == set(Recommendation)


def test_styles_are_plain_words_and_distinct_colours():  # NFR-12
    labels = [label for label, _ in RECOMMENDATION_STYLE.values()]
    colours = [colour for _, colour in RECOMMENDATION_STYLE.values()]
    assert all(label.replace(" ", "").isalpha() for label in labels)
    assert len(set(colours)) == len(colours)
