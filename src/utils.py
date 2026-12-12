from __future__ import annotations

import math
import random
import re
from dataclasses import asdict, dataclass
from typing import Any, Iterable


def validate_profile(raw: dict[str, Any], mode: str) -> None:
    flags = {k for k in ("qa", "sim") if k in raw}
    if flags != (set() if mode == "human" else {mode}) or "extends" in raw:
        raise ValueError("Choose a complete configuration matching the requested mode")
    task = raw["task"]
    counts = (6, 60, 30, 120) if mode == "human" else (2, 8, 4, 4)
    if tuple(task[k] for k in ("practice_pairs", "scored_pairs", "pairs_per_block", "filler_trials")) != counts:
        raise ValueError("Unexpected JOL schedule for this profile")
    if (task["total_trials"] != counts[1] or task["trial_per_block"] != counts[2]
            or task["total_blocks"] != 2 or task["filler_duration_s"] != counts[3] * task["filler_trial_duration_s"]):
        raise ValueError("Block or filler schedule is inconsistent")
    if (task["jol_keys"] != list("123456") or task["jol_values"] != list(range(0, 101, 20))
            or task["prefix_scoring_letters"] != 3 or task["submit_key"] != "return"
            or task["filler_keys"] != {"odd": "f", "even": "j"}):
        raise ValueError("Response mapping differs from the instructions")
    if mode == "human" and tuple(task[k] for k in (
        "study_duration_s", "jol_response_window_s", "filler_trial_duration_s", "recall_response_window_s"
    )) != (6, 8, 5, 12):
        raise ValueError("Human timing must follow the full protocol")


@dataclass(frozen=True)
class TrialSpec:
    stage: str
    condition_id: str
    pair_id: str
    cue: str = ""
    target: str = ""
    jol_timing: str = ""
    source_block: int = 0
    source_position: int = 0
    is_practice: bool = False
    problem: str = ""
    parity: str = ""
    correct_key: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _balanced_timing_sequence(count: int, rng: random.Random) -> list[str]:
    immediate = count // 2
    delayed = count - immediate
    pool = ["immediate_jol"] * immediate + ["delayed_jol"] * delayed
    for _ in range(2000):
        rng.shuffle(pool)
        if all(len(set(pool[index : index + 4])) > 1 for index in range(max(0, count - 3))):
            return list(pool)
    raise RuntimeError("Unable to produce a JOL timing sequence with no run longer than three")


def _study_jol_schedule(
    pairs: list[tuple[str, str]],
    *,
    source_block: int,
    rng: random.Random,
    is_practice: bool,
) -> tuple[list[TrialSpec], list[TrialSpec]]:
    timings = _balanced_timing_sequence(len(pairs), rng)
    items: list[TrialSpec] = []
    schedule: list[TrialSpec] = []
    prefix = "practice" if is_practice else f"b{source_block:02d}"

    for position, ((cue, target), timing) in enumerate(zip(pairs, timings), start=1):
        base = TrialSpec(
            stage="study",
            condition_id=timing,
            pair_id=f"{prefix}_p{position:02d}",
            cue=str(cue).lower(),
            target=str(target).lower(),
            jol_timing=timing,
            source_block=source_block,
            source_position=position,
            is_practice=is_practice,
        )
        items.append(base)
        schedule.append(base)
        if timing == "immediate_jol":
            schedule.append(TrialSpec(**{**base.to_dict(), "stage": "jol"}))

    delayed = [item for item in items if item.jol_timing == "delayed_jol"]
    group_size = max(1, math.ceil(len(delayed) / 3))
    for start in range(0, len(delayed), group_size):
        group = delayed[start : start + group_size]
        rng.shuffle(group)
        schedule.extend(TrialSpec(**{**item.to_dict(), "stage": "jol"}) for item in group)
    return schedule, items


def _filler_schedule(count: int, rng: random.Random, filler_keys: dict[str, str]) -> list[TrialSpec]:
    schedule: list[TrialSpec] = []
    for index in range(1, int(count) + 1):
        left = rng.randint(11, 79)
        right = rng.randint(3, 29)
        value = left + right
        parity = "even" if value % 2 == 0 else "odd"
        schedule.append(
            TrialSpec(
                stage="filler",
                condition_id=f"filler_{parity}",
                pair_id=f"filler_{index:03d}",
                problem=f"{left} + {right} = {value}",
                parity=parity,
                correct_key=str(filler_keys[parity]),
                source_position=index,
            )
        )
    return schedule


