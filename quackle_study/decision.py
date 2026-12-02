import json
import os
import re
from pathlib import Path
from statistics import mean

ARMS=("rack","static","lookahead")
RULES=("Choose one legal solo Scrabble move. Maximize the sum of this move's points and "
       "the best immediate score available on your next turn after drawing from the unseen bag. "
       "The referee plays that next turn optimally for immediate points. Reply with PICK and one number.")


def prompt(case,arm):
    lines=[case["diagram"],"Your rack: "+case["rack"],"Options (the leave is the rack you keep):"]
    if arm in ("static","lookahead"):
        lines.append("Static = points now + Quackle's table value for the leave. It estimates rack quality.")
    if arm=="lookahead":
        lines.append("Preview = mean combined score over eight simulated refills on this board. Actual draws can differ.")
    for i,o in enumerate(case["options"],1):
        line=f"{i}. {o['command']} | points {o['points']} | keep {o['leave'] or '(empty)'}"
        if arm in ("static","lookahead"):
            line+=f" | leave value {o['leave_value']:.2f} | static {o['static']:.2f}"
        if arm=="lookahead":
            line+=f" | preview {o['preview']:.2f}"
        lines.append(line)
    return "\n".join(lines)


def pick(raw):
    ids=set(re.findall(r"^\s*(?:PICK\s+)?([1-4])[.!]?\s*$",raw.replace("**",""),re.I|re.M))
    return int(ids.pop())-1 if len(ids)==1 else None


def main():
    from trajectory import Client
    c=Client()
    tid=c.trajectories.create().tid
    case=json.loads(Path(__file__).with_name("cases.json").read_text())[int(os.environ["CASE"])]
    arm=os.environ["ARM"]
    reason="ERROR"
    try:
        answer=c.chat.completions.create(model="policy",x_trajectory_id=tid,messages=[
            dict(role="system",content=RULES),dict(role="user",content=prompt(case,arm))]).choices[0]
        raw=answer.message.content or ""
        choice=pick(raw) if answer.finish_reason=="stop" else None
        event=dict(case=case["case"],arm=arm,choice=choice,finish=answer.finish_reason,raw=raw)
        if choice is not None:
            score=mean(case["options"][choice]["holdout"])
            event["score"]=score
            c.trajectories.log_reward(tid,name="heldout_two_turn_points",value=score,min_value=0,max_value=5000)
        c.trajectories.log_event(tid,event_id="decision",name="scrabble_strategy_decision",payload=event)
        if answer.finish_reason=="stop":reason="ENV_DONE" if choice is not None else "ERROR"
        elif answer.finish_reason in ("length","max_tokens"):reason="TRUNCATION"
    finally:
        c.trajectories.complete(tid,termination_reason=reason)


if __name__=="__main__":main()
