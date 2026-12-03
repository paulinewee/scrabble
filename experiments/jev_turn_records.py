# /// script
# requires-python = ">=3.11"
# dependencies = ["trajectory-sdk==0.11.5"]
# ///
"""Replay a matched bag through Jev using one organization-scoped decision record per turn."""
import json
import re
import sys
from decimal import Decimal
from pathlib import Path
# uv executes this standalone script with its pinned SDK.
if __name__ == "__main__" and not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from experiments.jev_vs_greedy import MODEL, RETRY_LIMITS
from experiments.pilot import AGENT, ROOT, connect
from replays.library import save, check_openplay
from permissive import BudgetStop, match

def run_id(bag, repeat=False):
    if bag not in range(1,11 if repeat else 6):
        raise ValueError("Game must be between 1 and 5")
    return ("repeat-" if repeat else "")+f"jev-separate-decisions-game-{bag}"


def play(client, folder, bag=1, repeat=False):
    from openplay import SEEDS,REPEAT_SEEDS
    seeds = REPEAT_SEEDS if repeat else SEEDS
    run = run_id(bag,repeat)
    spec = f"solo-scrabble-permissive-full-bag-jev-separate-retry-2-games-{bag}"
    if repeat: spec="solo-scrabble-permissive-full-bag-new-orders-jev"
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    journal_file = folder/"decisions.json"
    journal = json.loads(journal_file.read_text()) if journal_file.exists() else []
    cap, _, _ = RETRY_LIMITS
    model = next(m for m in client.evals.list_models().items if m.base_model_slug == MODEL)
    if Decimal(str(model.pricing.input))*cap/1_000_000 > Decimal("0.00546") or model.pricing.output != 0:
        raise RuntimeError("Model pricing exceeds the approved ceiling.")
    calls = []
    turns = []
    consumed = 0

    def choose(_, prompt):
        nonlocal consumed
        i = len(calls)
        values = re.findall(r"^(\d+)\. ", prompt, re.M)
        if len(values) == 1:
            values.append("Ask again")
        question = dict(type="choice",name="move",instructions="Choose the listed move that maximizes your final solo Scrabble score.",choices=[dict(value=v) for v in values])
        request = dict(input=prompt,questions=[question])
        reservation = len(json.dumps(request).encode())+512
        if consumed+reservation > cap:
            raise BudgetStop()
        key = f"{run}-call-{i+1}"
        if i==len(journal):
            journal.append(dict(key=key,request=request))
            save(journal_file,journal)
        row = journal[i]
        if row["request"]!=request:
            raise RuntimeError("Board diverged from the saved decision journal")
        if "tid" not in row:
            row["tid"] = client.trajectories.create(body={"agent_id":AGENT},idempotency_key=key).tid
            save(journal_file,journal)
        if "choice" not in row:
            resp = client.decisions.create(model=MODEL,x_trajectory_id=row["tid"],idempotency_key=key,**request)
            if resp.result is None or resp.result.choice not in values:
                raise RuntimeError("Decision did not return a listed choice")
            row.update(choice=resp.result.choice,usage=[resp.result.usage.prompt_tokens,resp.result.usage.completion_tokens] if resp.result.usage else [None,None])
            save(journal_file,journal)
        if not row.get("closed"):
            client.trajectories.complete(row["tid"],termination_reason="ENV_DONE")
            row["closed"]=True
            save(journal_file,journal)
        consumed += row["usage"][0] if row["usage"][0] is not None else reservation
        turn=int(prompt.split()[1].rstrip("."))
        calls.append(dict(game=bag,turn=turn,step=i+1,kind="move",finish="stop",usage=row["usage"],trajectory_id=row["tid"],
            messages=[dict(role="user",text=json.dumps(request,ensure_ascii=False,indent=2)),dict(role="assistant",text=row["choice"])]))
        return row["choice"],"stop"

    def emit(_, event):
        if "outcome" in event:
            turns.append(event)
            print("TURN",event["turn"],event["command"],event["after"]["total"],flush=True)

    summary=match(bag,choose,emit,retry_choices=True,random_on_limit=not repeat,seeds=seeds)
    check_openplay(turns,summary,bag,seeds)
    ending={"no valid model choice":"ERROR","model-token budget":"TRUNCATION"}.get(summary["end_condition"],"ENV_DONE")
    save(folder/"moves.json",dict(run_id=run,bag=bag,turns=turns,summary=summary,ending=ending,sources=summary["move_sources"],usage=[c["usage"] for c in calls]))
    save(folder/"conversation.json",dict(instructions=[],calls=calls,finished=True))
    save(folder/"record.json",dict(run_id="repeat-jev-decisions" if repeat else run,trajectory_id=folder.name,name="Jev · separate decision records",spec=spec,model=MODEL,bag=bag,
         status="completed",recorded=len(turns),ending=ending,points=summary["total"] if ending=="ENV_DONE" else None,
         visible_score=summary["total"],visible_tiles=summary["placed"],placed=summary["placed"],end_condition=summary["end_condition"]))
    return summary


if __name__=="__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--game", type=int, choices=range(1,11), default=1)
    parser.add_argument("--repeat",action="store_true")
    args=parser.parse_args()
    bag=args.game
    print(play(connect(),ROOT/"results"/run_id(bag,args.repeat),bag,args.repeat))
