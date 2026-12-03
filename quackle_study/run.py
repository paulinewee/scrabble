"""Register, pilot, evaluate and export this Inkling-only matched decision study."""
import json
import sys
import time
from pathlib import Path
from statistics import mean
from trajectory import BenchmarkSpec, TaskSpec
from trajectory.lib import DockerfileBuild, push

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from experiments.pilot import AGENT, LINKS, connect
from replays.review import payload
from decision import ARMS, prompt, RULES, pick

NAME="solo-word-strategy-quackle-v1"
MODEL="thinkingmachines/Inkling-2-Mini"


def run(client,bid,stage,n):
    name="Inkling Mini · Quackle strategies · "+stage
    existing=[r for r in client.evals.runs.list(bid) if r.display_name==name]
    r=existing[0] if existing else client.evals.create(bench_id=bid,base_model_slug=MODEL,display_name=name,
        task_split="train" if stage=="pilot" else "test",idempotency_key=f"{bid}-{stage}-v1",
        options=dict(val_num_tasks=n,val_trajectories_per_task=1,val_max_concurrent_trajectories=min(6,n),
                     reasoning_effort="low",max_output_tokens_per_turn=8192,max_output_tokens_per_trajectory=8192,
                     max_turns_per_trajectory=4,trajectory_timeout_seconds=900))
    rid=r.eval_run_id
    print(stage,rid,LINKS.evaluation(rid),flush=True)
    r=client.evals.runs.retrieve(rid)
    while r.status not in ("completed","failed","cancelled"):
        time.sleep(12)
        r=client.evals.runs.retrieve(rid)
    task_specs={task.task_id:task for task in client.benchmarks.tasks.list(bid)}
    rows=[]
    for t in client.trajectories.list(eval_run_id=rid):
        row=dict(task=t.task_id,tid=t.trajectory_id,ending=t.termination_reason,link=LINKS.evaluation(rid,trajectory_id=t.trajectory_id))
        settings=task_specs[t.task_id].env_vars
        row.update(case=int(settings["CASE"]),arm=settings["ARM"])
        for ev in client.trajectories.list_events(t.trajectory_id):
            if ev.event_id=="decision":
                row.update(payload(ev.event,"choice"))
        if row.get("choice") is not None:
            score=mean(cases[row["case"]]["options"][row["choice"]]["holdout"])
            assert row["ending"]=="ENV_DONE" and row["choice"]==pick(row["raw"]) and row["score"]==score
            record=client.trajectories.retrieve(t.trajectory_id,include_reward_components=True)
            assert any(x.name=="heldout_two_turn_points" and abs(x.value-score)<.0001 for x in record.reward_components)
        rows.append(row)
    return dict(id=rid,link=LINKS.evaluation(rid),status=r.status,rows=rows)


if __name__=="__main__":
    cases=json.loads((HERE/"cases.json").read_text())
    assert len(cases)==13 and all(len(o["holdout"])==24 for c in cases for o in c["options"])
    client=connect()
    price=next(m.pricing for m in client.evals.list_models().items if m.base_model_slug==MODEL)
    inputs=max(len((RULES+prompt(c,a)).encode()) for c in cases for a in ARMS)+256
    ceiling=37*(inputs*price.input+8192*price.output)/1e6
    assert ceiling<0.20
    print(f"Token cost ceiling ${ceiling:.4f}",flush=True)
    specs=[b for b in client.benchmarks.list(search=NAME) if b.name==NAME and b.agent_id==AGENT]
    if specs:bid=specs[0].bench_id
    else:
        tasks=[TaskSpec(name=f"board-{i:02}-{a}",split="test" if i else "train",
                        env_vars={"CASE":str(i),"ARM":a},run_command="python /app/decision.py")
               for i in range(13) for a in (ARMS if i else ("lookahead",))]
        spec=BenchmarkSpec(name=NAME,description="Inkling Mini alone chooses paired solo Scrabble moves under three information conditions.",runtime=DockerfileBuild("Dockerfile"),tasks=tasks)
        bid=push(client,spec,agent_id=AGENT,root=HERE,build_images=False).bench_id
    print("SPEC",bid,LINKS.spec(AGENT,bid),flush=True)
    if not client.benchmarks.retrieve_readiness(bid).ready:
        client.benchmarks.images.build(bid)
        while any(i.build_status in (None,"queued","pending","building") for i in client.benchmarks.images.list(bid)):time.sleep(5)
    assert client.benchmarks.retrieve_readiness(bid).ready
    pilot=run(client,bid,"pilot",1)
    assert len(pilot["rows"])==1 and pilot["rows"][0].get("score",0)>0,pilot
    print("Pilot verified",pilot["rows"][0]["link"],flush=True)
    batch=run(client,bid,"comparison",36)
    (HERE/"results.json").write_text(json.dumps(dict(spec=bid,pilot=pilot,batch=batch),indent=2))
    print("RECORDED",len(batch["rows"]),flush=True)
