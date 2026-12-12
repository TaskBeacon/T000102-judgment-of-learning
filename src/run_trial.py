from __future__ import annotations

from typing import Any

from psyflow import StimUnit, next_trial_id, set_trial_context

from .utils import TrialSpec, recall_is_correct


def _trigger(settings: Any, name: str) -> Any:
    return (getattr(settings, "triggers", {}) or {}).get(name)


def _record_value(record: dict[str, Any], prefix: str, name: str, default: Any = None) -> Any:
    if name in record:
        return record.get(name, default)
    return record.get(f"{prefix}_{name}", default)


def _context(
    unit: StimUnit,
    *,
    trial_id: int,
    block_id: str,
    spec: TrialSpec,
    phase: str,
    deadline: float,
    valid_keys: list[str],
    stim_id: str,
    extras: dict[str, Any] | None = None,
) -> None:
    factors = spec.to_dict()
    factors.update(extras or {})
    set_trial_context(
        unit,
        trial_id=trial_id,
        phase=phase,
        deadline_s=deadline,
        valid_keys=valid_keys,
        block_id=block_id,
        condition_id=spec.condition_id,
        task_factors=factors,
        stim_id=stim_id,
    )


def run_trial(
    win,
    kb,
    settings,
    condition,
    stim_bank,
    trigger_runtime,
    block_id=None,
    block_idx=None,
):
    if not isinstance(condition, TrialSpec):
        raise TypeError("Judgment-of-Learning conditions must be scheduled TrialSpec objects")

    spec = condition
    trial_id = int(next_trial_id())
    block_name = str(block_id or spec.stage)
    row: dict[str, Any] = {
        "trial_id": trial_id,
        "subject_id": settings.subject_id,
        "schedule_seed": settings.schedule_seed,
        "run_mode": settings.run_mode,
        "synthetic_fixture": settings.synthetic_fixture,
        "block_id": block_name,
        "block_idx": int(block_idx or 0),
        **spec.to_dict(),
        "response_key": "",
        "response_text": "",
        "response_rt": None,
        "response_correct": None,
        "timed_out": False,
        "jol_percent": None,
    }

    if spec.stage == "study":
        duration = float(settings.study_duration_s)
        unit = StimUnit("study_pair", win, kb, runtime=trigger_runtime).add_stim(
            stim_bank.get_and_format("study_cue", cue=spec.cue.upper()),
            stim_bank.get("study_separator"),
            stim_bank.get_and_format("study_target", target=spec.target.upper()),
        )
        _context(
            unit,
            trial_id=trial_id,
            block_id=block_name,
            spec=spec,
            phase="study_pair",
            deadline=duration,
            valid_keys=[],
            stim_id="study_cue+study_separator+study_target",
        )
        unit.show(
            duration=duration,
            onset_trigger=_trigger(settings, f"study_{spec.jol_timing.removesuffix('_jol')}_onset"),
        ).to_dict(row)
        return row

    if spec.stage == "jol":
        keys = [str(key) for key in settings.jol_keys]
        values = [int(value) for value in settings.jol_values]
        duration = float(settings.jol_response_window_s)
        unit = StimUnit("jol_rating", win, kb, runtime=trigger_runtime).add_stim(
            stim_bank.get_and_format("jol_cue", cue=spec.cue.upper()),
            stim_bank.get("jol_unknown_target"),
            stim_bank.get("jol_question"),
            *(stim_bank.get(f"jol_option_{index}") for index in range(1, 7)),
        )
        _context(
            unit,
            trial_id=trial_id,
            block_id=block_name,
            spec=spec,
            phase="jol_rating",
            deadline=duration,
            valid_keys=keys,
            stim_id="jol_cue+jol_question+jol_options",
        )
        unit.capture_response(
            keys=keys,
            duration=duration,
            onset_trigger=_trigger(settings, f"jol_{spec.jol_timing.removesuffix('_jol')}_onset"),
            response_trigger={key: _trigger(settings, f"jol_response_{key}") for key in keys},
            timeout_trigger=_trigger(settings, "jol_timeout"),
        ).to_dict(row)
        response = str(_record_value(row, "jol_rating", "response", "") or "")
        response_rt = _record_value(row, "jol_rating", "rt", None)
        rating = values[keys.index(response)] if response in keys else None
        row.update(
            response_key=response,
            response_rt=response_rt if response else None,
            timed_out=not bool(response),
            jol_percent=rating,
        )
        return row

    if spec.stage == "filler":
        keys = [str(settings.filler_keys["odd"]), str(settings.filler_keys["even"])]
        duration = float(settings.filler_trial_duration_s)
        unit = StimUnit("filler_problem", win, kb, runtime=trigger_runtime).add_stim(
            stim_bank.get_and_format("filler_problem", problem=spec.problem),
            stim_bank.get("filler_left_label"),
            stim_bank.get("filler_right_label"),
        )
        _context(
            unit,
            trial_id=trial_id,
            block_id=block_name,
            spec=spec,
            phase="filler_problem",
            deadline=duration,
            valid_keys=keys,
            stim_id="filler_problem+filler_labels",
            extras={"correct_key": spec.correct_key},
        )
        unit.capture_response(
            keys=keys,
            correct_keys=[spec.correct_key],
            duration=duration,
            onset_trigger=_trigger(settings, "filler_onset"),
            response_trigger={
                keys[0]: _trigger(settings, "filler_odd_response"),
                keys[1]: _trigger(settings, "filler_even_response"),
            },
            timeout_trigger=_trigger(settings, "filler_timeout"),
            terminate_on_response=False,
        ).to_dict(row)
        response = str(_record_value(row, "filler_problem", "response", "") or "")
        row.update(
            response_key=response,
            response_rt=_record_value(row, "filler_problem", "rt", None) if response else None,
            response_correct=response == spec.correct_key,
            timed_out=not bool(response),
        )
        return row

    if spec.stage == "recall":
        submit_key = str(settings.submit_key)
        duration = float(settings.recall_response_window_s)
        response_box = stim_bank.rebuild("recall_entry", update_cache=False, text="", editable=True)
        response_box.hasFocus = True
        unit = StimUnit("cued_recall", win, kb, runtime=trigger_runtime).add_stim(
            stim_bank.get_and_format("recall_cue", cue=spec.cue.upper()),
            stim_bank.get("recall_unknown_target"),
            response_box,
            stim_bank.get("recall_submit_hint"),
        )
        _context(
            unit,
            trial_id=trial_id,
            block_id=block_name,
            spec=spec,
            phase="cued_recall",
            deadline=duration,
            valid_keys=[submit_key],
            stim_id="recall_cue+recall_entry",
            extras={"target": spec.target},
        )
        unit.capture_response(
            keys=[submit_key],
            duration=duration,
            onset_trigger=_trigger(settings, f"recall_{spec.jol_timing.removesuffix('_jol')}_onset"),
            response_trigger={submit_key: _trigger(settings, "recall_submit")},
            timeout_trigger=_trigger(settings, "recall_timeout"),
        ).to_dict(row)
        response_box.editable = False
        response_key = str(_record_value(row, "cued_recall", "response", "") or "")
        response_text = str(response_box.getText() or "")
        submitted = response_key == submit_key
        correct = submitted and recall_is_correct(response_text, spec.target, int(settings.prefix_scoring_letters))
        row.update(
            response_key=response_key,
            response_text=response_text,
            response_rt=_record_value(row, "cued_recall", "rt", None) if submitted else None,
            response_correct=correct,
            timed_out=not submitted,
        )
        return row

    raise ValueError(f"Unsupported Judgment-of-Learning stage: {spec.stage}")

