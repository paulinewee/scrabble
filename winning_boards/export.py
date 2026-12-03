"""Verify whole-game scores and save matched evaluations, including unfinished games in the standard replay format."""
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from prepare import HERE, ROOT, TEST_SEEDS
from run import MODEL
from experiments.pilot import LINKS, connect
from replays.library import check_openplay, save
from replays.review import payload
from replays.conversations import read_calls


def export(stage):
    report = json.loads((HERE / "results.json").read_bytes())
    client = connect()
    if stage == "oneUpdate":
        rid = "evr_5f76468d950242a983435c080b5828cd"
        bid = "bm_113411639f92426e8917f30254f1137c"
    elif stage == "game3Replay":
        replay = json.loads((HERE / "game3_replay.json").read_bytes())
        rid, bid = replay["id"], replay["spec"]
    else:
        rid = report[stage]["id"]
        bid = report["spec"]
    run = client.evals.runs.retrieve(rid)
    spec = client.benchmarks.retrieve(bid).name
    tasks = {t.task_id: t for t in client.benchmarks.tasks.list(bid) if t.split == "test"}
    original = {r["bag"]: r for r in json.loads((HERE / "games.json").read_bytes()) if r["variant"] == "base"} if (HERE / "games.json").exists() else {}
    def download(t):
        bag = 1 + TEST_SEEDS.index(int(tasks[t.task_id].env_vars["SEED"]))
        tid = t.trajectory_id
        folder = ROOT / "results" / tid
        native = client.trajectories.retrieve(tid, include_reward_components=True)
        component = next((r.value for r in native.reward_components or [] if r.name == "final_points"), None)
        turns, summary = [], None
        for ev in client.trajectories.list_events(tid):
            if ev.event_id.startswith("g1-t"):
                row = payload(ev.event, "outcome").copy()
                row["game"] = bag
                turns.append(row)
            elif ev.event_id == "series-result":
                summary = payload(ev.event, "end_condition").copy()
                summary["bag"] = bag
        turns.sort(key=lambda row: row["turn"])
        ending = native.termination_reason
        if ending == "ENV_DONE":
            assert summary and summary["total"] == component
        else:
            assert component is None
        check_openplay(turns, summary, bag, TEST_SEEDS)
        link = LINKS.evaluation(rid, trajectory_id=tid)
        conversation = read_calls(client, tid, bag)
        save(folder / "conversation.json", dict(conversation, finished=bool(ending)))
        save(folder / "moves.json", dict(run_id=rid, trajectory_id=tid, link=link,
            bag=bag, turns=turns, summary=summary, notes={}, ending=ending))
        state = turns[-1]["after"] if turns else {}
        comparison = {}
        if stage == "game3Replay":
            assert bag == 3 and run.parent_checkpoint_id == report["training"]["checkpoint"]
            comparison["retry_for"] = report["trained"]["id"]
        # This preview counts its last verified board. Keep the referee's native grade separate.
        if stage == "oneUpdate" and bag == 1 and ending == "TRUNCATION" and turns:
            comparison["score_at_cutoff"] = state["total"]
        if stage != "base" and bag in original:
            baseline = json.loads((ROOT / "results" / original[bag]["trajectory_id"] / "moves.json").read_bytes())["turns"]
            if 0 < len(turns) <= len(baseline):
                comparison["original_at_turn"] = baseline[len(turns)-1]["after"]["total"]
            if len(turns) >= 20 and len(baseline) >= 20:
                comparison.update(turn20_score=turns[19]["after"]["total"], turn20_original=baseline[19]["after"]["total"])
        return dict(**comparison, observed_at=datetime.now(timezone.utc).isoformat(), run_id=rid, trajectory_id=tid, spec=spec, name=run.display_name,
            model=MODEL, variant="trained" if stage == "game3Replay" else stage, bag=bag, created=run.created_at.isoformat(), limits=run.options.model_dump(exclude_none=True),
            status=run.status, ending=ending, recorded=len(turns), points=component,
            visible_score=state.get("total"), visible_tiles=len(state.get("board", {})),
            placed=len(state.get("board", {})), end_condition=(summary or {}).get("end_condition"),
            bingos=sum(bool(r["outcome"].get("bingo")) for r in turns),
            training_url=report["training"]["url"], checkpoint=run.parent_checkpoint_id,
            comparison_url=report.get("comparison"))
    attempts = list(client.trajectories.list(eval_run_id=rid))
    with ThreadPoolExecutor(max_workers=3) as pool:
        rows = sorted(pool.map(download, attempts), key=lambda r: r["bag"])
    bags = [r["bag"] for r in rows]
    expected = {"oneUpdate": [1], "game3Replay": [3]}.get(stage, list(range(1, len(TEST_SEEDS)+1)))
    assert len(set(bags)) == len(bags) and set(bags) <= set(expected)
    if run.status == "completed":
        assert bags == expected
    return rows


if __name__ == "__main__":
    import sys
    path = HERE / "games.json"
    records = json.loads(path.read_bytes()) if path.exists() else []
    stages = ["base", "oneUpdate", "trained"]
    if (HERE / "game3_replay.json").exists():
        stages.append("game3Replay")
    for stage in sys.argv[1:] or stages:
        fresh = export(stage)
        if fresh:
            ids = {r["trajectory_id"] for r in fresh}
            records = [r for r in records if r["trajectory_id"] not in ids] + fresh
            save(path, records)
            print(stage, [(r["bag"], r["points"], r["bingos"]) for r in fresh], flush=True)
