"""Pilot, train, and compare the final checkpoint on three previously unseen full games."""
import json
import time

from register import register
from prepare import HERE, TEST_SEEDS
from experiment import grade, pick
from experiments.pilot import AGENT, LINKS, connect
from replays.review import payload

MODEL = "thinkingmachines/Inkling-2-Small"
STEPS = 6
PER_TURN = 32768
BUDGET_ATTEMPTS = 1024
DECISION = dict(reasoning_effort="minimal", temperature=1.0, max_output_tokens_per_turn=PER_TURN,
                max_output_tokens_per_trajectory=PER_TURN, max_turns_per_trajectory=4,
                trajectory_timeout_seconds=900)
GAMES = dict(reasoning_effort="minimal", temperature=0.0, max_output_tokens_per_turn=PER_TURN,
             max_output_tokens_per_trajectory=200000, max_turns_per_trajectory=80,
             trajectory_timeout_seconds=3600, val_max_concurrent_trajectories=3)
RESULTS = HERE / "results.json"


def save(data):
    tmp = RESULTS.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2) + "\n")
    tmp.replace(RESULTS)


def evaluation(client, bid, stage, checkpoint=None):
    pilot = stage == "pilot"
    opts = {**DECISION, "val_num_tasks": 1} if pilot else GAMES
    version = "decision-32k-v2" if pilot else "full-bag-v2"
    run = client.evals.create(bench_id=bid, base_model_slug=MODEL, display_name="Winning boards · " + stage + ("" if pilot else " · full bag"),
        **({"parent_checkpoint_id": checkpoint} if checkpoint else {}),
        task_split="train" if pilot else "test", options=opts,
        idempotency_key=f"{bid}-{MODEL.split('/')[-1]}-{stage}-{version}")
    print(stage, run.eval_run_id, LINKS.evaluation(run.eval_run_id), flush=True)
    return run.eval_run_id


def read_eval(client, bid, rid, pilot=False):
    while client.evals.runs.retrieve(rid).status not in ("completed", "failed", "cancelled"):
        time.sleep(10)
    tasks = {t.task_id: t for t in client.benchmarks.tasks.list(bid)}
    cases = json.loads((HERE / "cases.json").read_bytes()) if pilot else {}
    rows = []
    for t in client.trajectories.list(eval_run_id=rid):
        trajectory = client.trajectories.retrieve(t.trajectory_id, include_reward_components=True)
        rewards = {r.name: r.value for r in trajectory.reward_components or []}
        task = tasks[t.task_id]
        row = dict(task=task.label or task.task_id, ending=t.termination_reason, trajectory=t.trajectory_id,
                   url=LINKS.evaluation(rid, trajectory_id=t.trajectory_id))
        if not pilot:
            row["bag"] = TEST_SEEDS.index(int(task.env_vars["SEED"])) + 1
        last_turn = 0
        for event in client.trajectories.list_events(t.trajectory_id):
            if pilot and event.event_id == "choice":
                choice = payload(event.event, "answer")
                assert choice["finish"] == "stop" and choice["reply"].strip()
                case = cases[task.env_vars["CASE"]]
                assert pick(choice["reply"]) in {str(i) for i in range(1, case["options"] + 1)}
                expected = grade(choice["reply"], choice["finish"], case)[1]
                assert choice["score"] == expected == rewards["matches_winning_move"]
                row["matched"] = expected
            elif not pilot and event.event_id.startswith("g1-t"):
                turn = payload(event.event, "after")
                if turn["turn"] > last_turn:
                    last_turn = turn["turn"]
                    row["board"] = turn["after"]["board"]
            elif not pilot and event.event_id == "series-result":
                summary = payload(event.event, "end_condition")
                row.update(turns=summary["turns"], placed=summary["placed"], finish=summary["end_condition"])
                if "final_points" in rewards:
                    assert rewards["final_points"] == summary["total"] and t.termination_reason == "ENV_DONE"
                    row["points"] = summary["total"]
        rows.append(row)
    if pilot and not (len(rows) == 1 and rows[0].get("ending") == "ENV_DONE" and "matched" in rows[0]):
        raise RuntimeError(f"Pilot did not return a graded move: {rows}")
    return sorted(rows, key=lambda r: r["task"])


