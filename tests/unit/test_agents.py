"""Unit tests: the four agents, the LLM client and the comps cache. All offline (NFR-5)."""
import pytest

pytestmark = pytest.mark.skip(reason="stub")


# PerceptionAgent
def test_validate_photo_missing_file(): ...                       # FR-8
def test_validate_photo_wrong_extension(): ...                    # FR-8
def test_validate_photo_ok(tmp_path): ...                         # FR-8
def test_run_fills_item_from_llm_json(): ...                      # FR-2, FR-3
def test_needs_clarification_below_threshold(): ...               # FR-5
def test_rerun_includes_user_answer_in_prompt(): ...              # FR-6
def test_cannot_clarify_after_two(): ...                          # FR-7
def test_authenticity_flags_set(): ...                            # FR-52

# ResearchAgent
def test_estimate_is_median_adjusted_by_condition(): ...          # FR-12
def test_ignores_comps_older_than_90_days(): ...                  # FR-12
def test_records_comps_count_and_sources(): ...                   # FR-13
def test_broadens_query_once_when_no_match(): ...                 # FR-17
def test_no_comps_sets_no_data_reason_and_no_value(): ...         # FR-18
def test_failed_source_skipped_others_used(): ...                 # FR-41
def test_all_sources_down_uses_cache_marked_cached(): ...         # FR-42
def test_successful_lookup_updates_cache(): ...                   # FR-43
def test_fresh_cache_reused_within_24h(): ...                     # NFR-11

# DecisionAgent
def test_flip_buy_at_25_percent_margin(): ...                     # FR-14
def test_flip_pass_below_margin(): ...                            # FR-14
def test_collect_buy_pass_hold(): ...                             # FR-15
def test_no_value_gives_insufficient_data(): ...                  # FR-19
def test_reasons_include_all_factors(): ...                       # FR-16
def test_suggest_sell_after_rise_for_flip(): ...                  # FR-29
def test_suggest_hold_otherwise(): ...                            # FR-29

# PortfolioTrackerAgent
def test_run_saves_item_as_owned(): ...                           # FR-21
def test_revalue_all_adds_history(): ...                          # FR-27
def test_revalue_all_alerts_past_threshold(): ...                 # FR-28
def test_revalue_failure_marks_stale(): ...                       # FR-30

# LLM client
def test_mock_client_retry_then_success(): ...                    # FR-31
def test_mock_client_raises_after_retry(): ...                    # FR-32
