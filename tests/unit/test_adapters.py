"""Adapter contract tests: run against EVERY registered domain (FR-46), plus the rules
each hobby is meant to apply (FR-48 to FR-52). Sample data: tests/data/adapter_samples.json."""
import os

import pytest

from model.agents.llm_client import DemoLLMClient
from model.domains.registry import ADAPTER_CLASSES, DomainRegistry
from tests.unit.conftest import load_data

SAMPLES = load_data("adapter_samples.json")
ROOT = os.path.join(os.path.dirname(__file__), "..", "..")
adapters = pytest.mark.parametrize("adapter_cls", ADAPTER_CLASSES, ids=lambda c: c.name)


# ---------- Contract: every adapter, same checks ----------

@adapters
def test_has_name_display_name_and_attributes(adapter_cls):  # FR-45, FR-47
    a = adapter_cls()
    assert a.name and a.display_name and a.attribute_keys
    assert a.name in SAMPLES, "every hobby needs sample data in tests/data/adapter_samples.json"


@adapters
def test_prompt_lists_every_attribute(adapter_cls):  # FR-47
    prompt = adapter_cls().identify_prompt()
    for key in adapter_cls.attribute_keys:
        assert f'"{key}"' in prompt
    assert "JSON" in prompt


@adapters
def test_prompt_includes_user_answer(adapter_cls):  # FR-6
    prompt = adapter_cls().identify_prompt("there's a red tab")
    assert "The owner adds: there's a red tab" in prompt          # exact phrase DemoLLMClient looks for
    assert "The owner adds" not in adapter_cls().identify_prompt()


@adapters
def test_prompt_names_only_its_own_hobby(adapter_cls):
    """The demo AI picks its answer by the hobby name in the prompt, so no prompt may name another hobby."""
    prompt = adapter_cls().identify_prompt().lower()
    for other in ADAPTER_CLASSES:
        named = other.name.replace("_", " ") in prompt
        assert named == (other is adapter_cls), f"{adapter_cls.name} prompt mentions {other.name}"


@adapters
def test_build_query_uses_attributes_main_identifier_first(adapter_cls):  # FR-47
    sample = SAMPLES[adapter_cls.name]
    query = adapter_cls().build_query(sample["clean"])
    assert query and next(iter(query)) == sample["main_identifier"]
    assert all(v for v in query.values())


@adapters
def test_broaden_query_drops_a_field_then_returns_none(adapter_cls):  # FR-17
    adapter = adapter_cls()
    query = adapter.build_query(SAMPLES[adapter_cls.name]["clean"])
    seen = 0
    while (broader := adapter.broaden_query(query)) is not None:
        assert len(broader) == len(query) - 1                     # exactly one field dropped
        assert next(iter(broader)) == next(iter(query))           # the main identifier is never dropped
        query, seen = broader, seen + 1
    assert seen >= 1


@adapters
def test_condition_score_between_0_and_1(adapter_cls):  # FR-3
    sample, adapter = SAMPLES[adapter_cls.name], adapter_cls()
    assert adapter.score_condition(sample["clean"]) == sample["expect_clean_condition"]
    assert adapter.score_condition(sample["flawed"]) == sample["expect_flawed_condition"]
    for attrs in (sample["clean"], sample["flawed"], sample["flagged"], {}):
        assert 0.0 <= adapter.score_condition(attrs) <= 1.0


@adapters
def test_authenticity_returns_list(adapter_cls):  # FR-52
    sample, adapter = SAMPLES[adapter_cls.name], adapter_cls()
    assert adapter.check_authenticity(sample["clean"]) == []
    assert adapter.check_authenticity({}) == []
    flags = adapter.check_authenticity(sample["flagged"])
    assert flags and all(isinstance(f, str) and f.endswith(".") for f in flags)
    assert not any("certif" in f.lower() and "is certified" in f.lower() for f in flags)   # never certifies


@adapters
def test_has_comps_cache_file(adapter_cls):  # FR-44
    assert os.path.exists(os.path.join(ROOT, "data", "comps", f"{adapter_cls.name}.json"))


def test_registry_lists_every_adapter_once():  # FR-45
    names = [a.name for a in DomainRegistry().all()]
    assert names == [c.name for c in ADAPTER_CLASSES] and len(set(names)) == len(names)


# ---------- Domain-specific rules ----------

def test_vintage_tag_era_mismatch_flagged():  # FR-48, FR-52
    from model.domains.vintage_clothing import VintageClothingAdapter
    flags = VintageClothingAdapter().check_authenticity({"era": "1960s", "tag_style": "made in china"})
    assert "1990" in flags[0] and "1960s" in flags[0]
    assert VintageClothingAdapter().check_authenticity({"era": "1990s", "tag_style": "big e"})   # stopped in 1971


def test_memorabilia_uncertified_autograph_flagged():  # FR-49, FR-52
    from model.domains.sports_memorabilia import SportsMemorabiliaAdapter
    a = SportsMemorabiliaAdapter()
    assert a.check_authenticity({"autograph": "signed"})
    assert a.check_authenticity({"autograph": "signed, JSA certified"}) == []
    assert a.check_authenticity({"autograph": "signed", "grade": "PSA/DNA 9"}) == []
    # Bug caught in step 9: a PSA *card grade* was being treated as autograph certification.
    assert a.check_authenticity({"autograph": "signed", "grade": "PSA 8"})
    assert a.build_query({"player": "Kobe Bryant", "autograph": "signed"})["autograph"] == "signed"


def test_plush_missing_tush_tag_flagged():  # FR-50, FR-52
    from model.domains.plush import PlushAdapter
    assert "tush tag" in PlushAdapter().check_authenticity({"tush_tag": "no"})[0]
    assert PlushAdapter().score_condition({"hang_tag": "no", "tush_tag": "no"}) == 0.6


def test_import_label_language_mismatch_flagged():  # FR-51, FR-52
    from model.domains.imported_collectibles import ImportedCollectiblesAdapter
    flags = ImportedCollectiblesAdapter().check_authenticity({"country_of_origin": "Japan", "label_language": "Chinese"})
    assert "Japanese" in flags[0]
    assert ImportedCollectiblesAdapter().check_authenticity({"country_of_origin": "Peru", "label_language": "Spanish"}) == []


def test_demo_ai_still_answers_per_hobby_with_real_prompts():
    """Real adapter prompts must still steer the demo AI to the right hobby."""
    llm = DemoLLMClient.from_file(os.path.join(ROOT, "data", "demo", "llm_replies.json"))
    for adapter in DomainRegistry().all():
        expected = llm.replies_by_domain[adapter.name]
        assert llm.complete(adapter.identify_prompt()) == (expected[0] if isinstance(expected, list) else expected)
        if isinstance(expected, list):
            assert llm.complete(adapter.identify_prompt("it's a Kokeshi doll")) == expected[1]