def main():
    client = connect()
    bid = register(client)
    summary = json.loads(RESULTS.read_bytes()) if RESULTS.exists() else {}
    if summary and (summary["spec"] != bid or summary["model"] != MODEL):
        raise RuntimeError("The saved run belongs to a different experiment")
    summary.update(spec=bid, model=MODEL, spec_url=LINKS.spec(AGENT, bid))
    pilot = evaluation(client, bid, "pilot")
    summary["pilot"] = dict(id=pilot, rows=read_eval(client, bid, pilot, pilot=True))
    save(summary)
    print("Pilot verified", summary["pilot"]["rows"], flush=True)
    base = evaluation(client, bid, "base")
    summary["base"] = dict(id=base, url=LINKS.evaluation(base))
    save(summary)
    run = client.training.create(bench_id=bid, base_model_slug=MODEL, display_name="Inkling 2 Small · winning Scrabble boards",
        idempotency_key=f"{bid}-inkling2small-six-steps-32k-v2",
        options={**DECISION, "num_steps": STEPS, "batch_size": 4, "group_size": 4,
                 "min_trajectories_per_group": 4, "max_concurrent_trajectories": 16, "learning_rate": 1e-5,
                 "lr_warmup_steps": 1, "val_interval_steps": 0})
    rid = run.training_run_id
    summary["training"] = dict(id=rid, url=LINKS.training(rid), per_turn=PER_TURN)
    save(summary)
    print("Training", rid, LINKS.training(rid), flush=True)
    last = None
    seen_steps, attempts_at_update = None, 0
    while True:
        progress = client.training.runs.progress(rid)
        attempts = list(client.trajectories.list(training_run_id=rid))
        status = (progress.status, progress.completed_steps, len(attempts))
        if status != last:
            print("Progress", *status, flush=True)
            last = status
        if progress.status in ("succeeded", "failed", "cancelled"):
            break
        if seen_steps != progress.completed_steps:
            seen_steps, attempts_at_update = progress.completed_steps, len(attempts)
        if (len(attempts) >= BUDGET_ATTEMPTS or len(attempts) - attempts_at_update >= 320) and progress.status in ("pending", "running"):
            print("Training attempt budget reached; cancelling", flush=True)
            client.training.runs.cancel(rid)
        time.sleep(12)
    steps = client.training.runs.list_step_summaries(rid).items
    summary["training"].update(status=progress.status, steps=progress.completed_steps, attempts=len(attempts),
        signal_groups=sum(s.used_groups or 0 for s in steps), no_signal_groups=sum(s.no_signal_groups or 0 for s in steps))
    save(summary)
    if progress.status != "succeeded" or progress.completed_steps != STEPS:
        summary["base"]["rows"] = read_eval(client, bid, base)
        save(summary)
        raise RuntimeError(f"Training {progress.status}: {progress.failure}")
    checkpoint = max(client.training.checkpoints.list(rid), key=lambda c: c.step_index)
    summary["training"]["checkpoint"] = checkpoint.checkpoint_id
    print("Checkpoint", checkpoint.checkpoint_id, flush=True)
    trained = evaluation(client, bid, "post-trained", checkpoint.checkpoint_id)
    summary["trained"] = dict(id=trained, url=LINKS.evaluation(trained))
    summary["comparison"] = LINKS.comparison(AGENT, bid, [base, trained])
    save(summary)
    for label, eid in (("base", base), ("trained", trained)):
        summary[label]["rows"] = read_eval(client, bid, eid)
        save(summary)
        print(label, [(r["task"], r.get("points"), r["ending"]) for r in summary[label]["rows"]], flush=True)


if __name__ == "__main__":
    main()
