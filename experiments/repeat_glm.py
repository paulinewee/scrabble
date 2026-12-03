"""Replay interrupted tournament games with an explicit single-digit reply rule."""
from experiments.repeat_tournament import BAGS, NAME, LINKS, connect, ensure_ready, submit
from permissive import RETRY_LIMITS

MODEL = "z-ai/glm-5.3"


def main(launch=False, model_slug=MODEL, bags=BAGS, cap=5.64):
    spec = NAME + "-full-bag-retry-digit-games-" + "-".join(map(str, bags))
    client = connect()
    bid = ensure_ready(
        client, bags, spec, "The player replays the same tile orders with a one-digit instruction on every turn.",
        command="python /app/openplay.py --permissive --new-orders --digit-only",
    )
    if not launch:
        return
    model = next(m for m in client.evals.list_models().items if m.base_model_slug == model_slug)
    inputs, outputs, reply = RETRY_LIMITS
    if len(bags) * (model.pricing.input * inputs + model.pricing.output * outputs) / 1e6 > cap:
        raise ValueError("Model prices exceed the retry budget.")
    existing = [r for r in client.evals.runs.list(bid) if r.base_model_slug == model_slug]
    run = existing[0] if existing else submit(
        client, bench_id=bid, base_model_slug=model_slug, display_name=model.model_name+" · single-digit retry",
        idempotency_key=bid+"-glm-digit" if model_slug==MODEL else bid+"-"+model_slug.replace("/","-")+"-digit", options=dict(
            val_num_tasks=len(bags), val_trajectories_per_task=1, val_max_concurrent_trajectories=len(bags),
            reasoning_effort="low", max_output_tokens_per_turn=reply, max_output_tokens_per_trajectory=outputs,
            max_turns_per_trajectory=500, trajectory_timeout_seconds=5400,
        ),
    )
    print("RUN",run.eval_run_id,LINKS.evaluation(run.eval_run_id),flush=True)


if __name__ == "__main__":
    import sys
    if "--missing" in sys.argv:
        main("--launch" in sys.argv, "moonshotai/kimi-k3", (5,6,8,9,10), 8.34)
        main("--launch" in sys.argv, "thinkingmachines/Inkling-2-Mini", (6,), 0.06)
    else:
        main("--launch" in sys.argv)
