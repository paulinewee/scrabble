"""Repeat the published ten-player leaderboard on five new, fixed tile orders."""
import time

from trajectory import RateLimitError

from experiments.retry_unfinished import ensure_ready, connect, LINKS
from openplay import MODELS
from permissive import LIMITS, RETRY_LIMITS

NAME = "solo-scrabble-permissive-full-bag-new-orders"
BAGS = (1, 2, 3, 4, 5)
QWEN = "Qwen/Qwen3.6-35B-A3B"
SHORT_REPLY_MODELS = {"anthropic/claude-opus-5.5", QWEN}
PLAYERS = (*MODELS, QWEN, "thinkingmachines/Inkling-2-Mini", "thinkingmachines/Inkling-2-Small")


def submit(client, **kwargs):
    while True:
        try:
            return client.evals.create(**kwargs)
        except RateLimitError as exc:
            if "concurrency_limit_exceeded" not in str(exc):
                raise
            time.sleep(15)


def main(extra=False):
    bags = (6, 7, 8, 9, 10) if extra else BAGS
    client = connect()
    catalog = {m.base_model_slug: m for m in client.evals.list_models().items}
    ceiling = 0.028  # Five Jev games, billed separately through the decision interface.
    for slug in PLAYERS:
        inputs, outputs, _ = RETRY_LIMITS if slug in SHORT_REPLY_MODELS or (extra and slug=="z-ai/glm-5.3") else LIMITS
        price = catalog[slug].pricing
        ceiling += len(BAGS) * (inputs * price.input + outputs * price.output) / 1e6
    if ceiling > (105.81 if extra else 114.30):
        raise ValueError(f"Model-token ceiling exceeds approval: ${ceiling:.2f}")
    print(f"Model-token ceiling including Jev: ${ceiling:.4f}", flush=True)

    for mode in (["standard", "short", "digit"] if extra else ["standard", "short"]):
        short = mode != "standard"
        _, outputs, reply = RETRY_LIMITS if short else LIMITS
        bid = ensure_ready(
            client, bags, NAME + ("-games-6-10" if extra else "") + ("-"+mode if short else ""),
            "Repeat the multiple-choice tournament on five new fixed tile orders.",
            command="python /app/openplay.py --permissive --new-orders" + (" --digit-only" if mode=="digit" else " --retry-choices" if short else ""),
        )
        existing = {r.base_model_slug: r for r in client.evals.runs.list(bid)}
        for slug in PLAYERS:
            player_mode = "digit" if extra and slug=="z-ai/glm-5.3" else "short" if slug in SHORT_REPLY_MODELS else "standard"
            if player_mode != mode:
                continue
            run = existing.get(slug) or submit(
                client, bench_id=bid, base_model_slug=slug,
                display_name="New tile orders · " + catalog[slug].model_name,
                idempotency_key=bid + "-" + slug.replace("/", "-"),
                options=dict(
                    val_num_tasks=len(BAGS), val_trajectories_per_task=1,
                    val_max_concurrent_trajectories=len(BAGS), reasoning_effort="off" if slug == QWEN else "low",
                    max_output_tokens_per_turn=reply, max_output_tokens_per_trajectory=outputs,
                    max_turns_per_trajectory=500, trajectory_timeout_seconds=5400,
                ),
            )
            print("RUN", slug, run.eval_run_id, LINKS.evaluation(run.eval_run_id), flush=True)


if __name__ == "__main__":
    import sys
    main("--extra" in sys.argv)
