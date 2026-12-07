"""Unit tests: Orchestrator state machine and RevaluationScheduler."""
import json
import os

import pytest

from controller.orchestrator import TRANSITIONS, Orchestrator, Stage
from model.inventory import Inventory
from model.item import Goal, Item, ItemStatus, Recommendation, ValueSource
from model.market.mock_source import MockMarketSource
from tests.unit.conftest import load_data

DATA = os.path.join(os.path.dirname(__file__), "..", "data")
with open(os.path.join(DATA, "transitions.json")) as f:
    TRANSITION_DATA = json.load(f)
REPLIES = load_data("mock_llm_replies.json")       # [0] confident jacket, [1] unsure jacket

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

def test_start_scan_creates_state(photo, build_pipeline):  # FR-1
    orch = build_pipeline(REPLIES[:1])
    assert orch.start_scan(photo, "vintage_clothing", Goal.FLIP, asking_price=40.0) is None
    s = orch.state
    assert (s.photo_path, s.domain, s.goal, s.asking_price) == (photo, "vintage_clothing", Goal.FLIP, 40.0)


def test_cannot_start_scan_twice(photo, build_pipeline):
    orch = build_pipeline(REPLIES[:1])
    orch.start_scan(photo, "vintage_clothing", Goal.COLLECT)
    with pytest.raises(ValueError):
        orch.start_scan(photo, "plush", Goal.COLLECT)


@pytest.mark.parametrize("stage", [Stage.CLARIFYING, Stage.CONFIRMING, Stage.NO_DATA])
def test_cancel_from_each_waiting_stage(stage, photo, build_pipeline):
    orch = build_pipeline(REPLIES[:1])
    orch.start_scan(photo, "vintage_clothing", Goal.COLLECT)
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

def test_every_transition_logged(photo, build_pipeline):  # FR-53, NFR-8
    orch = build_pipeline(REPLIES[:1])
    orch.start_scan(photo, "vintage_clothing", Goal.COLLECT)
    moves = [(e.stage, e.result) for e in orch.state.step_log if e.agent == "orchestrator"]
    assert moves == [("perceiving", "idle -> perceiving"), ("confirming", "perceiving -> confirming")]
    assert any(e.agent == "perception" for e in orch.state.step_log)   # agents log their own work too


def test_listeners_notified(photo, build_pipeline):
    orch = build_pipeline(REPLIES[:1])
    heard = []
    orch.add_listener(lambda stage, state: heard.append(stage))
    orch.start_scan(photo, "vintage_clothing", Goal.COLLECT)
    assert heard == [Stage.PERCEIVING, Stage.CONFIRMING]


# ---------- Running the agents ----------

def test_bad_photo_stays_idle_and_returns_error(tmp_path, build_pipeline):  # FR-8, FR-9
    orch = build_pipeline(REPLIES[:1])
    error = orch.start_scan(str(tmp_path / "missing.jpg"), "vintage_clothing", Goal.COLLECT)
    assert error and orch.stage == Stage.IDLE and orch.state is None
    assert orch.perception.llm.calls == []                       # the AI was never called


def test_high_confidence_pauses_in_confirming(photo, build_pipeline):  # FR-4
    orch = build_pipeline(REPLIES[:1])
    orch.start_scan(photo, "vintage_clothing", Goal.COLLECT)
    assert orch.stage == Stage.CONFIRMING and orch.state.item.confidence == 0.85


def test_low_confidence_pauses_in_clarifying(photo, build_pipeline):  # FR-5
    orch = build_pipeline(REPLIES[1:])
    orch.start_scan(photo, "vintage_clothing", Goal.COLLECT)
    assert orch.stage == Stage.CLARIFYING and orch.state.clarification_question


def test_confirm_runs_research_through_to_done(photo, build_pipeline):  # FR-12, FR-13
    orch = build_pipeline(REPLIES[:1])
    orch.start_scan(photo, "vintage_clothing", Goal.FLIP, asking_price=40.0)
    orch.confirm_identification()
    item = orch.state.item
    assert orch.stage == Stage.DONE
    assert item.estimated_value == 95.0 and item.comps_count == 3


def test_corrections_marked_user_provided(photo, build_pipeline):  # FR-10, FR-11
    orch = build_pipeline(REPLIES[:1])
    orch.start_scan(photo, "vintage_clothing", Goal.COLLECT)
    orch.confirm_identification({"name": "Levi's 70505 jacket", "era": "1970s"})
    item = orch.state.item
    assert item.name == "Levi's 70505 jacket" and item.attributes["era"] == "1970s"
    assert item.user_provided_fields == {"name", "era"}


