"""Register five matched, hidden bags; launch the six approved evaluations exactly once."""
import sys
import time
from trajectory import BenchmarkSpec, TaskSpec, RateLimitError
from trajectory.lib import DockerfileBuild,push
from experiments.pilot import connect,LINKS,AGENT,ROOT
sys.path.insert(0,str(ROOT/"runtime"))
from openplay import SEEDS,MODELS,INPUT_LIMIT,OUTPUT_LIMIT,PER_CALL,RANKED_NAME,RANKED_LIMITS

NAME="solo-scrabble-open-full-bag-v1"

def main(ranked=False):
    c=connect()
    name=RANKED_NAME if ranked else NAME
    count=1 if ranked else len(SEEDS)
    input_cap,output_cap,reply_cap=RANKED_LIMITS if ranked else (INPUT_LIMIT,OUTPUT_LIMIT,PER_CALL)
    approved_cap=24.28 if ranked else 74
    description=("Each player may submit up to three moves in preference order. First legal move wins. Repeat the first prior bag." if ranked
                 else "Independent model-authored words on five matched full bags; maximize final points.")
    command="python /app/openplay.py"+(" --ranked" if ranked else "")
    catalog={m.base_model_slug:m for m in c.evals.list_models().items}
    bound=sum((input_cap*catalog[m].pricing.input+output_cap*catalog[m].pricing.output)*count/1_000_000 for m in MODELS)
    if bound>approved_cap: raise RuntimeError(f"Model cost bound exceeds approval: {bound}")
    matches=[b for b in c.benchmarks.list(search=name,latest_only=False) if b.agent_id==AGENT and b.name==name]
    if len(matches)>1: raise ValueError(str([b.bench_id for b in matches]))
    if matches: bid=matches[0].bench_id
    else:
        spec=BenchmarkSpec(name=name,description=description,
            runtime=DockerfileBuild("Dockerfile"),tasks=[TaskSpec(name=f"bag-{i}",split="test",
            env_vars={"BAG_NUMBER":str(i)},run_command=command) for i in range(1,count+1)])
        bid=push(c,spec,agent_id=AGENT,root=ROOT/"runtime",build_images=False).bench_id
    print("SPEC",bid,LINKS.spec(AGENT,bid),flush=True)
    if not c.benchmarks.retrieve_readiness(bid).ready: c.benchmarks.images.build(bid)
    while True:
        imgs=list(c.benchmarks.images.list(bid))
        if imgs and all(i.build_status not in {None,"pending","building","queued"} for i in imgs):break
        time.sleep(5)
    if not c.benchmarks.retrieve_readiness(bid).ready:raise RuntimeError("Runtime unready")
    print("READY",len(list(c.benchmarks.tasks.list(bid))),"tasks; maximum estimated model tokens USD",bound,flush=True)
    existing={r.base_model_slug:r for r in c.evals.runs.list(bid)}
    for slug in (MODELS[::-1] if ranked else MODELS):
        if slug in existing:
            print("EXISTING",slug,existing[slug].eval_run_id,flush=True)
            continue
        while sum(r.status not in {"failed","completed","cancelled"} for r in c.evals.runs.list(bid))>=5:
            time.sleep(25)
        while True:
            try:
                run=c.evals.create(bench_id=bid,base_model_slug=slug,options=dict(val_num_tasks=count,val_trajectories_per_task=1,
                   val_max_concurrent_trajectories=5,reasoning_effort="low",max_output_tokens_per_turn=reply_cap,
                   max_output_tokens_per_trajectory=output_cap,max_turns_per_trajectory=500,trajectory_timeout_seconds=5400),
                   idempotency_key="open-scrabble-1-"+bid+"-"+slug.replace("/","-"),display_name="Solo Scrabble · "+catalog[slug].model_name+(" · ranked moves pilot" if ranked else " · five full bags"))
                break
            except RateLimitError as exc:
                if "concurrency_limit_exceeded" not in str(exc): raise
                time.sleep(30)
        print("RUN",slug,run.eval_run_id,LINKS.evaluation(run.eval_run_id),flush=True)
if __name__=="__main__":main("--ranked" in sys.argv)
