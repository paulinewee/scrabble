"""Publish the fixed-board comparison with its denominators, mechanical controls and choice traces."""
import json
import random
import re
from collections import Counter
from html import escape
from pathlib import Path
from statistics import mean

HERE=Path(__file__).resolve().parent
ARMS=("rack","static","lookahead")
LABELS=("Score and rack","With leave values","With leave values and lookahead")


def table(headers,rows):
    return ('<div class="standings-scroll"><table><thead><tr>'+''.join('<th scope="col">'+h+'</th>' for h in headers)+'</tr></thead><tbody>'+
            ''.join('<tr><th scope="row">'+r[0]+'</th>'+''.join('<td>'+v+'</td>' for v in r[1:])+'</tr>' for r in rows)+'</tbody></table></div>')


def report():
    cases=json.loads((HERE/"cases.json").read_text())
    data=json.loads((HERE/"results.json").read_text())
    raw=data["batch"]["rows"]
    usable={(r["case"],r["arm"]):r for r in raw if r.get("choice") is not None and r["ending"]=="ENV_DONE"}
    matched=[i for i in range(1,len(cases)) if all((i,a) in usable for a in ARMS)]
    def avg(seq):return f"{mean(seq):.2f}" if seq else "—"
    def fmt(delta):return f"{delta:+.2f}" if delta is not None else "—"
    attempts={r["task"]:r for r in raw}
    attempts.update({f'board-{r["case"]:02}-{r["arm"]}':r for r in raw if "case" in r})
    def missing_reason(row):
        if row is None:return "No recorded reply"
        if row.get("ending")=="TRUNCATION" or row.get("finish")=="length":return "Truncated"
        if row.get("finish")=="stop" and row.get("choice") is None:return "Unrecognized selection"
        return "Run error"
    missing=Counter(missing_reason(attempts.get(f"board-{i:02}-{a}")) for i in range(1,len(cases)) for a in ARMS if (i,a) not in usable)
    missing_summary=", ".join(f"{v} {k.lower()}" for k,v in missing.items())
    rows=[]
    controls=[]
    for arm,label,field in zip(ARMS,LABELS,("points","static","preview")):
        change=[usable[i,arm]["score"]-usable[i,"rack"]["score"] for i in matched]
        totals=[usable[i,arm]["score"] for i in matched]
        top=[max(range(4),key=lambda j:cases[i]["options"][j][field]) for i in matched]
        rows.append([label,str(sum(a==arm for _,a in usable))+"/12",avg(totals),fmt(mean(change) if change else None),
                     " / ".join(str(sum(f(x) for x in change)) for f in (lambda x:x>0,lambda x:x==0,lambda x:x<0))])
        controls.append([label,avg([mean(cases[i]["options"][j]["holdout"]) for i,j in zip(matched,top)]),
                         str(sum(cases[i]["options"][usable[i,arm]["choice"]][field]==cases[i]["options"][j][field] for i,j in zip(matched,top)))+f"/{len(matched)}"])
    details=[]
    for i in range(1,len(cases)):
        cells=[]
        for a in ARMS:
            r=usable.get((i,a))
            if not r:
                attempt=attempts.get(f"board-{i:02}-{a}")
                reason=missing_reason(attempt)
                cells.append(f'<a href="{escape(attempt["link"])}">{reason}</a>' if attempt else reason)
                continue
            o=cases[i]["options"][r["choice"]]
            cells.append(f'<a href="{escape(r["link"])}">{escape(o["command"])}</a><br>{r["score"]:.2f}')
        details.append([f'{i} · {cases[i]["rack"]}',*cells])
    def readings(a,b):
        return [usable[i,b]["score"]-usable[i,a]["score"] for i in matched]
    contrast=[]
    for a,b,label in [('rack','static','Adding the leave table'),('static','lookahead','Adding eight-draw lookahead')]:
        d=readings(a,b)
        contrast.append(f'{label} changed the mean by {fmt(mean(d) if d else None)} points. Inkling changed its choice on {sum(usable[i,a]["choice"]!=usable[i,b]["choice"] for i in matched)} of {len(matched)} matched boards.')
    for index,d in enumerate((readings('rack','static'),readings('static','lookahead'))):
        if len(d)>=2:
            rng=random.Random(901+index)
            estimates=sorted(mean(rng.choices(d,k=len(d))) for _ in range(10000))
            contrast[index]+=f' The paired 95% bootstrap interval is {estimates[249]:+.2f} to {estimates[9749]:+.2f} points.'
    # Post-hoc sensitivity check. Keep the registered parser as the primary endpoint.
    expanded=dict(usable)
    recovered=0
    for r in raw:
        if r.get("finish")!="stop" or r.get("choice") is not None:continue
        match=re.fullmatch(r"\s*PICK\s+([1-4])\s+[+-]?\d+(?:\.\d+)?\s*",r.get("raw",""),re.I)
        if not match:continue
        i,a=r["case"],r["arm"]
        j=int(match[1])-1
        expanded[i,a]=dict(choice=j,score=mean(cases[i]["options"][j]["holdout"]))
        recovered+=1
    boards=[i for i in range(1,len(cases)) if all((i,a) in expanded for a in ARMS)]
    comparison=table(
        ["Information Inkling saw",f"Original rule · {len(matched)} boards",f"Counting readable replies · {len(boards)} boards"],
        [[label,avg([usable[i,a]["score"] for i in matched]),avg([expanded[i,a]["score"] for i in boards])]
         for a,label in zip(ARMS,LABELS)])
    example=""
    for i in matched:
        if usable[i,'rack']['choice']==usable[i,'static']['choice']:continue
        old,new=[cases[i]['options'][usable[i,a]['choice']] for a in ('rack','static')]
        example=(f'<h2>One decision in detail</h2><p>On board {i}, the first board where the leave table changed the choice, '
                 f'Inkling held <b>{cases[i]["rack"]}</b>. In the first condition it chose <b>{old["command"]}</b> for {old["points"]} points, '
                 f'keeping {old["leave"] or "nothing"}. With leave values it chose <b>{new["command"]}</b> for {new["points"]}, keeping {new["leave"] or "nothing"}. '
                 f'The two choices averaged {mean(old["holdout"]):.2f} and {mean(new["holdout"]):.2f} points respectively on the same 24 evaluation draws.</p>')
        break
    page=f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Inkling Mini tests Quackle strategies</title><link rel="stylesheet" href="style.css">