def test_no_comps_pauses_in_no_data(photo, build_pipeline):  # FR-17 to FR-18
    orch = build_pipeline(REPLIES[:1], sources=[MockMarketSource([])])
    orch.start_scan(photo, "vintage_clothing", Goal.COLLECT)
    orch.confirm_identification()
    assert orch.stage == Stage.NO_DATA and orch.state.no_data_reason
    assert orch.state.item.estimated_value is None


def test_llm_failure_goes_to_error_nothing_saved(photo, build_pipeline):  # FR-32, FR-33
    orch = build_pipeline(REPLIES[:1], llm_fail_times=1)
    orch.start_scan(photo, "vintage_clothing", Goal.COLLECT)
    assert orch.stage == Stage.ERROR and orch.state.item is None
    assert "AI service" in orch.state.error and "LLMError" not in orch.state.error   # plain language (NFR-12)


@pytest.mark.parametrize("case", load_data("ai_error_messages.json")["cases"], ids=lambda c: c["expect"])
def test_ai_errors_explain_how_to_fix_them(case):  # NFR-12
    message = Orchestrator.friendly_ai_error(Exception(case["raw"]))
    assert case["expect"] in message
    assert "401" not in message and "x-api-key" not in message          # no raw codes shown


def test_unreadable_ai_reply_goes_to_error(photo, build_pipeline):
    orch = build_pipeline(["not json at all"])
    orch.start_scan(photo, "vintage_clothing", Goal.COLLECT)
    assert orch.stage == Stage.ERROR and "couldn't be read" in orch.state.error


# ---------- Editing and deleting the portfolio (UC-8) ----------

@pytest.fixture
def stocked(build_pipeline, tmp_path):
    """A pipeline whose inventory holds the 3 items from tests/data/saved_items.json, with a stored photo for one."""
    orch = build_pipeline(REPLIES[:1])
    inv = orch.tracker.inventory
    os.makedirs(inv.photo_dir, exist_ok=True)
    for data in load_data("saved_items.json"):
        item = Item.from_dict(data)
        if item.item_id == "jkt01":
            item.photo_path = os.path.join(inv.photo_dir, "jkt01.jpg")
            open(item.photo_path, "wb").write(b"\xff\xd8\xff")
        inv.add(item)
    inv.save()
    return orch


def reload(orch):
    fresh = Inventory(orch.tracker.inventory.path, orch.tracker.inventory.photo_dir)
    fresh.load()
    return fresh


def test_update_item_changes_and_persists(stocked):  # FR-24
    stocked.update_item("bear1", name="Princess Diana bear", attributes={"maker": "Ty"}, status=ItemStatus.OWNED)
    item = reload(stocked).get("bear1")
    assert (item.name, item.attributes, item.status) == ("Princess Diana bear", {"maker": "Ty"}, ItemStatus.OWNED)


def test_update_refuses_fields_that_are_not_editable(stocked):  # FR-24
    with pytest.raises(ValueError):
        stocked.update_item("jkt01", estimated_value=1_000_000)
    assert reload(stocked).get("jkt01").estimated_value == 90.25


def test_delete_item_removes_it_and_its_photo(stocked):  # FR-25, NFR-14
    photo = stocked.tracker.inventory.get("jkt01").photo_path
    stocked.delete_item("jkt01")
    assert not os.path.exists(photo)
    assert [i.item_id for i in reload(stocked).all()] == ["kobe1", "bear1"]


def test_delete_unknown_item_raises(stocked):
    with pytest.raises(KeyError):
        stocked.delete_item("nope")


def test_delete_all_items_empties_and_persists(stocked):  # FR-26
    stocked.delete_all_items()
    assert reload(stocked).all() == [] and reload(stocked).total_value() == 0


# ---------- Need later steps ----------

# ---------- Clarifying questions (UC-2) ----------

CLARIFY = load_data("clarify_sequences.json")


def test_answer_resumes_perceiving(photo, build_pipeline):  # FR-6
    orch = build_pipeline(CLARIFY["unsure_then_sure"])
    orch.start_scan(photo, "vintage_clothing", Goal.COLLECT)
    assert orch.stage == Stage.CLARIFYING
    orch.submit_clarification("it has a red tab on the pocket")
    assert orch.stage == Stage.CONFIRMING and orch.state.item.confidence == 0.88
    assert "red tab" in orch.perception.llm.calls[-1][0]          # the answer went to the AI
    assert orch.state.clarification_count == 1


