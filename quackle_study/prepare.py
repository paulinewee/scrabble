"""Build fixed, paired two-turn tasks. Input: Quackle v1.0.1 TWL06 superleaves."""
import hashlib
import itertools
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT/"runtime"))
from game import Game, load_words
from strategy import Coach, leave
from fullbag import fork


def read_table(path):
    data=Path(path).read_bytes()
    assert hashlib.sha256(data).hexdigest()=="846ba7a682c5c4b93cb2e4432cf1edb34915569b2b0c8fa7c426080cda4f1d6d"
    table={"":0.0}
    pos=0
    while pos<len(data):
        n=data[pos]
        codes=data[pos+1:pos+1+n]
        key="".join(sorted("?" if c==1 else chr(65+c-5) for c in codes))
        table[key]=int.from_bytes(data[pos+n+1:pos+n+3],"little")/256-128
        pos+=n+3
    assert table["ER"]==3.8515625 and table["?"]==25.5703125
    return table


def create(leave_values):
    words=load_words()
    coach=Coach(words,7)
    cases=[]
    for case in range(13):  # case zero is reserved for pipeline verification
        g=Game(812000+case,words)
        for _ in range(3+case%8):
            g.play(coach.options(g,limit=1)[0].command)
        moves=coach.options(g,limit=None)
        options=[dict(command=m.command,points=m.points,leave=leave(g,m)) for m in moves]
        for o in options:
            o["leave_value"]=leave_values[o["leave"]]
            o["static"]=o["points"]+o["leave_value"]
        static=sorted(options,key=lambda o:(-o["static"],o["command"]))
        choices=[]
        for o in itertools.chain(options[:2],static[:2],options):
            if o not in choices:choices.append(o)
            if len(choices)==4:break
        assert len(choices)==4
        random.Random(3700+case).shuffle(choices)
        # All options share each shuffled public unseen pool, never its actual order.
        # Hypothetical tiles are drawn from the same end that Game.draw uses.
        simulations=[]
        for index in range(32):
            pool=sorted(g.bag)
            random.Random(f"quackle-study:{case}:{index}").shuffle(pool)
            simulations.append(pool)
        future=[]
        for o in choices:
            h=fork(g,o["command"])
            grid=[h.board.get((r,c),"") for r in range(15) for c in range(15)]
            n=7-len(o["leave"])
            racks=[list(o["leave"])+(bag[-n:] if n else []) for bag in simulations]
            future.append(dict(board=grid,racks=racks))
        cases.append(dict(case=case,rack="".join(g.rack),diagram=g.diagram(),options=choices,future=future))
    return cases

if __name__=="__main__":
    print(json.dumps(create(read_table(sys.argv[1]))))
