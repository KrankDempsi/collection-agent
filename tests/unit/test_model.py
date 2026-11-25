"""Unit tests: Item, Inventory, Settings, PipelineState."""
import pytest

pytestmark = pytest.mark.skip(reason="stub")


# Item
def test_record_value_appends_history_with_source(): ...          # FR-21
def test_mark_stale_keeps_value_and_sets_stale(): ...             # FR-30
def test_latest_change_pct(): ...                                 # FR-28
def test_latest_change_pct_none_with_one_value(): ...             # FR-28
def test_item_round_trips_through_dict(): ...                     # FR-23

# Inventory
def test_add_get_remove(): ...                                    # FR-21, FR-25
def test_update_name_attributes_status(): ...                     # FR-24
def test_remove_deletes_photo(tmp_path): ...                      # NFR-14
def test_delete_all(): ...                                        # FR-26
def test_total_value_skips_unvalued(): ...                        # FR-22
def test_owned_filters_status(): ...                              # FR-27
def test_save_then_load(tmp_path): ...                            # FR-23

# Settings
def test_settings_defaults(): ...                                 # FR-37 to FR-39
def test_settings_save_then_load(tmp_path): ...                   # FR-40
def test_key_detection_never_returns_key(monkeypatch): ...        # FR-40, NFR-13

# PipelineState
def test_log_appends_timestamped_entry(): ...                     # FR-53
