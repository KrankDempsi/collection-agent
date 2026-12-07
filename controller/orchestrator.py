"""Orchestrator: runs the scan pipeline as an explicit state machine."""
from enum import Enum
from typing import Callable

from model.agents.decision import DecisionAgent
from model.agents.llm_client import LLMError
from model.agents.perception import PerceptionAgent
from model.agents.portfolio_tracker import PortfolioTrackerAgent
from model.agents.research import ResearchAgent
from model.item import Goal, ValueSource
from model.pipeline_state import PipelineState


class Stage(Enum):
    IDLE = "idle"
    PERCEIVING = "perceiving"
    CLARIFYING = "clarifying"     # waiting on the user (UC-2)
    CONFIRMING = "confirming"     # waiting on the user (UC-4)
    RESEARCHING = "researching"
    NO_DATA = "no_data"           # waiting on the user (UC-6)
    DECIDING = "deciding"
    DONE = "done"                 # waiting on Save / Discard (UC-7)
    ERROR = "error"


# Legal transitions. This table IS the statechart in SRS section 3.1.
TRANSITIONS: dict[Stage, set[Stage]] = {
    Stage.IDLE: {Stage.PERCEIVING},
    Stage.PERCEIVING: {Stage.CLARIFYING, Stage.CONFIRMING, Stage.ERROR},
    Stage.CLARIFYING: {Stage.PERCEIVING, Stage.IDLE, Stage.ERROR},
    Stage.CONFIRMING: {Stage.RESEARCHING, Stage.IDLE},
    Stage.RESEARCHING: {Stage.DECIDING, Stage.NO_DATA, Stage.ERROR},
    Stage.NO_DATA: {Stage.DECIDING, Stage.IDLE},
    Stage.DECIDING: {Stage.DONE, Stage.ERROR},
    Stage.DONE: {Stage.IDLE},
    Stage.ERROR: {Stage.IDLE},
}

Listener = Callable[[Stage, PipelineState | None], None]


