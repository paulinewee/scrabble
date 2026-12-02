"""Retry GLM on the repeat's five tile orders with an explicit single-digit reply rule."""
from repeat_tournament import BAGS, NAME, LINKS, connect, ensure_ready, submit
from permissive import RETRY_LIMITS

MODEL = "z-ai/glm-5.3"
SPEC = NAME + "-full-bag-retry-digit-games-1-2-3-4-5"


def main(launch=False):
    client = connect()
    bid = ensure_ready(
        client, BAGS, SPEC, "GLM replays the same tile orders with a one-digit instruction on every turn.",
        command="python /app/openplay.py --permissive --new-orders --digit-only",
    )
    if not launch:
        return
    model = next(m for m in client.evals.list_models().items if m.base_model_slug == MODEL)
    inputs, outputs, reply = RETRY_LIMITS
    if len(BAGS) * (model.pricing.input * inputs + model.pricing.output * outputs) / 1e6 > 5.64:
        raise ValueError("GLM prices exceed the retry budget.")
    existing = [r for r in client.evals.runs.list(bid) if r.base_model_slug == MODEL]
    run = existing[0] if existing else submit(
        client, bench_id=bid, base_model_slug=MODEL, display_name="GLM 5.3 · single-digit retry",
        idempotency_key=bid+"-glm-digit", options=dict(
            val_num_tasks=5, val_trajectories_per_task=1, val_max_concurrent_trajectories=5,
            reasoning_effort="low", max_output_tokens_per_turn=reply, max_output_tokens_per_trajectory=outputs,
            max_turns_per_trajectory=500, trajectory_timeout_seconds=5400,
        ),
    )
    print("RUN",run.eval_run_id,LINKS.evaluation(run.eval_run_id),flush=True)


if __name__ == "__main__":
    import sys
    main("--launch" in sys.argv)
