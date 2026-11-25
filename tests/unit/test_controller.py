"""Unit tests: Orchestrator state machine and RevaluationScheduler."""
import pytest

pytestmark = pytest.mark.skip(reason="stub")


# Orchestrator
def test_starts_idle(): ...
def test_every_transition_in_table_allowed(): ...                 # SRS 3.1
def test_illegal_transition_raises(): ...                         # SRS 3.1
def test_bad_photo_stays_idle_and_returns_error(): ...            # FR-8, FR-9
def test_high_confidence_pauses_in_confirming(): ...              # FR-4
def test_low_confidence_pauses_in_clarifying(): ...               # FR-5
def test_answer_resumes_perceiving(): ...                         # FR-6
def test_two_failed_clarifications_go_to_error(): ...             # FR-7
def test_corrections_marked_user_provided(): ...                  # FR-11
def test_no_comps_pauses_in_no_data(): ...                        # FR-17 to FR-19
def test_manual_value_goes_to_deciding(): ...                     # FR-20
def test_llm_failure_goes_to_error_nothing_saved(): ...           # FR-32, FR-33
def test_save_only_from_done(): ...                               # FR-21
def test_cancel_from_each_waiting_stage(): ...
def test_every_transition_logged(): ...                           # FR-53, NFR-8
def test_listeners_notified(): ...

# RevaluationScheduler
def test_off_schedule_never_fires(): ...                          # FR-37
def test_restart_uses_new_interval(): ...                         # FR-37
def test_run_now_calls_revalue_all_in_background(): ...           # FR-27, NFR-3
def test_alerts_passed_to_callback(): ...                         # FR-28
