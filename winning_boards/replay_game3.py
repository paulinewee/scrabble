"""Replay the interrupted third bag with the six-update checkpoint and more room to answer."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from trajectory import BenchmarkSpec, TaskSpec
from trajectory.lib import RuntimeRef, push

from run import GAMES, MODEL, RESULTS, TEST_SEEDS
from experiments.pilot import AGENT, LINKS, connect
from replays.library import save

RECEIPT = Path(__file__).with_name("game3_replay.json")
LIMITS = dict(GAMES, max_output_tokens_per_turn=131072, max_output_tokens_per_trajectory=512000,
              trajectory_timeout_seconds=7200, val_num_tasks=1, val_max_concurrent_trajectories=1)


def launch():
    report = json.loads(RESULTS.read_bytes())
    client = connect()
    source = next(t for t in client.benchmarks.tasks.list(report["spec"])
                  if t.split == "test" and t.env_vars.get("SEED") == str(TEST_SEEDS[2]))
    name = "solo-scrabble-winning-boards-third-bag-" + report["spec"][-10:]
    spec = BenchmarkSpec(name=name, description="Fresh Game 3 from the winning-boards study, with a larger reply allowance.",
                         runtime=RuntimeRef(source.runtime_id),
                         tasks=[TaskSpec(name=source.label, split=source.split, env_vars=source.env_vars,
                                         run_command=source.run_command)])
    matches = [s for s in client.benchmarks.list(search=name) if s.name == name and s.agent_id == AGENT]
    if matches:
        existing, = matches
        bid = existing.bench_id
    else:
        with TemporaryDirectory() as empty:
            bid = push(client, spec, agent_id=AGENT, root=Path(empty), build_images=False,
                       idempotency_key=name).bench_id
    task, = client.benchmarks.tasks.list(bid)
    assert client.benchmarks.retrieve_readiness(bid).ready
    assert (task.split, task.env_vars, task.runtime_id, task.run_command) == (
        source.split, source.env_vars, source.runtime_id, source.run_command)
    checkpoint = report["training"]["checkpoint"]
    run = client.evals.create(bench_id=bid, task_split="test", base_model_slug=MODEL,
                              parent_checkpoint_id=checkpoint, options=LIMITS,
                              display_name="Inkling 2 Small · after 6 updates · Game 3 · 131k reply",
                              idempotency_key=f"{bid}-{checkpoint}-game3-131k-512k")
    run = client.evals.runs.retrieve(run.eval_run_id)
    assert run.parent_checkpoint_id == checkpoint
    assert all(getattr(run.options, key) == value for key, value in LIMITS.items())
    rid = run.eval_run_id
    save(RECEIPT, dict(id=rid, spec=bid, source_task=source.task_id, task=task.task_id,
                       checkpoint=checkpoint, bag=3, seed=TEST_SEEDS[2], limits=LIMITS,
                       url=LINKS.evaluation(rid)))
    print(rid, LINKS.evaluation(rid), flush=True)


if __name__ == "__main__":
    launch()
