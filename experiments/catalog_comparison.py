"""Five matched solo games for the approved Inkling and DeepSeek base models."""
import argparse
import time
from trajectory import RateLimitError
from experiments.retry_unfinished import ensure_ready, connect, LINKS, RETRY_LIMITS

from openplay import EXTENDED_LIMITS

NAME="solo-scrabble-catalog-full-bag-v1"
MODELS=("thinkingmachines/Inkling-2-Small","thinkingmachines/Inkling-2-Mini","deepseek-ai/DeepSeek-V4.1-Flash")
BAGS=(1,2,3,4,5)


def main(extended=False, ceiling=6.77):
    client=connect()
    prices={r.base_model_slug:r for r in client.evals.list_models().items}
    input_cap,output_cap,turn_cap=EXTENDED_LIMITS if extended else RETRY_LIMITS
    bound=sum(len(BAGS)*(input_cap*prices[m].pricing.input+output_cap*prices[m].pricing.output)/1e6 for m in MODELS)
    if bound>ceiling:raise RuntimeError(f"Current model-token bound exceeds approval: {bound}")
    bid=ensure_ready(client,BAGS,"solo-scrabble-catalog-full-bag-v2" if extended else NAME,"Inkling 2 Small, Inkling 2 Mini and DeepSeek V4.1 Flash each choose their own words on the original five matched bags.",
                     command="python /app/openplay.py --retry"+(" --extended" if extended else ""))
    existing={r.base_model_slug:r.eval_run_id for r in client.evals.runs.list(bid)}
    for model in MODELS:
        rid=existing.get(model)
        while not rid:
            try:
                run=client.evals.create(bench_id=bid,base_model_slug=model,
                    idempotency_key="scrabble-catalog-1-"+bid+"-"+model.replace("/","-"),
                    display_name=prices[model].model_name+" · five solo Scrabble games",
                    options=dict(val_num_tasks=5,val_trajectories_per_task=1,val_max_concurrent_trajectories=5,
                                 reasoning_effort="low",max_output_tokens_per_turn=turn_cap,max_output_tokens_per_trajectory=output_cap,
                                 max_turns_per_trajectory=500,trajectory_timeout_seconds=5400))
                rid=run.eval_run_id
            except RateLimitError as exc:
                if "concurrency_limit_exceeded" not in str(exc):raise
                time.sleep(20)
        print("RUN",model,rid,LINKS.evaluation(rid),flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--extended",action="store_true")
    parser.add_argument("--approved-ceiling",type=float)
    args=parser.parse_args()
    if args.extended and not (args.approved_ceiling and 0 < args.approved_ceiling < float("inf")):
        parser.error("Supply the approved total model-token budget in dollars.")
    main(args.extended,args.approved_ceiling if args.extended else 6.77)
