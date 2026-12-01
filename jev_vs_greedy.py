# /// script
# requires-python = ">=3.11"
# dependencies = ["trajectory-sdk==0.11.5"]
# ///
"""Run with uv run jev_vs_greedy.py to use the decision SDK in isolation."""
from decimal import Decimal
from catalog_comparison import BAGS
from retry_unfinished import ensure_ready, connect, LINKS
from permissive import RETRY_LIMITS

NAME = "solo-scrabble-permissive-full-bag-jev-decision-v1"
MODEL = "typesafe/jev-1.14"


def main():
    client = connect()
    price = next(m.pricing for m in client.evals.list_models().items if m.base_model_slug == MODEL)
    inputs, outputs, reply = RETRY_LIMITS
    ceiling = len(BAGS) * (inputs * Decimal(str(price.input)) + outputs * Decimal(str(price.output))) / 1_000_000
    if ceiling > Decimal("0.0273"):
        raise RuntimeError(f"Jev pricing exceeds the five-game budget: ${ceiling}")
    bid = ensure_ready(client, BAGS, NAME, "Jev chooses legal moves on the five greedy reference tile orders, with visible output budgets and labeled random fallbacks.",
                       command="python /app/jev_decision.py", decision=True)
    runs = [r for r in client.evals.runs.list(bid) if r.base_model_slug == MODEL]
    if len(runs) > 1:
        raise RuntimeError("More than one Jev evaluation already exists.")
    run = runs[0] if runs else client.evals.create(
        bench_id=bid, base_model_slug=MODEL, display_name="Jev 1.14 vs greedy",
        idempotency_key=f"jev-greedy-{bid}", options=dict(
            val_num_tasks=len(BAGS), val_trajectories_per_task=1, val_max_concurrent_trajectories=len(BAGS),
            max_output_tokens_per_turn=reply, max_output_tokens_per_trajectory=outputs,
            max_turns_per_trajectory=500, trajectory_timeout_seconds=5400))
    print("RUN", run.eval_run_id, LINKS.evaluation(run.eval_run_id), flush=True)


if __name__ == "__main__":
    main()
