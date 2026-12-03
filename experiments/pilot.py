"""Register the solo Scrabble referee and run a sequential three-game evaluation."""
import argparse
import os
import time
from pathlib import Path

from trajectory import BenchmarkSpec, Client, TaskSpec
from trajectory.lib import DockerfileBuild, push
from trajectory.lib.platform_links import PlatformLinks

ROOT = Path(__file__).resolve().parents[1]
AGENT = "agt_d9ecd8a42f4443f2be9c817912eba50a"
NAME = "solo-scrabble-sequential-8turn-v1"
MODEL = "Qwen/Qwen3.6-35B-A3B"
LINKS = PlatformLinks("pauline", platform_url="https://platform.trajectory.ai")


def connect():
    os.environ["TRAJECTORY_BASE_URL"] = "https://api.trajectory.ai"
    os.environ["TRAJECTORY_PROFILE"] = "setup-pauline-api-trajectory-ai"
    client = Client()
    if client.organizations.retrieve_current()["organization_key"] != "pauline":
        raise RuntimeError("Expected organization pauline")
    return client


def run(strategy=False,fullbag=False):
    name = 'solo-scrabble-legal-strategy-v2-1' if strategy else NAME
    entry = 'strategy.py' if strategy else 'harness.py'
    task_name = 'nine-game-strategy' if strategy else 'three-game-series'
    if fullbag:
        name,entry,task_name = "solo-scrabble-full-bag-v1","fullbag.py","single-continuous-game"
    c = connect()
    matches = [b for b in c.benchmarks.list(search=name, latest_only=False)
               if b.name == name and b.agent_id == AGENT]
    if len(matches) > 1:
        raise ValueError(f"Multiple matching specs: {[b.bench_id for b in matches]}")
    if matches:
        bid = matches[0].bench_id
    else:
        spec = BenchmarkSpec(name=name, description="One continuous 100-tile solo game." if fullbag else "Nine paired legal-menu games, primary endpoint on six fresh bags." if strategy else "One solo player; three successive eight-turn games, public-domain ENABLE dictionary, sum of placement points.",
                             runtime=DockerfileBuild("Dockerfile"),
                             tasks=[TaskSpec(name=task_name, split="test", run_command=f"python /app/{entry}")])
        bid = push(c, spec, agent_id=AGENT, root=ROOT/"runtime", build_images=False).bench_id
    print("SPEC", bid, LINKS.spec(AGENT,bid), flush=True)
    if not c.benchmarks.retrieve_readiness(bid).ready:
        c.benchmarks.images.build(bid)
    while True:
        images = list(c.benchmarks.images.list(bid))
        if images and all(i.build_status not in {"building","pending","queued",None} for i in images):
            break
        time.sleep(6)
    ready = c.benchmarks.retrieve_readiness(bid)
    print("READY", ready.ready, [i.build_status for i in images], len(list(c.benchmarks.tasks.list(bid))), flush=True)
    if not ready.ready:
        raise RuntimeError("Spec is unready")
    run = c.evals.create(bench_id=bid, base_model_slug=MODEL,
        options=dict(val_num_tasks=1, val_trajectories_per_task=1, reasoning_effort="off",
                     max_output_tokens_per_turn=1024 if fullbag or strategy else 80, max_turns_per_trajectory=400 if fullbag or strategy else 150, trajectory_timeout_seconds=3600 if fullbag or strategy else 2700),
        idempotency_key="solo-scrabble-pilot-"+bid, display_name="Solo Scrabble · continuous full bag" if fullbag else "Solo Scrabble · legal choices · revised reply protocol" if strategy else "Solo Scrabble · Qwen · three sequential games")
    print("RUN", run.eval_run_id, LINKS.evaluation(run.eval_run_id), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--strategy",action="store_true")
    parser.add_argument("--full-bag",action="store_true")
    args=parser.parse_args()
    run(args.strategy,args.full_bag)