def generate_session_plan(
    *,
    practice_pairs: Iterable[Iterable[str]],
    scored_pairs: Iterable[Iterable[str]],
    practice_count: int,
    scored_count: int,
    pairs_per_block: int,
    filler_trials: int,
    filler_keys: dict[str, str],
    seed: int,
) -> dict[str, Any]:
    rng = random.Random(int(seed))
    practice_pool = [tuple(map(str, pair)) for pair in practice_pairs]
    scored_pool = [tuple(map(str, pair)) for pair in scored_pairs]
    if practice_count > len(practice_pool):
        raise ValueError("Not enough practice word pairs")
    if scored_count > len(scored_pool):
        raise ValueError("Not enough scored word pairs")
    if scored_count % pairs_per_block:
        raise ValueError("scored_count must be divisible by pairs_per_block")
    if pairs_per_block % 2:
        raise ValueError("pairs_per_block must be even for balanced JOL timing")

    rng.shuffle(practice_pool)
    rng.shuffle(scored_pool)
    practice_schedule, _ = _study_jol_schedule(
        practice_pool[:practice_count], source_block=0, rng=rng, is_practice=True
    )

    selected = scored_pool[:scored_count]
    study_blocks: list[list[TrialSpec]] = []
    all_items: list[TrialSpec] = []
    for block_index, start in enumerate(range(0, scored_count, pairs_per_block), start=1):
        schedule, items = _study_jol_schedule(
            selected[start : start + pairs_per_block],
            source_block=block_index,
            rng=rng,
            is_practice=False,
        )
        study_blocks.append(schedule)
        all_items.extend(items)

    recall: list[TrialSpec] = []
    for start in range(0, len(all_items), 10):
        group = list(all_items[start : start + 10])
        rng.shuffle(group)
        recall.extend(TrialSpec(**{**item.to_dict(), "stage": "recall"}) for item in group)

    return {
        "practice": practice_schedule,
        "study_blocks": study_blocks,
        "filler": _filler_schedule(filler_trials, rng, filler_keys),
        "recall": recall,
    }


def normalize_recall(value: Any) -> str:
    return re.sub(r"[^a-z]", "", str(value or "").strip().lower())


def recall_is_correct(response: Any, target: str, prefix_letters: int = 3) -> bool:
    response_norm = normalize_recall(response)
    target_norm = normalize_recall(target)
    width = max(1, int(prefix_letters))
    return len(response_norm) >= width and response_norm[:width] == target_norm[:width]