def test_second_question_is_allowed(photo, build_pipeline):  # FR-7: up to 2 questions
    orch = build_pipeline(CLARIFY["unsure_twice_then_sure"])
    orch.start_scan(photo, "vintage_clothing", Goal.COLLECT)
    orch.submit_clarification("it's Levi's")
    assert orch.stage == Stage.CLARIFYING
    orch.submit_clarification("from the 1980s")
    assert orch.stage == Stage.CONFIRMING


def test_two_failed_clarifications_go_to_error(photo, build_pipeline):  # FR-7
    orch = build_pipeline(CLARIFY["always_unsure"])
    orch.start_scan(photo, "vintage_clothing", Goal.COLLECT)
    orch.submit_clarification("no idea")
    orch.submit_clarification("still no idea")
    assert orch.stage == Stage.ERROR and "clearer photo" in orch.state.error
    assert len(orch.perception.llm.calls) == 3                     # first look + 2 answers, then stop


def test_answer_only_accepted_when_asked(photo, build_pipeline):
    orch = build_pipeline(REPLIES[:1])
    orch.start_scan(photo, "vintage_clothing", Goal.COLLECT)       # confident: no question
    with pytest.raises(ValueError):
        orch.submit_clarification("unasked answer")
# ---------- No price data: entering a value by hand (UC-6) ----------

def no_data_scan(photo, build_pipeline, goal=Goal.FLIP, price=40.0):
    orch = build_pipeline(REPLIES[:1], sources=[MockMarketSource([])])
    orch.start_scan(photo, "vintage_clothing", goal, asking_price=price)
    orch.confirm_identification()
    assert orch.stage == Stage.NO_DATA
    return orch


def test_manual_value_goes_to_deciding(photo, build_pipeline):  # FR-20
    orch = no_data_scan(photo, build_pipeline)
    orch.submit_manual_value(120.0)
    item = orch.state.item
    assert orch.stage == Stage.DONE
    assert (item.estimated_value, item.value_source) == (120.0, ValueSource.USER)
    assert item.recommendation == Recommendation.BUY                     # 200% margin on a $40 flip
    assert "entered by you" in " ".join(item.reasons)


def test_manual_value_survives_saving(photo, build_pipeline):  # FR-20, FR-36 groundwork
    orch = no_data_scan(photo, build_pipeline)
    orch.submit_manual_value(120.0)
    item_id = orch.state.item.item_id
    orch.save_current_item()
    assert reload(orch).get(item_id).value_source == ValueSource.USER


@pytest.mark.parametrize("bad", [0, -5])
def test_manual_value_must_be_positive(bad, photo, build_pipeline):
    orch = no_data_scan(photo, build_pipeline)
    with pytest.raises(ValueError):
        orch.submit_manual_value(bad)
    assert orch.stage == Stage.NO_DATA                                   # still waiting, nothing invented


def test_manual_value_only_when_no_data(photo, build_pipeline):
    orch = build_pipeline(REPLIES[:1])
    orch.start_scan(photo, "vintage_clothing", Goal.FLIP, asking_price=40.0)
    with pytest.raises(ValueError):
        orch.submit_manual_value(120.0)
def test_save_only_from_done(photo, build_pipeline):  # FR-21
    orch = build_pipeline(REPLIES[:1])
    orch.start_scan(photo, "vintage_clothing", Goal.FLIP, asking_price=40.0)
    with pytest.raises(ValueError):
        orch.save_current_item()                                  # still CONFIRMING: refused
    assert orch.tracker.inventory.all() == []


def test_full_scan_then_save_lands_in_inventory(photo, build_pipeline):  # UC-7: FR-21, FR-23
    orch = build_pipeline(REPLIES[:1])
    orch.start_scan(photo, "vintage_clothing", Goal.FLIP, asking_price=40.0)
    orch.confirm_identification()
    item_id = orch.state.item.item_id
    orch.save_current_item()
    assert orch.stage == Stage.IDLE and orch.state is None
    saved = orch.tracker.inventory.get(item_id)
    assert saved.estimated_value == 95.0 and saved.recommendation.value == "buy"
    # Reload from disk like a fresh app start (FR-23)
    reloaded = type(orch.tracker.inventory)(orch.tracker.inventory.path, orch.tracker.inventory.photo_dir)
    reloaded.load()
    assert reloaded.get(item_id) == saved


# ---------- RevaluationScheduler (step 12) ----------

@todo
def test_off_schedule_never_fires(): ...                          # FR-37
@todo
def test_restart_uses_new_interval(): ...                         # FR-37
@todo
def test_run_now_calls_revalue_all_in_background(): ...           # FR-27, NFR-3
@todo
def test_alerts_passed_to_callback(): ...                         # FR-28
