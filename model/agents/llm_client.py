"""LLM clients: the real API client and a mock for tests and offline demos."""
from abc import ABC, abstractmethod


class LLMError(Exception):
    """The LLM call failed after its retry. FR-32"""


class LLMClient(ABC):
    """Anything that can answer a prompt, optionally about an image."""

    @abstractmethod
    def complete(self, prompt: str, image_path: str | None = None) -> str:
        """Return the model's text reply. Raise LLMError on failure."""
        pass


class ClaudeClient(LLMClient):
    """Anthropic API with vision. Key from ANTHROPIC_API_KEY. NFR-13"""

    def __init__(self, model: str = "claude-sonnet-5-5", timeout_s: float = 30, retries: int = 1):
        self.model = model
        self.timeout_s = timeout_s   # FR-31
        self.retries = retries       # FR-31

    def complete(self, prompt: str, image_path: str | None = None) -> str:
        """Send prompt + base64 image; retry once on error or timeout, then raise LLMError. FR-31"""
        pass

    def _encode_image(self, image_path: str) -> tuple[str, str]:
        """Return (media_type, base64 data) for a JPG or PNG."""
        pass


class DemoLLMClient(LLMClient):
    """Demo mode: canned answers per domain, never runs out. Picks the answer whose
    domain name appears in the prompt (every identify prompt names its domain).

    A domain can have two answers [unsure, sure]: the second is used once the prompt
    carries the owner's answer ("The owner adds: ..."), so the demo can show a question.
    """

    OWNER_ANSWER_MARKER = "the owner adds:"

    def __init__(self, replies_by_domain: dict[str, str | list[str]]):
        self.replies_by_domain = replies_by_domain
        self.calls: list[tuple[str, str | None]] = []

    @classmethod
    def from_file(cls, path: str) -> "DemoLLMClient":
        import json
        with open(path) as f:
            return cls(json.load(f))

    def complete(self, prompt: str, image_path: str | None = None) -> str:
        self.calls.append((prompt, image_path))
        lowered = prompt.lower()
        reply = next((r for d, r in self.replies_by_domain.items() if d.replace("_", " ") in lowered),
                     next(iter(self.replies_by_domain.values())))
        if isinstance(reply, list):
            return reply[1] if self.OWNER_ANSWER_MARKER in lowered else reply[0]
        return reply


class MockLLMClient(LLMClient):
    """Returns canned replies in order; can fail a set number of times. NFR-5"""

    def __init__(self, responses: list[str] | None = None, fail_times: int = 0):
        self.responses = responses or []
        self.fail_times = fail_times
        self.calls: list[tuple[str, str | None]] = []

    def complete(self, prompt: str, image_path: str | None = None) -> str:
        """Record the call; raise LLMError while fail_times > 0, else return the next reply."""
        self.calls.append((prompt, image_path))
        if self.fail_times > 0:
            self.fail_times -= 1
            raise LLMError("mock LLM failure")
        if not self.responses:
            raise LLMError("mock LLM has no replies left")
        return self.responses.pop(0)