<style>main p,main li{{max-width:78ch}}main h1{{font-size:1.55rem}}main h2{{margin:24px 0 7px}}main p+p{{margin-top:8px}}table th[scope=row]{{font-weight:400;text-align:left}}table th,table td{{border-bottom:1px solid #d2dad3;padding:6px 9px}}a{{color:#19573d}}summary{{margin-top:16px}}</style></head><body>
<header class="mast"><strong>Solo Scrabble</strong></header><div class="shell"><aside class="sidebar"><nav class="site-pages"><a href="./#home">Home</a><a href="./#boards">Boards</a></nav><h2>Experiments</h2><a href="./#home">All experiments</a><a class="solo-link" href="./#play">Play Solo Scrabble Yourself</a></aside><main>
<h1>Can Inkling 2 Mini use Quackle’s strategy estimates?</h1>
<section data-study="overview"><p>I wanted to see whether Inkling 2 Mini could choose a stronger move if I showed it why a lower-scoring word might pay off next turn. I set up 12 games that were already underway and asked Inkling to make one decision on each board three times. Each time, it saw the same four legal moves in the same order. Only the information beside the moves changed.</p>
<h2>What Inkling saw</h2>
<ol><li><b>Score and rack.</b> Each option showed its position, immediate points and letters kept.</li>
<li><b>With leave values.</b> We added Quackle’s numerical estimate for those leftover letters and its static evaluation, the immediate points plus that estimate.</li>
<li><b>With lookahead.</b> We also showed the average two-turn score over eight simulated refills. The referee chose the highest-scoring legal follow-up in each simulation. There is no opponent in solo play.</li></ol>
<p>To grade a move, I added its points to the referee’s best score on the next turn, averaged over 24 fresh tile draws that Inkling never saw. Inkling chose the first move and the referee played the follow-up.</p></section>
<section data-study="results"><h2>Average points over two turns</h2>
{comparison}
<p>Read down a column to compare the three ways of showing the same choices. Each column includes only boards where all three replies counted under that rule.</p>
<h2>Why the ranking changes</h2>
<p>Inkling gave {len(usable)} replies in the requested format out of {len(raw)}. Another {recovered} named one move and then added an extra number. The remaining {missing["Truncated"]} replies were cut off. Counting the six readable replies brings five more boards into the comparison. The moves and their grades stay the same.</p>
<p>On the four boards that met the original rule, showing the simulated next turn led by just 0.07 points over showing the score and rack alone. Across the nine boards in the second comparison, showing the value of the leftover letters led. Inkling changed its choices, but neither comparison establishes which information helps it score more over a whole game.</p>
{example}
<h2>All 12 boards</h2><p>Select a move to see the original reply. The number below it is its average two-turn score. This table uses the original response rule.</p>
{table(["Board · rack",*LABELS],details)}</section>
<section data-study="details"><h2>Results under the original reply rule</h2>
{table(["Information shown","Valid picks","Mean two-turn points","Change vs. score and rack","Better / tied / worse"],rows)}
<ul>{''.join('<li>'+x+'</li>' for x in contrast)}</ul>
<h2>What following each estimate would score</h2>
{table(["Choose the option with the highest…","Mechanical mean","Inkling picked a top-rated option"],[[n,*r[1:]] for n,r in zip(["Immediate score","Static evaluation","Simulated two-turn score"],controls)])}
<p>These are deterministic comparisons using the same four options and held-out draws. Mechanical ties use the first listed option. Model agreement counts any tied leader.</p>
<h2>How we tested it</h2>
<p>We used 12 separately seeded bags. On each we played 3–10 greedy setup turns. The referee searched words up to seven letters long and kept the highest-scoring placement of each word. It took the top two options by immediate score and the top two by static evaluation, removed duplicates, and filled open slots by immediate score. All three conditions therefore had access to strong leave-preserving plays. Each board used the same shuffled menu in all three conditions, and each call began with a fresh conversation.</p>
<p>For each option we evaluated 24 additional random refills that Inkling never saw. The grade is the immediate score plus the average best legal next-turn score over those refills, counting zero if no placement exists. All four choices faced the same shuffled unseen tile pool on each draw. The follow-up search used the complete ENABLE dictionary for the 15-square board.</p>
<p>The leave estimates come from Quackle’s TWL06 table in release 1.0.1. That table values ER at 3.85 points. The article gives 4.79 in its worked example. Its competitive-game estimates can behave differently in solo ENABLE play. Intervals resample matched boards 10,000 times and treat each board’s estimated grade as fixed. With only 12 boards they are exploratory. Quackle also estimates head-to-head win probability from the score gap and tiles remaining. Solo play has no opponent or score gap, so this experiment grades points. Each board contributed one model reply per condition, so response variability is mixed into the differences. The sample covers two turns of reward. A full-game test would be needed to establish a gain in final score or tile clearance.</p>
<p><a href="https://people.csail.mit.edu/jasonkb/quackle/doc/how_quackle_plays_scrabble.html">How Quackle Plays Scrabble</a> · <a href="https://github.com/quackle/quackle/blob/d2a13fb/data/strategy/twl06/superleaves">Versioned leave table</a> · <a href="{data['batch']['link']}">All hosted decisions</a></p>
</section></main></div></body></html>'''
    (HERE.parent/"viewer"/"quackle-study.html").write_text(page)
    print(rows,controls,contrast,sep="\n")


if __name__=="__main__":report()
