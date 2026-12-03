"""Play the two local reference players on the repeat tournament's tile orders."""
import sys
from quackle_study.prepare import read_table
from replays.library import ROOT,save
from openplay import REPEAT_SEEDS
from permissive import match

def run(path):
    values=read_table(path)
    for mode in ("menu","leave"):
        turns=[]
        def emit(_,row):
            if "outcome" in row:turns.append(row)
        bags={i:{"summary":match(i,None,emit,seeds=REPEAT_SEEDS,greedy_reference=mode=="menu",
                                  leave_values=values if mode=="leave" else None)} for i in range(1,len(REPEAT_SEEDS)+1)}
        totals=[b["summary"]["total"] for b in bags.values()]
        save(ROOT/"results"/f"repeat-{mode}-reference.json",dict(turns=turns,byBag=bags,summary=dict(total=sum(totals),totals=totals)))
        print(mode,totals,flush=True)
if __name__=="__main__":run(sys.argv[1])
