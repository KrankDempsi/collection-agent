"""Unit tests: Orchestrator state machine and RevaluationScheduler."""
import json
import os

import pytest

from controller.orchestrator import TRANSITIONS, Orchestrator, Stage
from model.item import Goal

DATA = os.path.join(os.path.dirname(__file__), "..", "data")
with open(os.path.join(DATA, "transitions.json")) as f:
    TRANSITION_DATA = json.load(f)

todo = pytest.mark.skip(reason="stub: needs agents (later steps)")


def make_orch() -> Orchestrator:
    """Orchestrator with no agents: enough to test the state machine itself."""
    return Orchestrator(perception=None, research=None, decision=None, tracker=None)


def put_in(orch: Orchestrator, stage: Stage) -> Orchestrator:
    """Jump straight to a stage for testing the move out of it."""
    orch.stage = stage
    return orch


# ---------- State machine (SRS 3.1) ----------

def test_starts_idle():
    assert make_orch().stage == Stage.IDLE


def test_table_matches_srs_exactly():
    """The code's transition table and the SRS's (in tests/data) must be identical."""
    in_code = {(a.value, b.value) for a, targets in TRANSITIONS.items() for b in targets}
    in_srs = {tuple(pair) for pair in TRANSITION_DATA["legal"]}
    assert in_code == in_srs


@pytest.mark.parametrize("old,new", TRANSITION_DATA["legal"], ids=lambda s: s)
def test_every_transition_in_table_allowed(old, new):
    orch = put_in(make_orch(), Stage(old))
    orch._transition(Stage(new))
    assert orch.stage == Stage(new)


@pytest.mark.parametrize("old,new", TRANSITION_DATA["illegal"], ids=lambda s: s)
def test_illegal_transition_raises(old, new):
    orch = put_in(make_orch(), Stage(old))
    with pytest.raises(ValueError):
        orch._transition(Stage(new))
    assert orch.stage == Stage(old)          # a refused move changes nothing


# ---------- start_scan / cancel / reset ----------

def test_start_scan_creates_state_and_starts_perceiving():  # FR-1
    orch = make_orch()
    assert orch.start_scan("jacket.jpg", "vintage_clothing", Goal.FLIP, asking_price=40.0) is None
    assert orch.stage == Stage.PERCEIVING
    s = orch.state
    assert (s.photo_path, s.domain, s.goal, s.asking_price) == ("jacket.jpg", "vintage_clothing", Goal.FLIP, 40.0)


def test_cannot_start_scan_twice():
    orch = make_orch()
    orch.start_scan("jacket.jpg", "vintage_clothing", Goal.COLLECT)
    with pytest.raises(ValueError):
        orch.start_scan("other.jpg", "plush", Goal.COLLECT)


@pytest.mark.parametrize("stage", [Stage.CLARIFYING, Stage.CONFIRMING, Stage.NO_DATA])
def test_cancel_from_each_waiting_stage(stage):
    orch = make_orch()
    orch.start_scan("jacket.jpg", "vintage_clothing", Goal.COLLECT)
    put_in(orch, stage)
    orch.cancel()
    assert orch.stage == Stage.IDLE and orch.state is None


def test_cancel_while_idle_does_nothing():
    orch = make_orch()
    orch.cancel()
    assert orch.stage == Stage.IDLE


def test_cancel_not_allowed_mid_work():
    orch = put_in(make_orch(), Stage.RESEARCHING)
    with pytest.raises(ValueError):
        orch.cancel()


@pytest.mark.parametrize("stage", [Stage.DONE, Stage.ERROR])
def test_reset_from_done_or_error(stage):
    orch = put_in(make_orch(), stage)
    orch.reset()
    assert orch.stage == Stage.IDLE


# ---------- Step log + listeners ----------

def test_every_transition_logged():  # FR-53, NFR-8
    orch = make_orch()
    orch.start_scan("jacket.jpg", "vintage_clothing", Goal.COLLECT)
    orch._transition(Stage.CONFIRMING)
    log = [(e.stage, e.agent, e.result) for e in orch.state.step_log]
    assert log == [("perceiving", "orchestrator", "idle -> perceiving"),
                   ("confirming", "orchestrator", "perceiving -> confirming")]


def test_listeners_notified():
    orch = make_orch()
    heard = []
    orch.add_listener(lambda stage, state: heard.append((stage, state is not None)))
    orch.start_scan("jacket.jpg", "vintage_clothing", Goal.COLLECT)
    assert heard == [(Stage.PERCEIVING, True)]


# ---------- Need agents: filled in by later steps ----------

@todo
def test_bad_photo_stays_idle_and_returns_error(): ...            # FR-8, FR-9 (step 8)
@todo
def test_high_confidence_pauses_in_confirming(): ...              # FR-4 (step 4, commit 2)
@todo
def test_low_confidence_pauses_in_clarifying(): ...               # FR-5 (step 7)
@todo
def test_answer_resumes_perceiving(): ...                         # FR-6 (step 7)
@todo
def test_two_failed_clarifications_go_to_error(): ...             # FR-7 (step 7)
@todo
def test_corrections_marked_user_provided(): ...                  # FR-11 (step 7)
@todo
def test_no_comps_pauses_in_no_data(): ...                        # FR-17 to FR-19 (step 8)
@todo
def test_manual_value_goes_to_deciding(): ...                     # FR-20 (step 8)
@todo
def test_llm_failure_goes_to_error_nothing_saved(): ...           # FR-32, FR-33 (step 8)
@todo
def test_save_only_from_done(): ...                               # FR-21 (step 6)


# ---------- RevaluationScheduler (step 12) ----------

@todo
def test_off_schedule_never_fires(): ...                          # FR-37
@todo
def test_restart_uses_new_interval(): ...                         # FR-37
@todo
def test_run_now_calls_revalue_all_in_background(): ...           # FR-27, NFR-3
@todo
def test_alerts_passed_to_callback(): ...                         # FR-28
