"""One physical bag; exactly 100 placed tiles are required for a clearance."""
import copy
from strategy import Game, Coach, greedy, leave, menu, load_words, choose_option

SEED = 901727
MODEL_CALL_LIMIT = 120
RULES = """Play one continuous solo Scrabble game. The board stays in place. Aim to put all 100 tiles on the board and maximize total points. Only the rack is visible; refills come from a hidden bag. The game continues after the bag is empty until the rack is empty or no legal play exists. Menus show legal options, points, and letters kept before refill. Rows A–O, columns 1–15, word premiums 2/3, letter premiums +/#. When possible the endgame menu includes only moves with a verified legal continuation that uses every remaining tile. Choose yourself. First line: PICK <number>. Stop there."""

def fork(game,cmd):
    other=copy.copy(game)
    other.board=game.board.copy()
    other.rack=game.rack.copy()
    other.bag=game.bag.copy()
    other.rng=copy.copy(game.rng)
    other.play(cmd)
    return other

def as_option(game,m):
    return dict(command=m.command,points=m.points,leave=leave(game,m))

def end_menu(game,coach):
    # All new tiles are on the visible rack now. Check real moves, never reshuffle a dead end.
    moves=coach.options(game,limit=None,all_placements=True)
    if not moves: return []
    ranked=sorted(moves,key=lambda m:(-len(m.tiles),-m.points,m.command))
    direct=[m for m in ranked if len(m.tiles)==len(game.rack)]
    if direct: return [as_option(game,m) for m in direct[:7]]
    visits=0
    def finishable(position):
        nonlocal visits
        if not position.rack: return True
        if visits>=45: return False
        visits+=1
        options=coach.options(position,limit=None,all_placements=True)
        for candidate in sorted(options,key=lambda m:(-len(m.tiles),-m.points,m.command)):
            if len(candidate.tiles)==len(position.rack): return True
            if visits<45 and finishable(fork(position,candidate.command)): return True
        return False
    choices=[]
    for m in ranked:
        if visits>=45 or len(choices)==7: break
        if finishable(fork(game,m.command)): choices.append(m)
    return [as_option(game,m) for m in (choices or ranked[:7])]

def match(choose,emit,words=None,seed=SEED):
    game=Game(seed,words if words is not None else load_words())
    standard=Coach(game.words,max_length=7)
    full=Coach(game.words,max_length=15)
    turn=calls=exchanges=0
    def tracked(rules,prompt):
        nonlocal calls
        calls+=1
        return choose(rules,prompt)
    while game.rack:
        if game.bag:
            opts=menu(game,standard)
            if opts[0]["command"].startswith(("EXCHANGE","PASS")):
                extra=full.options(game,limit=7)
                if extra: opts=[as_option(game,m) for m in extra]
        else:
            opts=end_menu(game,full)
        if not opts or opts[0]["command"]=="PASS":
            ending="no legal placement or exchange"
            break
        if exchanges>=10 and opts[0]['command'].startswith('EXCHANGE '):
            ending="exchange safety limit"
            break
        before=game.state()
        turn+=1
        if choose is None:
            selected,source,attempts=greedy(opts),"greedy reference",[]
        elif calls+2>MODEL_CALL_LIMIT and len(opts)>1:
            ending="model call limit"
            break
        else:
            selected,source,attempts=choose_option(game,opts,tracked,f"Turn {turn}. Tiles placed {len(game.board)}/100",RULES)
        outcome=game.play(selected["command"])
        exchanges=exchanges+1 if outcome["action"]=="exchange" else 0
        game.check()
        emit(f"g1-t{turn:03}",dict(game=1,turn=turn,before=before,after=game.state(),outcome=outcome,
             source=source,attempts=attempts,menu=opts,command=selected["command"],diagram=game.diagram()))
    else:
        ending="all 100 tiles placed"
    summary=dict(totals=[game.score],total=game.score,turns=turn if ending!="model call limit" else turn-1,
                 placed=len(game.board),remaining_rack="".join(game.rack),remaining_bag=len(game.bag),end_condition=ending)
    assert summary["placed"]+len(game.rack)+len(game.bag)==100
    emit("series-result",summary)
    return summary

def main():
    from trajectory import Client
    c=Client()
    tid=c.trajectories.create().tid
    def choose(rules,prompt):
        reply=c.chat.completions.create(model="policy",x_trajectory_id=tid,messages=[
            dict(role="system",content=rules),dict(role="user",content=prompt)])
        item=reply.choices[0]
        return item.message.content or "",item.finish_reason
    def emit(key,payload):
        c.trajectories.log_event(tid,event_id=key,name="scrabble_event",payload=payload)
    reason="ERROR"
    try:
        result=match(choose,emit)
        reason="TRUNCATION" if "limit" in result["end_condition"] else "ENV_DONE"
        if reason=="ENV_DONE":
            c.trajectories.log_reward(tid,name="game_points",value=result["total"],min_value=0,max_value=100000)
            c.trajectories.log_reward(tid,name="tiles_placed",value=result["placed"],min_value=0,max_value=100,weight=0)
    finally:
        c.trajectories.complete(tid,termination_reason=reason)
if __name__=="__main__":
    main()
