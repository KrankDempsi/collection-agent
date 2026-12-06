"""View checks that don't need a screen: every recommendation has a label and colour."""
from model.item import Recommendation
from view.result_dialog import RECOMMENDATION_STYLE


def test_every_recommendation_has_a_style():
    assert set(RECOMMENDATION_STYLE) == set(Recommendation)


def test_styles_are_plain_words_and_distinct_colours():  # NFR-12
    labels = [label for label, _ in RECOMMENDATION_STYLE.values()]
    colours = [colour for _, colour in RECOMMENDATION_STYLE.values()]
    assert all(label.replace(" ", "").isalpha() for label in labels)
    assert len(set(colours)) == len(colours)
