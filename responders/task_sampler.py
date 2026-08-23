from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from psyflow.sim.contracts import Action, Feedback, Observation, SessionInfo


class ScriptedResponder:
    def start_session(self, session: SessionInfo, rng: Any) -> None:
        return None

    def on_feedback(self, feedback: Feedback) -> None:
        return None

    def end_session(self) -> None:
        return None

    def act(self, observation: Observation) -> Action:
        keys = [str(key) for key in observation.valid_keys]
        if not keys:
            return Action(key=None, rt_s=None)
        if observation.phase == "jol_rating":
            position = int(observation.task_factors.get("source_position", 1))
            return Action(key="5" if position % 2 else "2", rt_s=0.12)
        if observation.phase == "filler_problem":
            correct = str(observation.task_factors.get("correct_key", ""))
            return Action(key=correct if correct in keys else keys[0], rt_s=0.15)
        if observation.phase == "cued_recall":
            return Action(key="return", rt_s=0.20)
        return Action(key="space" if "space" in keys else keys[0], rt_s=0.10)


@dataclass
class TaskSamplerResponder:
    jol_high_rate: float = 0.55
    filler_accuracy: float = 0.85
    timeout_rate: float = 0.05
    rt_mean_s: float = 0.35

    def __post_init__(self) -> None:
        self._rng: Any = None

    def start_session(self, session: SessionInfo, rng: Any) -> None:
        self._rng = rng

    def on_feedback(self, feedback: Feedback) -> None:
        return None

    def end_session(self) -> None:
        self._rng = None

    def _random(self) -> float:
        return float(self._rng.random()) if self._rng is not None else 0.5

    def act(self, observation: Observation) -> Action:
        keys = [str(key) for key in observation.valid_keys]
        if not keys:
            return Action(key=None, rt_s=None)
        if self._random() < float(self.timeout_rate):
            return Action(key=None, rt_s=None)
        if observation.phase == "jol_rating":
            high = self._random() < float(self.jol_high_rate)
            key = str(5 if high else 2)
            return Action(key=key if key in keys else keys[0], rt_s=float(self.rt_mean_s))
        if observation.phase == "filler_problem":
            correct = str(observation.task_factors.get("correct_key", keys[0]))
            if self._random() <= float(self.filler_accuracy) and correct in keys:
                key = correct
            else:
                key = next((candidate for candidate in keys if candidate != correct), keys[0])
            return Action(key=key, rt_s=float(self.rt_mean_s))
        if observation.phase == "cued_recall":
            return Action(key="return", rt_s=float(self.rt_mean_s))
        return Action(key="space" if "space" in keys else keys[0], rt_s=0.10)