class Orchestrator:
    """Controller: owns the stage, runs agents, tells views when the stage changes."""

    def __init__(self, perception: PerceptionAgent, research: ResearchAgent,
                 decision: DecisionAgent, tracker: PortfolioTrackerAgent):
        self.perception = perception
        self.research = research
        self.decision = decision
        self.tracker = tracker
        self.stage = Stage.IDLE
        self.state: PipelineState | None = None
        self._listeners: list[Listener] = []

    def add_listener(self, fn: Listener) -> None:
        """Views register to hear stage changes."""
        self._listeners.append(fn)

    def start_scan(self, photo_path: str, domain: str, goal: Goal,
                   asking_price: float | None = None) -> str | None:
        """Validate the photo (return the error and stay IDLE if bad), else
        IDLE -> PERCEIVING and run until the pipeline pauses. FR-1, FR-8, FR-9"""
        if self.stage != Stage.IDLE:
            raise ValueError(f"Can't start a scan while {self.stage.value}")
        error = PerceptionAgent.validate_photo(photo_path)
        if error:
            return error
        self.state = PipelineState(photo_path=photo_path, domain=domain,
                                   goal=goal, asking_price=asking_price)
        self._transition(Stage.PERCEIVING)
        self._run_until_pause()
        return None

    def submit_clarification(self, answer: str) -> None:
        """CLARIFYING -> PERCEIVING with the user's answer. FR-6"""
        if self.stage != Stage.CLARIFYING:
            raise ValueError(f"No question is waiting for an answer (stage is {self.stage.value})")
        self.state.user_answer = answer
        self.state.clarification_count += 1
        self.state.log("clarifying", "user", f"answered: {answer}")
        self._transition(Stage.PERCEIVING)
        self._run_until_pause()

    def confirm_identification(self, corrections: dict | None = None) -> None:
        """Apply corrections (marked user-provided), CONFIRMING -> RESEARCHING. FR-10, FR-11"""
        item = self.state.item
        for field, value in (corrections or {}).items():
            if field == "name":
                item.name = value
            else:
                item.attributes[field] = value
            item.user_provided_fields.add(field)
        self._transition(Stage.RESEARCHING)
        self._run_until_pause()

    def submit_manual_value(self, value: float) -> None:
        """Record a user-provided value, NO_DATA -> DECIDING. FR-20"""
        if self.stage != Stage.NO_DATA:
            raise ValueError(f"A value can only be entered when no price data was found (stage is {self.stage.value})")
        if not value or value <= 0:
            raise ValueError("The value must be a positive number")
        item = self.state.item
        item.record_value(round(float(value), 2), ValueSource.USER)          # FR-20: marked as yours
        item.comps_count, item.comps_sources = 0, []
        self.state.log("no_data", "user", f"entered a value of ${value:,.2f}")
        self._transition(Stage.DECIDING)
        self._run_until_pause()

    def save_current_item(self) -> None:
        """Hand the item to the PortfolioTracker, DONE -> IDLE. FR-21"""
        if self.stage != Stage.DONE:
            raise ValueError(f"Can only save a finished scan, not while {self.stage.value}")
        self.tracker.run(self.state)
        self._transition(Stage.IDLE)
        self.state = None

    # ---------- Portfolio changes (UC-8). Views change data only through here (NFR-10). ----------

    def update_item(self, item_id: str, **fields) -> None:
        """Change a saved item's name, attributes or status and save to disk. FR-24"""
        self.tracker.inventory.update(item_id, **fields)
        self.tracker.inventory.save()

    def delete_item(self, item_id: str) -> None:
        """Delete one saved item, its history and its stored photo. FR-25, NFR-14"""
        self.tracker.inventory.remove(item_id)
        self.tracker.inventory.save()

    def delete_all_items(self) -> None:
        """Delete the whole portfolio. The view asks for confirmation first. FR-26"""
        self.tracker.inventory.delete_all()
        self.tracker.inventory.save()

    WAITING_STAGES = {Stage.CLARIFYING, Stage.CONFIRMING, Stage.NO_DATA}

    def cancel(self) -> None:
        """From any waiting stage back to IDLE; nothing saved. FR-32"""
        if self.stage == Stage.IDLE:
            return
        if self.stage not in self.WAITING_STAGES:
            raise ValueError(f"Can't cancel while {self.stage.value}")
        self._transition(Stage.IDLE)
        self.state = None

    def reset(self) -> None:
        """DONE/ERROR -> IDLE."""
        if self.stage not in (Stage.DONE, Stage.ERROR):
            raise ValueError(f"Can't reset while {self.stage.value}")
        self._transition(Stage.IDLE)
        self.state = None

    def _transition(self, new: Stage) -> None:
        """Change stage if TRANSITIONS allows it (else ValueError), log it, notify listeners. FR-53"""
        old = self.stage
        if new not in TRANSITIONS[old]:
            raise ValueError(f"Illegal transition: {old.value} -> {new.value}")
        self.stage = new
        if self.state is not None:
            self.state.log(new.value, "orchestrator", f"{old.value} -> {new.value}")
        for fn in self._listeners:
            fn(new, self.state)

    def _run_until_pause(self) -> None:
        """Advance through agents until a waiting stage, DONE or ERROR.
        Catches LLMError -> ERROR so the app never crashes. FR-32, FR-33"""
        try:
            while True:
                if self.stage == Stage.PERCEIVING:
                    self.perception.run(self.state)
                    if self.perception.needs_clarification(self.state):
                        if not self.perception.can_clarify_again(self.state):        # FR-7: stop after 2 answers
                            self.state.error = ("I still couldn't identify this item after your answers. "
                                                "Try a clearer photo, or one that shows the tag or label.")
                            self.state.log("perceiving", "orchestrator",
                                           f"gave up after {self.state.clarification_count} answers")
                            self._transition(Stage.ERROR)
                            return
                        self.state.clarification_question = self.perception.build_question(self.state)
                        self._transition(Stage.CLARIFYING)
                    else:
                        self._transition(Stage.CONFIRMING)
                    return                                   # wait for the user
                elif self.stage == Stage.RESEARCHING:
                    self.research.run(self.state)
                    if self.state.no_data_reason:
                        self._transition(Stage.NO_DATA)
                        return                               # wait for the user
                    self._transition(Stage.DECIDING)
                elif self.stage == Stage.DECIDING:
                    self.decision.run(self.state)            # BUY/PASS rules arrive in step 5
                    self._transition(Stage.DONE)
                    return
                else:
                    return
        except LLMError as e:
            self._fail(self.friendly_ai_error(e), e)
        except ValueError as e:
            self._fail("The AI's answer couldn't be read. Please try the scan again.", e)
        except Exception as e:                               # FR-33: never crash the app
            self._fail("Something went wrong during the scan. Please try again.", e)

    @staticmethod
    def friendly_ai_error(error: Exception) -> str:
        """Plain-language message for an AI failure (NFR-12), specific where it helps the user fix it."""
        text = str(error).lower()
        if "401" in text or "api-key" in text or "api key" in text or "authentication" in text:
            return "The AI service rejected the API key. Check ANTHROPIC_API_KEY, or run with --demo."
        if "credit" in text or "billing" in text:
            return "The AI account is out of credits. Add credits in the Claude Console, or run with --demo."
        if "pip install anthropic" in text:
            return "Live AI needs the anthropic package. Run: pip install anthropic (or start with --demo)."
        return "Couldn't reach the AI service. Please try again in a moment."

    def _fail(self, message: str, cause: Exception) -> None:
        """Record a plain-language error (NFR-12), log the real cause, go to ERROR."""
        self.state.error = message
        self.state.log(self.stage.value, "orchestrator", f"error: {type(cause).__name__}: {cause}")
        self._transition(Stage.ERROR)
