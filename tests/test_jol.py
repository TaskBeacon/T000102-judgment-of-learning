import itertools
import pathlib

import pytest
import yaml

from src.utils import (
    generate_session_plan, goodman_kruskal_gamma, recall_is_correct,
    reduce_item_rows, summarize_items, validate_profile,
)

ROOT = pathlib.Path(__file__).resolve().parents[1]


def config(suffix=""):
    return yaml.safe_load((ROOT / "config" / f"config{suffix}.yaml").read_text("utf8"))


@pytest.mark.parametrize("suffix,mode", [
    ("", "human"), ("_qa", "qa"), ("_sampler_sim", "sim"), ("_scripted_sim", "sim"),
])
def test_profiles(suffix, mode):
    raw = config(suffix)
    validate_profile(raw, mode)
    assert raw["triggers"] == config()["triggers"]
    for other in {"human", "qa", "sim"} - {mode}:
        with pytest.raises(ValueError):
            validate_profile(raw, other)
    raw["task"]["filler_trials"] = 1
    with pytest.raises(ValueError):
        validate_profile(raw, mode)


def test_full_protocol_and_materials():
    words = yaml.safe_load((ROOT / "assets/word_pairs.yaml").read_text("utf8"))
    pairs = words["practice"] + words["scored"]
    assert len({cue for cue, _ in pairs}) == len(pairs) == 66
    assert all(len(target) >= 3 and target.isalpha() for _, target in pairs)
    task = config()["task"]

    def plan(seed):
        return generate_session_plan(
            practice_pairs=words["practice"], scored_pairs=words["scored"],
            practice_count=6, scored_count=60, pairs_per_block=30,
            filler_trials=120, filler_keys=task["filler_keys"], seed=seed,
        )

    assert plan(15) == plan(15) != plan(16)
    for seed in range(32):
        p = plan(seed)
        assert len(p["practice"]) == 12
        assert len(p["study_blocks"]) == 2
        for block in p["study_blocks"]:
            study = [s for s in block if s.stage == "study"]
            assert len(study) == 30
            assert sum(s.jol_timing == "immediate_jol" for s in study) == 15
            assert max(len(list(g)) for _, g in itertools.groupby(study, lambda s: s.jol_timing)) <= 3
            for item in study:
                linked = [i for i, stage in enumerate(block) if stage.pair_id == item.pair_id]
                a, b = linked
                assert block[b].stage == "jol"
                assert b == a + 1 if item.jol_timing == "immediate_jol" else b - a - 1 >= 10
        assert len({s.pair_id for s in p["recall"]}) == len(p["recall"]) == 60
        for index, item in enumerate(p["recall"]):
            assert item.source_block == index // 30 + 1
            assert (item.source_position - 1) // 10 == index % 30 // 10
        assert len(p["filler"]) == 120
        for item in p["filler"]:
            a, _, b, _, value = item.problem.split()
            assert int(a) + int(b) == int(value)
            assert item.correct_key == ("f" if int(value) % 2 else "j")


def stages():
    pair = dict(pair_id="b01_p01", subject_id=101, schedule_seed=9, run_mode="human",
                synthetic_fixture=False, source_position=1, source_block=1, cue="chair", target="moon",
                jol_timing="immediate_jol")
    return [
        dict(pair, stage="study", trial_id=3),
        dict(pair, stage="jol", trial_id=4, jol_percent=80, response_key="5"),
        dict(pair, stage="recall", trial_id=44, response_text="moo", response_rt=0.9,
             response_correct=True, timed_out=True),
    ]


def test_draft_and_submitted_response():
    assert recall_is_correct("M-OO ", "moon")
    assert not recall_is_correct("mo", "moon")
    rows = stages()
    item, = reduce_item_rows(rows)
    assert item["recall_draft"] == "moo" and item["recall_response"] == ""
    assert item["recall_rt"] is None and not item["recall_correct"]
    assert item["brier_component"] == pytest.approx(0.64)
    rows[-1]["timed_out"] = False
    item, = reduce_item_rows(rows)
    assert item["recall_correct"] and item["recall_response"] == "moo"
    assert item["brier_component"] == pytest.approx(0.04)
    assert (item["trial_id"], item["jol_trial_id"], item["recall_trial_id"]) == (3, 4, 44)


def test_reject_corrupt_joins():
    rows = stages()
    for invalid in [rows[:-1], rows + rows[:1], rows[:-1] + [dict(rows[-1], target="lake")]]:
        with pytest.raises(ValueError):
            reduce_item_rows(invalid)


def test_paired_bias_and_resolution():
    items = [
        dict(jol_probability=0.8, jol_percent=80, recall_correct=True, brier_component=0.04),
        dict(jol_probability=None, recall_correct=False, jol_timeout=True),
    ]
    summary = summarize_items(items)["overall"]
    assert summary["recall_rate"] == 0.5 and summary["judged_recall_rate"] == 1
    assert summary["signed_calibration_bias"] == pytest.approx(-0.2)
    assert summary["calibration_bins"]["80"] == {"n": 1, "actual_recall": 1}
    assert summary["resolution_gamma"] is None
    assert goodman_kruskal_gamma(items + [dict(jol_probability=0, recall_correct=False)]) == 1
    assert goodman_kruskal_gamma(items + [dict(jol_probability=1, recall_correct=False)]) == -1
    assert summarize_items([])["overall"]["recall_rate"] is None
