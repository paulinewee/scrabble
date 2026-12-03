# /// script
# requires-python = ">=3.11"
# dependencies = ["trajectory-sdk==0.11.5"]
# ///
"""Run with uv run experiments/jev_vs_greedy.py to use the decision SDK in isolation."""
import sys
from decimal import Decimal
from pathlib import Path

# uv executes this standalone script with its pinned SDK.
if __name__ == "__main__" and not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from experiments.catalog_comparison import BAGS
from experiments.retry_unfinished import ensure_ready, connect, LINKS
from permissive import RETRY_LIMITS

NAME = "solo-scrabble-permissive-full-bag-jev-decision-v1"
MODEL = "typesafe/jev-1.14"


def main(retry=False):
    bags = (1,) if retry else BAGS
    name = NAME+"-retry-1-games-1" if retry else NAME
    client = connect()
    price = next(m.pricing for m in client.evals.list_models().items if m.base_model_slug == MODEL)
    inputs, outputs, reply = RETRY_LIMITS
    ceiling = len(bags) * (inputs * Decimal(str(price.input)) + outputs * Decimal(str(price.output))) / 1_000_000
    if ceiling > len(bags)*Decimal("0.00546"):
        raise RuntimeError(f"Jev pricing exceeds the five-game budget: ${ceiling}")
    bid = ensure_ready(client, bags, name, "Jev chooses legal moves on the five greedy reference tile orders, with visible output budgets and labeled random fallbacks.",
                       command="python /app/jev_decision.py", decision=True)
    runs = [r for r in client.evals.runs.list(bid) if r.base_model_slug == MODEL]
    if len(runs) > 1:
        raise RuntimeError("More than one Jev evaluation already exists.")
    run = runs[0] if runs else client.evals.create(
        bench_id=bid, base_model_slug=MODEL, display_name="Jev 1.14 vs greedy",
        idempotency_key=f"jev-greedy-{bid}", options=dict(
            val_num_tasks=len(bags), val_trajectories_per_task=1, val_max_concurrent_trajectories=len(bags),
            max_output_tokens_per_turn=reply, max_output_tokens_per_trajectory=outputs,
            max_turns_per_trajectory=500, trajectory_timeout_seconds=5400))
    print("RUN", run.eval_run_id, LINKS.evaluation(run.eval_run_id), flush=True)


if __name__ == "__main__":
    import argparse
    cli = argparse.ArgumentParser()
    cli.add_argument("--retry-game-one", action="store_true")
    main(cli.parse_args().retry_game_one)
