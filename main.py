from __future__ import annotations

import json
from contextlib import nullcontext
from functools import partial
from pathlib import Path
from typing import Any

import pandas as pd
import yaml
from psychopy import core
from psyflow import (
    BlockUnit,
    StimBank,
    StimUnit,
    SubInfo,
    TaskRunOptions,
    TaskSettings,
    context_from_config,
    initialize_exp,
    initialize_triggers,
    load_config,
    next_trial_id,
    parse_task_run_options,
    runtime_context,
    set_trial_context,
)

from src import generate_session_plan, reduce_item_rows, run_trial, summarize_items


MODES = ("human", "qa", "sim")
DEFAULT_CONFIG_BY_MODE = {
    "human": "config/config.yaml",
    "qa": "config/config_qa.yaml",
    "sim": "config/config_scripted_sim.yaml",
}


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged = dict(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _deep_merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def _load_profile_config(root: Path, config_path: Path) -> dict[str, Any]:
    profile = load_config(str(config_path))
    extends = (profile.get("raw") or {}).get("extends")
    if not extends:
        return profile
    base = load_config(str((config_path.parent / str(extends)).resolve()))
    merged_raw = _deep_merge(base["raw"], profile["raw"])
    merged_raw.pop("extends", None)
    merged = dict(base)
    merged["raw"] = merged_raw
    merged["task_config"] = {**base["task_config"], **profile["task_config"]}
    if profile["stim_config"]:
        merged["stim_config"] = profile["stim_config"]
    if profile["trigger_config"]:
        merged["trigger_config"] = profile["trigger_config"]
    if profile["subform_config"]["subinfo_fields"]:
        merged["subform_config"] = profile["subform_config"]
    return merged


def _show_screen(
    *,
    bank: StimBank,
    win: Any,
    kb: Any,
    triggers: Any,
    settings: TaskSettings,
    stim_id: str,
    phase: str,
    format_values: dict[str, Any] | None = None,
) -> None:
    continue_key = str(getattr(settings, "continue_key", "space"))
    stimulus = (
        bank.get_and_format(stim_id, **format_values) if format_values else bank.get(stim_id)
    )
    unit = StimUnit(phase, win, kb, runtime=triggers).add_stim(stimulus)
    set_trial_context(
        unit,
        trial_id=int(next_trial_id()),
        phase=phase,
        deadline_s=None,
        valid_keys=[continue_key],
        block_id=phase,
        condition_id=phase,
        task_factors={"stage": phase},
        stim_id=stim_id,
    )
    unit.wait_and_continue(keys=[continue_key])


def _execute_schedule(
    *,
    schedule: list[Any],
    block_id: str,
    block_idx: int,
    settings: TaskSettings,
    win: Any,
    kb: Any,
    bank: StimBank,
    triggers: Any,
) -> list[dict[str, Any]]:
    block = (
        BlockUnit(
            block_id=block_id,
            block_idx=block_idx,
            settings=settings,
            window=win,
            keyboard=kb,
            # This task has two study blocks plus practice, filler, and recall
            # orchestration blocks.  Supply an explicit deterministic seed so
            # BlockUnit does not index the study-block-only seed list.
            seed=int(settings.overall_seed or 0) + (block_idx * 1009),
        )
        .add_condition(schedule)
        .on_start(lambda _: triggers.send(settings.triggers.get("block_start")))
        .on_end(lambda _: triggers.send(settings.triggers.get("block_end")))
        .run_trial(
            partial(
                run_trial,
                stim_bank=bank,
                trigger_runtime=triggers,
                block_id=block_id,
                block_idx=block_idx,
            )
        )
    )
    return list(block.get_all_data())


def _metric(value: Any, *, percent: bool = False) -> str:
    if value is None:
        return "无法计算"
    return f"{float(value):.1%}" if percent else f"{float(value):.3f}"


def run(options: TaskRunOptions) -> None:
    root = Path(__file__).resolve().parent
    config = _load_profile_config(root, Path(options.config_path))
    output_dir, scope, context = None, nullcontext(), None
    if options.mode in ("qa", "sim"):
        context = context_from_config(task_dir=root, config=config, mode=options.mode)
        output_dir, scope = context.output_dir, runtime_context(context)

    with scope:
        if options.mode == "qa":
            subject = {"subject_id": "qa102"}
        elif options.mode == "sim":
            subject = {"subject_id": str(context.session.participant_id or "sim102")}
        else:
            subject = SubInfo(config["subform_config"]).collect()

        settings = TaskSettings.from_dict(config["task_config"])
        settings.add_subinfo(subject)
        if output_dir is not None:
            output_dir.mkdir(parents=True, exist_ok=True)
            settings.save_path = str(output_dir)
            prefix = "qa" if options.mode == "qa" else "sim"
            settings.res_file = str(output_dir / f"{prefix}_trace.csv")
            settings.log_file = str(output_dir / f"{prefix}_psychopy.log")
            settings.json_file = str(output_dir / f"{prefix}_settings.json")

        settings.triggers = config["trigger_config"]
        triggers = (
            initialize_triggers(mock=True)
            if options.mode in ("qa", "sim")
            else initialize_triggers(config)
        )
        win, kb = initialize_exp(settings)
        bank = StimBank(win, config["stim_config"]).preload_all()
        settings.save_to_json()

        materials = yaml.safe_load((root / "assets" / "word_pairs.yaml").read_text(encoding="utf-8"))
        session_seed = int(settings.plan_seed) ^ int(settings.overall_seed)
        plan = generate_session_plan(
            practice_pairs=materials["practice"],
            scored_pairs=materials["scored"],
            practice_count=int(settings.practice_pairs),
            scored_count=int(settings.scored_pairs),
            pairs_per_block=int(settings.pairs_per_block),
            filler_trials=int(settings.filler_trials),
            filler_keys=dict(settings.filler_keys),
            seed=session_seed,
        )

        triggers.send(settings.triggers.get("experiment_start"))
        _show_screen(
            bank=bank,
            win=win,
            kb=kb,
            triggers=triggers,
            settings=settings,
            stim_id="instruction_general",
            phase="instruction_general",
        )
        _show_screen(
            bank=bank,
            win=win,
            kb=kb,
            triggers=triggers,
            settings=settings,
            stim_id="instruction_practice",
            phase="instruction_practice",
        )

        stage_rows: list[dict[str, Any]] = []
        stage_rows.extend(
            _execute_schedule(
                schedule=plan["practice"],
                block_id="practice",
                block_idx=0,
                settings=settings,
                win=win,
                kb=kb,
                bank=bank,
                triggers=triggers,
            )
        )

        for block_index, schedule in enumerate(plan["study_blocks"], start=1):
            _show_screen(
                bank=bank,
                win=win,
                kb=kb,
                triggers=triggers,
                settings=settings,
                stim_id="instruction_study_block",
                phase=f"instruction_study_block_{block_index}",
                format_values={"block_num": block_index, "total_blocks": len(plan["study_blocks"])},
            )
            stage_rows.extend(
                _execute_schedule(
                    schedule=schedule,
                    block_id=f"study_jol_{block_index:02d}",
                    block_idx=block_index,
                    settings=settings,
                    win=win,
                    kb=kb,
                    bank=bank,
                    triggers=triggers,
                )
            )

        _show_screen(
            bank=bank,
            win=win,
            kb=kb,
            triggers=triggers,
            settings=settings,
            stim_id="instruction_filler",
            phase="instruction_filler",
        )
        stage_rows.extend(
            _execute_schedule(
                schedule=plan["filler"],
                block_id="filler",
                block_idx=len(plan["study_blocks"]) + 1,
                settings=settings,
                win=win,
                kb=kb,
                bank=bank,
                triggers=triggers,
            )
        )

        _show_screen(
            bank=bank,
            win=win,
            kb=kb,
            triggers=triggers,
            settings=settings,
            stim_id="instruction_recall",
            phase="instruction_recall",
        )
        stage_rows.extend(
            _execute_schedule(
                schedule=plan["recall"],
                block_id="final_recall",
                block_idx=len(plan["study_blocks"]) + 2,
                settings=settings,
                win=win,
                kb=kb,
                bank=bank,
                triggers=triggers,
            )
        )

        item_rows = reduce_item_rows(stage_rows)
        summary = summarize_items(item_rows)
        result_path = Path(settings.res_file)
        stage_path = result_path.with_name(f"{result_path.stem}_stages.csv")
        summary_path = result_path.with_name(f"{result_path.stem}_summary.json")
        pd.DataFrame(stage_rows).to_csv(stage_path, index=False)
        pd.DataFrame(item_rows).to_csv(result_path, index=False)
        summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

        immediate = summary["immediate_jol"]
        delayed = summary["delayed_jol"]
        _show_screen(
            bank=bank,
            win=win,
            kb=kb,
            triggers=triggers,
            settings=settings,
            stim_id="good_bye",
            phase="good_bye",
            format_values={
                "immediate_recall": _metric(immediate["recall_rate"], percent=True),
                "delayed_recall": _metric(delayed["recall_rate"], percent=True),
                "immediate_calibration": _metric(immediate["absolute_calibration_error"]),
                "delayed_calibration": _metric(delayed["absolute_calibration_error"]),
                "immediate_gamma": _metric(immediate["resolution_gamma"]),
                "delayed_gamma": _metric(delayed["resolution_gamma"]),
            },
        )

        triggers.send(settings.triggers.get("experiment_end"))
        triggers.close()
        win.close()
        core.quit()


def main() -> None:
    run(
        parse_task_run_options(
            task_root=Path(__file__).resolve().parent,
            description="Run the Judgment of Learning task",
            default_config_by_mode=DEFAULT_CONFIG_BY_MODE,
            modes=MODES,
        )
    )


if __name__ == "__main__":
    main()
