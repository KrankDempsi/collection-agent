"""Adapter contract tests: run against EVERY registered domain. FR-46"""
import pytest

from model.domains.registry import ADAPTER_CLASSES

pytestmark = pytest.mark.skip(reason="stub")

adapters = pytest.mark.parametrize("adapter_cls", ADAPTER_CLASSES, ids=lambda c: c.name)


@adapters
def test_has_name_display_name_and_attributes(adapter_cls): ...   # FR-45, FR-47

@adapters
def test_prompt_lists_every_attribute(adapter_cls): ...           # FR-47

@adapters
def test_prompt_includes_user_answer(adapter_cls): ...            # FR-6

@adapters
def test_build_query_uses_attributes(adapter_cls): ...            # FR-47

@adapters
def test_broaden_query_drops_a_field_then_returns_none(adapter_cls): ...  # FR-17

@adapters
def test_condition_score_between_0_and_1(adapter_cls): ...        # FR-3

@adapters
def test_authenticity_returns_list(adapter_cls): ...              # FR-52

@adapters
def test_has_comps_cache_file(adapter_cls): ...                   # FR-44


# Domain-specific rules
def test_vintage_tag_era_mismatch_flagged(): ...                  # FR-48, FR-52
def test_memorabilia_uncertified_autograph_flagged(): ...         # FR-49, FR-52
def test_plush_missing_tush_tag_flagged(): ...                    # FR-50, FR-52
def test_import_label_language_mismatch_flagged(): ...            # FR-51, FR-52
