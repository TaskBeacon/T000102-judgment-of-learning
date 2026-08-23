from __future__ import annotations

import math
import random
import re
from dataclasses import asdict, dataclass
from typing import Any, Iterable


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
    for row in stage_rows:
        if bool(row.get("is_practice")) or not str(row.get("pair_id", "")).startswith("b"):
            continue
        pair_id = str(row["pair_id"])
        item = items.setdefault(
            pair_id,
            {
                "pair_id": pair_id,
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
        if row.get("stage") == "jol":
            item.update(
                jol_key=row.get("response_key", ""),
                jol_percent=row.get("jol_percent"),
                jol_probability=(
                    float(row["jol_percent"]) / 100.0 if row.get("jol_percent") is not None else None
                ),
                jol_rt=row.get("response_rt"),
                jol_timeout=bool(row.get("timed_out")),
            )
        elif row.get("stage") == "recall":
            item.update(
                recall_response=row.get("response_text", ""),
                recall_rt=row.get("response_rt"),
                recall_correct=bool(row.get("response_correct")),
                recall_timeout=bool(row.get("timed_out")),
            )

    reduced = list(items.values())
    reduced.sort(key=lambda row: (int(row["source_block"]), int(row["source_position"])))
    for item in reduced:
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
    recall_rate = sum(bool(item.get("recall_correct")) for item in items) / len(items) if items else 0.0
    mean_jol = (
        sum(float(item["jol_probability"]) for item in judged) / len(judged) if judged else None
    )
    signed_bias = None if mean_jol is None else mean_jol - recall_rate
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

