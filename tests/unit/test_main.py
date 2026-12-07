"""Which mode the app starts in: live only when the key is set AND --demo wasn't given."""
from main import pick_modes


def test_no_keys_means_demo(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("EBAY_APP_ID", raising=False)
    assert pick_modes(force_demo=False) == (False, False)


def test_keys_mean_live(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test")
    monkeypatch.setenv("EBAY_APP_ID", "app-test")
    assert pick_modes(force_demo=False) == (True, True)


def test_demo_flag_wins_over_keys(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test")
    monkeypatch.setenv("EBAY_APP_ID", "app-test")
    assert pick_modes(force_demo=True) == (False, False)


def test_ai_and_prices_switch_separately(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test")
    monkeypatch.delenv("EBAY_APP_ID", raising=False)
    assert pick_modes(force_demo=False) == (True, False)    # live Claude with demo prices (until step 11)
