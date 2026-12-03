"""Compute the unpaid, dictionary-wide one-move greedy comparator on the five matched bags."""
from replays.library import ROOT,save,load_words,Coach,Game
from openplay import SEEDS

def main():
    words=load_words()
    generator=Coach(words,max_length=15)
    turns=[]
    bags={}
    for bag,seed in enumerate(SEEDS,1):
        g=Game(seed,words)
        scoreless=0
        turn=0
        while g.rack:
            candidates=generator.options(g,limit=1)
            if candidates:
                command=candidates[0].command
            elif len(g.bag)>=7:
                command="EXCHANGE "+"".join(g.rack)
            else:break
            before=g.state()
            outcome=g.play(command)
            g.check()
            turn+=1
            turns.append(dict(game=bag,turn=turn,before=before,after=g.state(),attempts=[],source="greedy reference",
                              command=command,outcome=outcome,diagram=g.diagram()))
            scoreless=0 if outcome["points"] else scoreless+1
            if scoreless>=6:break
        end="all 100 tiles placed" if not g.rack else "stalled after six scoreless turns" if scoreless>=6 else "no legal placement or exchange"
        summary=dict(total=g.score,placed=len(g.board),remaining_rack="".join(g.rack),remaining_bag=len(g.bag),end_condition=end)
        bags[bag]={"summary":summary}
        print(bag,g.score,turn,end,flush=True)
    scores=[b["summary"]["total"] for b in bags.values()]
    save(ROOT/"results"/"greedy-reference.json",dict(turns=turns,byBag=bags,summary=dict(total=sum(scores),totals=scores)))
def menu_control():
    from replays.library import check_openplay
    from permissive import match
    turns=[]
    bags={}
    for bag in range(1,len(SEEDS)+1):
        played=[]
        def emit(_, event):
            if "outcome" in event:
                played.append(event)
        summary=match(bag, None, emit, greedy_reference=True)
        check_openplay(played,summary,bag)
        assert all(t["outcome"]["points"]==max(o["points"] for o in t["menu"]) for t in played)
        turns.extend(played)
        bags[bag]={"summary":summary}
    scores=[b["summary"]["total"] for b in bags.values()]
    save(ROOT/"results"/"greedy-menu-reference.json",dict(turns=turns,byBag=bags,summary=dict(total=sum(scores),totals=scores)))
    print(scores, flush=True)

if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--menu",action="store_true")
    menu_control() if parser.parse_args().menu else main()
