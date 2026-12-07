"""LLM clients: the real API client and a mock for tests and offline demos."""
import base64
import os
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
    """Anthropic API with vision. Key from ANTHROPIC_API_KEY (the SDK reads it). NFR-13

    Call shape follows the Claude docs (Dec 2026): an image content block with a base64
    source, then a text block, sent to client.messages.create. The SDK's own retries are
    turned off (max_retries=0) so the app does exactly one retry, as FR-31 says.
    """

    MEDIA_TYPES = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png"}

    def __init__(self, model: str = "claude-sonnet-5-5", timeout_s: float = 30, retries: int = 1,
                 max_tokens: int = 4000, api=None):
        self.model = model
        self.timeout_s = timeout_s   # FR-31
        self.retries = retries       # FR-31
        self.max_tokens = max_tokens  # room for the model's thinking plus a short JSON answer
        self._api = api              # tests pass a fake here, so they never touch the network (NFR-5)

    @property
    def api(self):
        """The real Anthropic client, created on first use (demo mode never needs the package)."""
        if self._api is None:
            try:
                import anthropic
            except ImportError:
                raise LLMError("The anthropic package isn't installed. Run: pip install anthropic")
            self._api = anthropic.Anthropic(timeout=self.timeout_s, max_retries=0)
        return self._api

    def complete(self, prompt: str, image_path: str | None = None) -> str:
        """Send prompt + base64 image; retry once on error or timeout, then raise LLMError. FR-31"""
        content = []
        if image_path:                                    # image first, then the instructions
            media_type, data = self._encode_image(image_path)
            content.append({"type": "image", "source": {"type": "base64", "media_type": media_type, "data": data}})
        content.append({"type": "text", "text": prompt})

        last_error: Exception | None = None
        for _ in range(1 + self.retries):
            try:
                message = self.api.messages.create(model=self.model, max_tokens=self.max_tokens,
                                                   messages=[{"role": "user", "content": content}])
            except LLMError:
                raise
            except Exception as e:                        # connection, timeout, rate limit, server error
                last_error = e
                continue
            text = "".join(b.text for b in message.content if getattr(b, "type", None) == "text")
            if text.strip():
                return text
            last_error = LLMError("Claude sent back an empty answer")
        raise LLMError(f"Claude didn't answer after {1 + self.retries} tries: {last_error}")   # FR-32

    def _encode_image(self, image_path: str) -> tuple[str, str]:
        """Return (media_type, base64 data) for a JPG or PNG."""
        media_type = self.MEDIA_TYPES.get(os.path.splitext(image_path)[1].lower())
        if media_type is None:
            raise LLMError("Only JPG and PNG photos can be sent to Claude")
        try:
            with open(image_path, "rb") as f:
                return media_type, base64.standard_b64encode(f.read()).decode("ascii")
        except OSError as e:
            raise LLMError(f"Couldn't read the photo: {e}")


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
