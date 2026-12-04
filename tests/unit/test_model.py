"""Unit tests: Item, Inventory, Settings, PipelineState."""
import pytest

from model.inventory import Inventory
from model.item import Goal, Item, ItemStatus, Recommendation, ValueSource
from model.pipeline_state import PipelineState
from model.settings import RevalSchedule, Settings


def make_item(item_id="a1", value=None, status=ItemStatus.OWNED, domain="vintage_clothing"):
    item = Item(item_id=item_id, domain=domain, name=f"Item {item_id}", status=status)
    if value is not None:
        item.record_value(value, ValueSource.LIVE)
    return item


# ---------- Item ----------

def test_record_value_appends_history_with_source():  # FR-21
    item = make_item()
    item.record_value(50.0, ValueSource.LIVE)
    item.record_value(60.0, ValueSource.CACHED)
    assert item.estimated_value == 60.0
    assert item.value_source == ValueSource.CACHED
    assert [p.value for p in item.value_history] == [50.0, 60.0]
    assert item.value_history[0].source == ValueSource.LIVE


def test_mark_stale_keeps_value_and_sets_stale():  # FR-30
    item = make_item(value=80.0)
    item.mark_stale()
    assert item.estimated_value == 80.0
    assert item.value_source == ValueSource.STALE
    assert len(item.value_history) == 1


def test_latest_change_pct():  # FR-28
    item = make_item(value=100.0)
    item.record_value(125.0, ValueSource.LIVE)
    assert item.latest_change_pct() == pytest.approx(25.0)


def test_latest_change_pct_none_with_one_value():  # FR-28
    assert make_item(value=100.0).latest_change_pct() is None


def test_item_round_trips_through_dict():  # FR-23
    item = make_item(value=42.5)
    item.attributes = {"brand": "Levi's", "era": "1980s"}
    item.user_provided_fields = {"era"}
    item.authenticity_flags = ["tag style looks newer than the era"]
    item.goal = Goal.FLIP
    item.recommendation = Recommendation.BUY
    item.reasons = ["margin 30%"]
    copy = Item.from_dict(item.to_dict())
    assert copy == item


# ---------- Inventory ----------

def test_add_get_remove():  # FR-21, FR-25
    inv = Inventory()
    inv.add(make_item("a1"))
    assert inv.get("a1").name == "Item a1"
    inv.remove("a1")
    with pytest.raises(KeyError):
        inv.get("a1")


def test_update_name_attributes_status():  # FR-24
    inv = Inventory()
    inv.add(make_item("a1"))
    inv.update("a1", name="Jacket", attributes={"brand": "Lee"}, status="sold")
    item = inv.get("a1")
    assert (item.name, item.attributes, item.status) == ("Jacket", {"brand": "Lee"}, ItemStatus.SOLD)
    with pytest.raises(ValueError):
        inv.update("a1", estimated_value=999)


def test_remove_deletes_photo(tmp_path):  # NFR-14
    photo_dir = tmp_path / "photos"
    photo_dir.mkdir()
    stored = photo_dir / "a1.jpg"
    stored.write_bytes(b"x")
    outside = tmp_path / "users_original.jpg"
    outside.write_bytes(b"x")

    inv = Inventory(path=str(tmp_path / "inv.json"), photo_dir=str(photo_dir))
    a, b = make_item("a1"), make_item("b2")
    a.photo_path, b.photo_path = str(stored), str(outside)
    inv.add(a)
    inv.add(b)
    inv.remove("a1")
    inv.remove("b2")
    assert not stored.exists()   # our stored copy is deleted
    assert outside.exists()      # the user's own file is never touched


def test_delete_all():  # FR-26
    inv = Inventory()
    inv.add(make_item("a1"))
    inv.add(make_item("b2"))
    inv.delete_all()
    assert inv.all() == []


def test_total_value_skips_unvalued():  # FR-22
    inv = Inventory()
    inv.add(make_item("a1", value=10.0))
    inv.add(make_item("b2", value=15.5))
    inv.add(make_item("c3"))
    assert inv.total_value() == 25.5


def test_owned_filters_status():  # FR-27
    inv = Inventory()
    inv.add(make_item("a1", status=ItemStatus.OWNED))
    inv.add(make_item("b2", status=ItemStatus.SOLD))
    assert [i.item_id for i in inv.owned()] == ["a1"]


def test_save_then_load(tmp_path):  # FR-23
    path = str(tmp_path / "inv.json")
    inv = Inventory(path=path)
    inv.add(make_item("a1", value=12.0))
    inv.save()
    fresh = Inventory(path=path)
    fresh.load()
    assert fresh.get("a1") == inv.get("a1")


def test_load_missing_file_starts_empty(tmp_path):  # FR-23
    inv = Inventory(path=str(tmp_path / "nope.json"))
    inv.load()
    assert inv.all() == []


# ---------- Settings ----------

def test_settings_defaults(tmp_path):  # FR-37 to FR-39
    s = Settings.load(str(tmp_path / "missing.json"))
    assert s.schedule == RevalSchedule.WEEKLY
    assert s.alert_threshold_pct == 20.0
    assert s.default_goal == Goal.COLLECT


def test_settings_save_then_load(tmp_path):  # FR-40
    path = str(tmp_path / "settings.json")
    s = Settings(schedule=RevalSchedule.DAILY, alert_threshold_pct=15.0,
                 default_domain="plush", default_goal=Goal.FLIP, path=path)
    s.save()
    assert Settings.load(path) == s


def test_key_detection_never_returns_key(monkeypatch):  # FR-40, NFR-13
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-secret")
    monkeypatch.delenv("EBAY_APP_ID", raising=False)
    assert Settings.has_llm_key() is True
    assert Settings.has_market_key() is False


# ---------- PipelineState ----------

def test_log_appends_timestamped_entry():  # FR-53
    state = PipelineState(photo_path="x.jpg", domain="plush", goal=Goal.COLLECT)
    state.log("perceiving", "perception", "identified a plush")
    entry = state.step_log[0]
    assert (entry.stage, entry.agent, entry.result) == ("perceiving", "perception", "identified a plush")
    assert entry.time is not None