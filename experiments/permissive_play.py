"""Launch a one-game pilot, then the three five-game evaluations after pilot verification."""
import sys
from experiments.catalog_comparison import MODELS, BAGS
from experiments.retry_unfinished import ensure_ready, connect, LINKS
from permissive import RETRY_LIMITS as LIMITS

NAME = "solo-scrabble-permissive-full-bag-v3"
PILOT = "Permissive Play · diagnostic"
CAP = 6.77


def main(batch):
    client = connect()
    catalog = {m.base_model_slug: m for m in client.evals.list_models().items}
    inputs, outputs, reply = LIMITS
    bound = sum((inputs*catalog[m].pricing.input + outputs*catalog[m].pricing.output)
                * (len(BAGS) + int(m == MODELS[0])) / 1e6 for m in MODELS)
    if bound > CAP:
        raise RuntimeError(f"Pilot and batch model-token bound ${bound:.2f} exceeds ${CAP}.")
    print(f"Pilot plus batch model-token bound: ${bound:.4f}", flush=True)
    bid = ensure_ready(client, BAGS, NAME, "Permissive Play: visible output allowances and labeled random moves at the output limit on five matched bags.",
                       command="python /app/openplay.py --permissive --random-on-output-limit")
    existing = {r.display_name:r for r in client.evals.runs.list(bid)}
    if batch:
        pilot = existing.get(PILOT)
        if not pilot or pilot.status != "completed":
            raise RuntimeError("Pilot must finish before the batch.")
        traces = list(client.trajectories.list(eval_run_id=pilot.eval_run_id))
        if len(traces)!=1 or traces[0].termination_reason!="ENV_DONE":
            raise RuntimeError("Pilot did not reach a normal game ending.")
        record = client.trajectories.retrieve(traces[0].trajectory_id, include_reward_components=True)
        if not any(c.name=="final_points" and c.value>0 for c in record.reward_components or []):
            raise RuntimeError("Pilot did not report a positive native score.")
    for model in MODELS if batch else MODELS[:1]:
        name = "Permissive Play · "+catalog[model].model_name if batch else PILOT
        n = len(BAGS) if batch else 1
        run = existing.get(name) or client.evals.create(bench_id=bid,base_model_slug=model,display_name=name,
            idempotency_key=f"permissive-{bid}-{model.replace('/','-')}-{n}",
            options=dict(val_num_tasks=n,val_trajectories_per_task=1,val_max_concurrent_trajectories=n,
                         reasoning_effort="low",max_output_tokens_per_turn=reply,max_output_tokens_per_trajectory=outputs,
                         max_turns_per_trajectory=500,trajectory_timeout_seconds=5400))
        print("RUN", model, run.eval_run_id, LINKS.evaluation(run.eval_run_id), flush=True)


if __name__=="__main__":
    main("--batch" in sys.argv)