def reduce_item_rows(stage_rows: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    items: dict[str, dict[str, Any]] = {}
    seen: set[tuple[str, str]] = set()
    for row in stage_rows:
        if bool(row.get("is_practice")) or not str(row.get("pair_id", "")).startswith("b"):
            continue
        pair_id = str(row["pair_id"])
        stage = row["stage"]
        if (pair_id, stage) in seen or stage not in ("study", "jol", "recall"):
            raise ValueError(f"Repeated or invalid {stage} for {pair_id}")
        seen.add((pair_id, stage))
        item = items.setdefault(
            pair_id,
            {
                "pair_id": pair_id,
                **{field: row[field] for field in ("subject_id", "schedule_seed", "run_mode", "synthetic_fixture")},
                "condition_id": row.get("jol_timing"),
                "jol_timing": row.get("jol_timing"),
                "source_block": row.get("source_block"),
                "source_position": row.get("source_position"),
                "cue": row.get("cue"),
                "target": row.get("target"),
                "jol_key": "",
                "jol_percent": None,
                "jol_probability": None,
                "jol_rt": None,
                "jol_timeout": True,
                "recall_response": "",
                "recall_rt": None,
                "recall_correct": False,
                "recall_timeout": True,
            },
        )
        if any(item[k] != row[k] for k in ("subject_id", "schedule_seed", "run_mode", "synthetic_fixture",
                                          "cue", "target", "jol_timing", "source_block", "source_position")):
            raise ValueError(f"Mismatched presentations for {pair_id}")
        if stage == "study":
            item["trial_id"] = row["trial_id"]
        elif stage == "jol":
            item.update(
                jol_trial_id=row["trial_id"],
                jol_key=row.get("response_key", ""),
                jol_percent=row.get("jol_percent"),
                jol_probability=(
                    float(row["jol_percent"]) / 100.0 if row.get("jol_percent") is not None else None
                ),
                jol_rt=row.get("response_rt"),
                jol_timeout=bool(row.get("timed_out")),
            )
        elif row.get("stage") == "recall":
            timed_out = bool(row.get("timed_out"))
            item.update(
                recall_trial_id=row["trial_id"],
                recall_response="" if timed_out else row.get("response_text", ""),
                recall_draft=row.get("response_text", "") if timed_out else "",
                recall_rt=None if timed_out else row.get("response_rt"),
                recall_correct=not timed_out and bool(row.get("response_correct")),
                recall_timeout=timed_out,
            )

    reduced = list(items.values())
    reduced.sort(key=lambda row: (int(row["source_block"]), int(row["source_position"])))
    for item in reduced:
        if not all(k in item for k in ("trial_id", "jol_trial_id", "recall_trial_id")):
            raise ValueError(f"Incomplete presentations for {item['pair_id']}")
        probability = item.get("jol_probability")
        outcome = 1.0 if item.get("recall_correct") else 0.0
        item["calibration_error"] = None if probability is None else float(probability) - outcome
        item["brier_component"] = None if probability is None else (float(probability) - outcome) ** 2
    return reduced


def goodman_kruskal_gamma(items: Iterable[dict[str, Any]]) -> float | None:
    usable = [item for item in items if item.get("jol_probability") is not None]
    concordant = 0
    discordant = 0
    for index, first in enumerate(usable):
        for second in usable[index + 1 :]:
            judgment_diff = float(first["jol_probability"]) - float(second["jol_probability"])
            outcome_diff = int(bool(first["recall_correct"])) - int(bool(second["recall_correct"]))
            product = judgment_diff * outcome_diff
            if product > 0:
                concordant += 1
            elif product < 0:
                discordant += 1
    denominator = concordant + discordant
    return None if denominator == 0 else (concordant - discordant) / denominator


def _summary(items: list[dict[str, Any]]) -> dict[str, Any]:
    judged = [item for item in items if item.get("jol_probability") is not None]
    recall_rate = sum(bool(item.get("recall_correct")) for item in items) / len(items) if items else None
    judged_recall = sum(bool(item["recall_correct"]) for item in judged) / len(judged) if judged else None
    mean_jol = (
        sum(float(item["jol_probability"]) for item in judged) / len(judged) if judged else None
    )
    signed_bias = None if mean_jol is None else mean_jol - judged_recall
    brier = (
        sum(float(item["brier_component"]) for item in judged) / len(judged) if judged else None
    )
    bins: dict[str, dict[str, Any]] = {}
    for value in (0, 20, 40, 60, 80, 100):
        bucket = [item for item in judged if item.get("jol_percent") == value]
        bins[str(value)] = {
            "n": len(bucket),
            "actual_recall": (
                sum(bool(item.get("recall_correct")) for item in bucket) / len(bucket) if bucket else None
            ),
        }
    return {
        "n_items": len(items),
        "n_judged": len(judged),
        "recall_rate": recall_rate,
        "judged_recall_rate": judged_recall,
        "mean_jol": mean_jol,
        "signed_calibration_bias": signed_bias,
        "absolute_calibration_error": None if signed_bias is None else abs(signed_bias),
        "brier_score": brier,
        "resolution_gamma": goodman_kruskal_gamma(items),
        "calibration_bins": bins,
        "jol_timeouts": sum(bool(item.get("jol_timeout")) for item in items),
        "recall_timeouts": sum(bool(item.get("recall_timeout")) for item in items),
    }


def summarize_items(items: Iterable[dict[str, Any]]) -> dict[str, Any]:
    rows = list(items)
    return {
        "overall": _summary(rows),
        "immediate_jol": _summary([row for row in rows if row.get("jol_timing") == "immediate_jol"]),
        "delayed_jol": _summary([row for row in rows if row.get("jol_timing") == "delayed_jol"]),
    }

