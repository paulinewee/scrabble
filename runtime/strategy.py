"""Paired legal-choice evaluation. The menu depends only on the visible board and rack."""
import hashlib
import json
import random
import re
from collections import Counter
from coach import Coach
from game import Game, load_words, physical
from harness import SEEDS as ORIGINAL, TURNS

FRESH = (317153, 402379, 536111, 641891, 730217, 861233)
SEEDS = ORIGINAL + FRESH
INSTRUCTIONS = """You are playing eight-turn solo Scrabble. Maximize your total score by the end of turn eight. Each option is legal. For each choice see the full word location, immediate points and tiles remaining before the hidden refill. Retaining a blank, balancing the rack and opening premium squares may be worth a short-term sacrifice. There is no rack deduction. On the final turn only immediate points matter. Rows A-O, columns 1-15. Board symbols 3/2 = triple/double word, #/+ = triple/double letter. Lowercase played tiles are blanks. Your first line must be PICK followed by the option number. Stop after the selection."""

def leave(game, move):
    remaining = Counter(game.rack) - Counter(physical(ch) for ch in move.tiles.values())
    return "".join(sorted(remaining.elements()))

def menu(game, coach):
    ranked = coach.options(game, limit=None)
    choices = []
    if ranked:
        selected = list(ranked[:4])
        leaves = {leave(game, m) for m in selected}
        for m in ranked[4:]:
            kept = leave(game, m)
            if kept not in leaves:
                selected.append(m)
                leaves.add(kept)
            if len(selected) == 7:
                break
        choices = [dict(command=m.command, points=m.points, leave=leave(game,m)) for m in selected]
    else:
        cmd = "EXCHANGE "+"".join(game.rack) if len(game.bag)>=7 else "PASS"
        choices = [dict(command=cmd,points=0,leave="" if cmd.startswith("EXCHANGE") else "".join(game.rack))]
    # Independent of the bag seed and Python hash randomization.
    public = json.dumps([sorted(game.board.items()), sorted(game.rack)])
    random.Random(hashlib.sha256(public.encode()).digest()).shuffle(choices)
    return choices

def greedy(choices):
    return min(choices, key=lambda o:(-o["points"],o["command"]))

def parse_pick(raw, choices):
    lines=[line.strip() for line in raw.splitlines() if line.strip()]
    if not lines:
        return None
    # Accept a bare ID, or an explicit first/final selection even if prose was added.
    if len(lines)==1 and lines[0] in choices:
        return lines[0]
    for line in [lines[0],lines[-1]]:
        match=re.fullmatch(r"PICK\s+([1-7])[.!]?",line,re.IGNORECASE)
        if match and match[1] in choices:
            return match[1]
    return None

def choose_option(game, choices, choose, turn_label, instructions):
    before=game.state()
    attempts=[]
    source="only legal menu option"
    selected=choices[0]
    if len(choices)>1:
        prompt=(f"{turn_label}. Rack {before['rack']}, bag count {len(game.bag)}, score {game.score}.\n"
                +game.diagram()+"\n"+"\n".join(f"{i}. {c['command']} | +{c['points']} | keep {c['leave'] or 'none'}" for i,c in enumerate(choices,1))+"\nChoose now. First line: PICK <number>.")
        allowed={str(i): c for i,c in enumerate(choices,1)}
        for _ in range(2):
            raw,finish=choose(instructions,prompt)
            attempts.append(dict(raw=raw,finish=finish))
            if finish not in {"stop","length","max_tokens"}:
                raise RuntimeError(f"Unknown provider ending {finish}")
            pick=parse_pick(raw,allowed) if finish=="stop" else None
            if pick is not None:
                selected=allowed[pick]
                source="model" if len(attempts)==1 else "model after correction"
                break
            attempts[-1]["error"]="Expected PICK and one listed number."
            prompt+="\nChoose one number from "+" ".join(allowed)+"."
        else:
            selected=dict(command="PASS",points=0,leave=before["rack"])
            source="referee pass after two invalid attempts"
    return selected,source,attempts

def play(choose,emit):
    words = load_words()
    coach = Coach(words,max_length=7)
    scores=[]
    for game_no,seed in enumerate(SEEDS,1):
        game=Game(seed,words)
        for turn in range(1,TURNS+1):
            before=game.state()
            choices=menu(game,coach)
            selected,source,attempts=choose_option(game,choices,choose,f"Turn {turn}/{TURNS}",INSTRUCTIONS)
            outcome=game.play(selected["command"])
            game.check()
            assert outcome["points"]==selected["points"]
            emit(f"g{game_no}-t{turn:02}",dict(game=game_no,turn=turn,before=before,menu=choices,attempts=attempts,
                 command=selected["command"],source=source,outcome=outcome,after=game.state(),diagram=game.diagram()))
        scores.append(game.score)
    emit("series-result",dict(totals=scores,total=sum(scores),turns=len(scores)*TURNS))
    return scores

def main():
    from trajectory import Client
    c=Client()
    tid=c.trajectories.create().tid
    def choose(rules,prompt):
        resp=c.chat.completions.create(model="policy",x_trajectory_id=tid,messages=[
            dict(role="system",content=rules),dict(role="user",content=prompt)])
        first=resp.choices[0]
        return first.message.content or "",first.finish_reason
    def emit(key,data):
        c.trajectories.log_event(tid,event_id=key,name="scrabble_event",payload=data)
    ending="ERROR"
    try:
        scores=play(choose,emit)
        c.trajectories.log_reward(tid,name="fresh_bag_points",value=sum(scores[len(ORIGINAL):]),min_value=0,max_value=100000)
        ending="ENV_DONE"
    finally:
        c.trajectories.complete(tid,termination_reason=ending)
if __name__=="__main__":
    main()
