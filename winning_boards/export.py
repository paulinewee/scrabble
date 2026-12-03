"""Verify whole-game scores and save the two matched evaluations in the standard replay format."""
import json
from concurrent.futures import ThreadPoolExecutor
from prepare import HERE, ROOT, TEST_SEEDS
from run import GAMES, MODEL
from pilot import LINKS, connect
from library import check_openplay, save
from review import payload
from conversations import read_calls


def export(stage):
    report = json.loads((HERE / "results.json").read_bytes())
    client = connect()
    rid = report[stage]["id"]
    run = client.evals.runs.retrieve(rid)
    if run.status != "completed":
        return []
    spec = client.benchmarks.retrieve(report["spec"]).name
    tasks = {t.task_id: t for t in client.benchmarks.tasks.list(report["spec"]) if t.split == "test"}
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
        if t.termination_reason == "ENV_DONE":
            assert summary and summary["total"] == component
        else:
            assert component is None
        check_openplay(turns, summary, bag, TEST_SEEDS)
        link = LINKS.evaluation(rid, trajectory_id=tid)
        conversation = read_calls(client, tid, bag)
        save(folder / "conversation.json", dict(conversation, finished=True))
        save(folder / "moves.json", dict(run_id=rid, trajectory_id=tid, link=link,
            bag=bag, turns=turns, summary=summary, notes={}, ending=t.termination_reason))
        state = turns[-1]["after"] if turns else {}
        return dict(run_id=rid, trajectory_id=tid, spec=spec, name=run.display_name,
            model=MODEL, variant=stage, bag=bag, created=run.created_at.isoformat(), limits=GAMES,
            status=run.status, ending=t.termination_reason, recorded=len(turns), points=component,
            visible_score=state.get("total"), visible_tiles=len(state.get("board", {})),
            placed=len(state.get("board", {})), end_condition=(summary or {}).get("end_condition"),
            bingos=sum(bool(r["outcome"].get("bingo")) for r in turns),
            training_url=report["training"]["url"], checkpoint=report["training"].get("checkpoint"),
            comparison_url=report.get("comparison"))
    attempts = list(client.trajectories.list(eval_run_id=rid))
    with ThreadPoolExecutor(max_workers=3) as pool:
        rows = sorted(pool.map(download, attempts), key=lambda r: r["bag"])
    assert [r["bag"] for r in rows] == list(range(1, len(TEST_SEEDS)+1))
    return rows


if __name__ == "__main__":
    import sys
    path = HERE / "games.json"
    records = json.loads(path.read_bytes()) if path.exists() else []
    for stage in sys.argv[1:] or ["base", "trained"]:
        fresh = export(stage)
        if fresh:
            records = [r for r in records if r["variant"] != stage] + fresh
            save(path, records)
            print(stage, [(r["bag"], r["points"], r["bingos"]) for r in fresh], flush=True)
