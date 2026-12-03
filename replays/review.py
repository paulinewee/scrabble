"""Retrieve completed hosted events, replay each board and compare to a short-word greedy player."""
import json
import sys
import time
from collections import Counter
from pathlib import Path
from experiments.pilot import connect, LINKS, ROOT
from replays.board_replay import write as write_board
sys.path.insert(0,str(ROOT/"runtime"))
from harness import SEEDS,TURNS
from game import Game,load_words
from coach import Coach

def payload(node,key):
    if isinstance(node,dict):
        if key in node: return node
        for child in node.values():
            found = payload(child,key)
            if found is not None: return found

def reference(seed,words,coach):
    game=Game(seed,words)
    for _ in range(TURNS):
        menu=coach.options(game)
        game.play(menu[0].command if menu else "PASS")
        game.check()
    return game.score

def review(records,summary,notes):
    words=load_words()
    coach=Coach(words)
    lines=["SOLO SCRABBLE  |  Qwen 3.6 35B","Rows A–O, columns 1–15. Lowercase tiles are blanks.",
           "3 / 2 = triple / double word. # / + = triple / double letter.",""]
    scores=[]
    baselines=[]
    sources=Counter()
    for n,seed in enumerate(SEEDS,1):
        game=Game(seed,words)
        lines += [f"GAME {n}",""]
        for turn in range(1,TURNS+1):
            if (n,turn) not in records: break
            r=records[n,turn]
            assert game.state()==r["before"]
            assert game.play(r["command"])==r["outcome"]
            assert game.state()==r["after"]
            assert game.diagram()==r["diagram"]
            game.check()
            sources[r["source"]]+=1
            lines.append(f"Turn {turn}  |  rack {r['before']['rack']}  |  {r['before']['bag_count']} tiles in bag")
            for a in r["attempts"]:
                lines.append("  Reply "+repr(a["raw"]))
                if "error" in a: lines.append("  Referee: "+a["error"])
                if "suggestions" in a: lines.append("  Shown: "+", ".join(a["suggestions"]))
            o=r["outcome"]
            lines.append(f"  Applied {r['command']} ({r['source']})  |  +{o['points']}  |  total {game.score}")
            if "words" in o:
                lines.append("  Words: "+", ".join(f"{w['word']} {w['points']}" for w in o["words"]))
                if o["bingo"]: lines.append("  Seven-tile bonus +50")
            lines += [game.diagram(),""]
        scores.append(game.score)
        baselines.append(reference(seed,words,coach))
        if n in notes: lines.extend(["Strategy note carried forward: "+notes[n],""])
    if summary:
        assert len(records)==len(SEEDS)*TURNS and scores==summary["totals"] and sum(scores)==summary["total"]
    return "\n".join(lines),scores,baselines,dict(sources)

def main(rid):
    client=connect()
    last=None
    while True:
        status=client.evals.runs.progress(rid)
        if status.status!=last:
            print("STATUS",status.status,flush=True)
            last=status.status
        if last in {"completed","failed","cancelled"}: break
        time.sleep(10)
    for meta in client.trajectories.list(eval_run_id=rid):
        tid=meta.trajectory_id
        traj=client.trajectories.retrieve(tid,include_reward_components=True)
        records={}
        notes={}
        summary=None
        for e in client.trajectories.list_events(tid):
            if e.event_id.startswith("g") and "-t" in e.event_id:
                r=payload(e.event,"attempts")
                if r: records[r["game"],r["turn"]]=r
            elif e.event_id.startswith("note-"):
                r=payload(e.event,"note")
                notes[r["game"]]=r["note"]
            elif e.event_id=="series-result":
                summary=payload(e.event,"totals")
        usage=[]
        for step in client.trajectories.steps.list(tid):
            replies=[m for m in step.messages or [] if m.role=="assistant"]
            if replies: usage.append([replies[-1].prompt_tokens,replies[-1].completion_tokens])
        folder=ROOT/"results"/tid
        folder.mkdir(parents=True,exist_ok=True)
        data=dict(run_id=rid,link=LINKS.evaluation(rid,trajectory_id=tid),ending=traj.termination_reason,summary=summary,
                  rewards=[x.model_dump(mode="json") for x in traj.reward_components or []],notes=notes,usage=usage)
        result,scores,baselines,counts=review(records,summary,notes)
        data.update(short_word_greedy=baselines,sources=counts)
        print(tid,data,flush=True)
        data["turns"]=[records[k] for k in sorted(records)]
        (folder/"moves.json").write_text(json.dumps(data,indent=2)+"\n")
        (folder/"replay.txt").write_text(result+"\n")
        write_board(folder/"moves.json")

if __name__=="__main__":
    main(sys.argv[1])
