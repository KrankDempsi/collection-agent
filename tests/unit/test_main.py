"""Which mode the app starts in. Live AI and live web prices both need ANTHROPIC_API_KEY;
--demo turns both off, --demo-prices turns off only the web price search."""
from main import pick_modes


def test_no_key_means_demo(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    assert pick_modes(force_demo=False) == (False, False)


def test_key_means_live_ai_and_live_prices(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test")
    assert pick_modes(force_demo=False) == (True, True)


def test_demo_flag_wins_over_key(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test")
    assert pick_modes(force_demo=True) == (False, False)


def test_demo_prices_keeps_live_ai(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test")
    assert pick_modes(force_demo=False, demo_prices=True) == (True, False)
