"""Replay only the interrupted games from the original five-game comparison, once."""
from experiments.tournament import AGENT, ROOT, LINKS, BenchmarkSpec, TaskSpec, DockerfileBuild, push, connect
from openplay import RETRY_LIMITS
import time

BATCHES = {
    (1,2,3,4,5): ("z-ai/glm-5.3","moonshotai/kimi-k3"),
    (1,): ("openai/gpt-6.1-sol",),
    (2,): ("google/gemini-3.1-pro-preview",),
}
ORIGINAL = "solo-scrabble-open-full-bag-v1"

def ensure_ready(client, bags, name=None, description=None, command="python /app/openplay.py --retry", *, decision=False):
    name=name or "solo-scrabble-open-full-bag-retry-1-games-"+"-".join(map(str,bags))
    description=description or "Replay interrupted games from the original word-choice comparison with larger reply and game allowances."
    api = client.specs if decision else client.benchmarks
    specs=[b for b in api.list(search=name,latest_only=False) if b.agent_id==AGENT and b.name==name]
    if len(specs)>1: raise RuntimeError(f"Multiple matching specs for {name}: {[b.bench_id for b in specs]}")
    if specs:
        bid=specs[0].bench_id
    else:
        bench=BenchmarkSpec(name=name,description=description,
            runtime=DockerfileBuild("Dockerfile.jev" if decision else "Dockerfile"),
            **({"benchmark_type":"decision"} if decision else {}),tasks=[TaskSpec(name=f"bag-{n}",split="test",env_vars={"BAG_NUMBER":str(n)},
            run_command=command) for n in bags])
        bid=push(client,bench,agent_id=AGENT,root=ROOT/"runtime",build_images=False).bench_id
    print("SPEC",bags,bid,LINKS.spec(AGENT,bid),flush=True)
    if not api.retrieve_readiness(bid).ready:
        images=list(api.images.list(bid))
        if not any(i.build_status in {"queued","building"} for i in images):api.images.build(bid)
    while any(i.build_status in {None,"pending","queued","building"} for i in api.images.list(bid)):
        time.sleep(5)
    if not api.retrieve_readiness(bid).ready:raise RuntimeError(f"Runtime not ready for {bid}.")
    tasks=list(api.tasks.list(bid))
    assert sorted(int(t.env_vars["BAG_NUMBER"]) for t in tasks)==list(bags) and all(t.split=="test" for t in tasks)
    print("READY",bid,len(tasks),"test tasks",flush=True)
    return bid

def main():
    from replays.library import read_index
    client=connect()
    catalog={m.base_model_slug:m for m in client.evals.list_models().items}
    input_cap,output_cap,turn_cap=RETRY_LIMITS
    original=[r for r in read_index() if r["spec"]==ORIGINAL]
    selected={(m,b) for bags,models in BATCHES.items() for m in models for b in bags}
    assert len(original)==30 and selected=={(r["model"],r["bag"]) for r in original if r["ending"]!="ENV_DONE"}
    bound=sum((input_cap*catalog[m].pricing.input+output_cap*catalog[m].pricing.output)/1e6 for m,b in selected)
    if bound>45.46:raise RuntimeError(f"Price exceeds approved ceiling: {bound}")
    for bags,models in BATCHES.items():
        bid=ensure_ready(client,bags)
        existing={r.base_model_slug:r for r in client.evals.runs.list(bid)}
        for slug in models:
            if slug in existing:
                rid=existing[slug].eval_run_id
            else:
                r=client.evals.create(bench_id=bid,base_model_slug=slug,
                    display_name=catalog[slug].model_name+" · original Scrabble games · retry 1",
                    idempotency_key="original-scrabble-retry-1-"+bid+"-"+slug.replace("/","-"),
                    options=dict(val_num_tasks=len(bags),val_trajectories_per_task=1,val_max_concurrent_trajectories=len(bags),
                                 reasoning_effort="low",max_output_tokens_per_turn=turn_cap,max_output_tokens_per_trajectory=output_cap,
                                 max_turns_per_trajectory=500,trajectory_timeout_seconds=5400))
                rid=r.eval_run_id
            print("RUN",slug,rid,LINKS.evaluation(rid),flush=True)
if __name__=="__main__": main()
