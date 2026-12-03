"""Register the exact training data, referee and three held-out orders as one version."""
import hashlib
import json
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

from prepare import HERE, ROOT, TEST_SEEDS
from experiments.pilot import AGENT, LINKS, connect
from trajectory import BenchmarkSpec, TaskSpec
from trajectory.lib import DockerfileBuild, push


def register(client):
    cases = json.loads((HERE / "cases.json").read_bytes())
    with TemporaryDirectory() as temp:
        folder = Path(temp)
        for filename in ("game.py", "coach.py", "strategy.py", "fullbag.py", "openplay.py",
                         "permissive.py", "harness.py", "enable1.txt"):
            shutil.copyfile(ROOT / "runtime" / filename, folder / filename)
        shutil.copyfile(HERE / "experiment.py", folder / "experiment.py")
        for filename in ("Dockerfile", "cases.json"):
            shutil.copyfile(HERE / filename, folder / filename)
        digest = hashlib.sha256(json.dumps(TEST_SEEDS).encode())
        for file in sorted(folder.iterdir()):
            digest.update(file.name.encode() + b"\0" + file.read_bytes())
        name = "solo-scrabble-winning-boards-" + digest.hexdigest()[:10]
        matches = [b for b in client.benchmarks.list(search=name) if b.name == name and b.agent_id == AGENT]
        if matches:
            bid = matches[0].bench_id
        else:
            tasks = [TaskSpec(name=key, split="train", env_vars={"CASE": key},
                              run_command="python /app/experiment.py") for key in cases]
            tasks.extend(TaskSpec(name=f"fresh-bag-{i}", split="test", env_vars={"SEED": str(seed)},
                                  run_command="python /app/experiment.py") for i, seed in enumerate(TEST_SEEDS, 1))
            spec = BenchmarkSpec(name=name, description="Imitate moves from fifteen winning Scrabble boards. Evaluate by playing three unseen bags to completion.", runtime=DockerfileBuild("Dockerfile"), tasks=tasks)
            bid = push(client, spec, agent_id=AGENT, root=folder, build_images=False).bench_id
        print("Spec", bid, LINKS.spec(AGENT, bid), flush=True)
        if not client.benchmarks.retrieve_readiness(bid).ready:
            from time import sleep
            images = list(client.benchmarks.images.list(bid))
            if not any(i.build_status in ("queued", "building") for i in images):
                client.benchmarks.images.build(bid)
            while not client.benchmarks.retrieve_readiness(bid).ready:
                if any(i.build_status in ("failed", "error") for i in client.benchmarks.images.list(bid)):
                    raise RuntimeError("Image build failed for " + bid)
                sleep(5)
        return bid


if __name__ == "__main__":
    register(connect())
