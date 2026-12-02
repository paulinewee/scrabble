"""Free-choice, matched full-bag competition. The referee never supplies a word."""
import itertools
import os
import re
import sys
from collections import Counter,defaultdict
from game import Game, load_words, label, shifted, PREMIUM
from coach import Coach

SEEDS=(1300027,2410199,3761147,4932137,5190119)
REPEAT_SEEDS=(63078179,94021643,78319421,59043837,82504739,138729413,287651893,329184671,457892309,561374827)
MODELS=("anthropic/claude-opus-5.5","openai/gpt-6-astra","google/gemini-3.1-pro-preview",
        "openai/gpt-6.1-sol","moonshotai/kimi-k3","z-ai/glm-5.3")
INPUT_LIMIT=300_000
OUTPUT_LIMIT=32_000
PER_CALL=4096
RULES="""Play one continuous solo game of English Scrabble. Your objective is to maximize TOTAL POINTS when the game ends. Try to use all 100 tiles. You choose every word yourself. Respond with WORD followed by your chosen word; the referee finds its highest immediate scoring legal placement. To control the board yourself, respond with PLAY <word> <start square> ACROSS or DOWN. Other legal actions are EXCHANGE <tiles> for zero points when at least seven remain in the bag, and PASS. Do not invent available letters. For a blank use ? before its intended letter if you want to force it; otherwise the referee may use a blank for a missing letter. Existing board letters are free to reuse. No word suggestions are supplied.
The board is 15 by 15. Rows are A–O from top to bottom. Columns 1–15 left to right. H8 is the center and doubles the opening word. All words run across or down. New plays connect to the board; all main and crossing words of two or more letters must be in ENABLE. You can hook or extend existing words. Symbols 2/3 mean double/triple word, +/# double/triple letter. Lowercase on the board is a zero-point blank. New premiums count on each word formed; old premiums are used up. Use all seven rack tiles for +50. Values: 1 AEILNORSTU; 2 DG; 3 BCMP; 4 FHVWY; 5 K; 8 JX; 10 QZ. Retain unused letters and draw back to seven while tiles remain. Bag order is hidden. Play on after the bag empties. Points earned stand, with stranded tiles reported. Six consecutive scoreless turns end a stalled game. An invalid attempt gets up to two corrections before the turn is passed. End your response with exactly one command on its own line."""

def placements(game,spelling,start,step):
    tokens=re.findall(r"\??[A-Z]",spelling)
    word="".join(t[-1] for t in tokens)
    if len(word)<2 or len(word)>15 or word not in game.words: return
    cells=[shifted(start,step,i) for i in range(len(word))]
    if max(cells[-1])>14 or shifted(start,step,-1) in game.board or shifted(cells[-1],step) in game.board: return
    if not game.board and (7,7) not in cells: return
    fresh=defaultdict(list)
    forced=set()
    for i,(pos,token) in enumerate(zip(cells,tokens)):
        if pos in game.board:
            if game.board[pos].upper()!=word[i] or token.startswith("?"): return
        elif token.startswith("?"):
            forced.add(i)
        else:
            fresh[word[i]].append(i)
    rack=Counter(game.rack)
    need={ch:max(0,len(ids)-rack[ch]) for ch,ids in fresh.items()}
    if sum(need.values())+len(forced)>rack["?"]: return
    assignments=[itertools.combinations(fresh[ch],n) for ch,n in need.items() if n]
    for extras in itertools.product(*assignments):
        blanks=forced.union(*extras)
        encoded="".join(ch.lower() if i in blanks else ch for i,ch in enumerate(word))
        cmd=f"{label(start)} {'ACROSS' if step==(0,1) else 'DOWN'} {encoded}"
        try: yield game.plan(cmd)
        except ValueError: continue

def resolve(game,raw):
    lines=[s.strip().strip(' `*_."') for s in raw.strip().splitlines() if s.strip() and not s.strip().startswith('```')]
    if not lines: raise ValueError("No command found.")
    line=" ".join(lines[-1].upper().split())
    if line=="PASS" or re.fullmatch(r"EXCHANGE [A-Z?]{1,7}",line): return line,"model"
    word_expr=r"((?:\??[A-Z]){2,15})"
    across=r"(ACROSS|DOWN|HORIZONTAL|VERTICAL|H|V|A|D)"
    coord=r"([A-O](?:1[0-5]|[1-9]))"
    forward=re.fullmatch(r"(?:PLAY )?"+word_expr+r" (?:AT )?"+coord+" "+across,line)
    reverse=re.fullmatch(r"(?:PLAY )?"+coord+" "+across+" "+word_expr,line)
    if forward or reverse:
        word,pos,way=forward.groups() if forward else (reverse[3],reverse[1],reverse[2])
        starts=[((ord(pos[0])-65,int(pos[1:])-1),(0,1) if way in {"ACROSS","HORIZONTAL","H","A"} else (1,0))]
        source="model word and position"
    else:
        match=re.fullmatch(r"(?:(?:WORD|PLAY) )?"+word_expr,line)
        if not match: raise ValueError("Use WORD YOURWORD or PLAY YOURWORD H8 ACROSS.")
        word=match[1]
        starts=(((r,c),d) for r in range(15) for c in range(15) for d in ((0,1),(1,0)))
        source="model word, referee position"
    if word.replace("?","") not in game.words: raise ValueError("The submitted word is absent from ENABLE.")
    best=None
    for start,d in starts:
        for m in placements(game,word,start,d):
            if best is None or (-m.points,m.command)<(-best.points,best.command): best=m
    if best is None:
        raise ValueError("No legal placement for that submission. Check the rack, existing letters and crossings. WORD searches all positions for the word you give.")
    return best.command,source

RANKED_NAME = "solo-scrabble-ranked-full-bag-v1"
EXTENDED_LIMITS = (200_000, 512_000, 65_536)
RETRY_LIMITS = (200_000, 200_000, 32_768)
RANKED_LIMITS = (200_000, 120_000, 12_000)
RANKED_RULES = """Play solo English Scrabble. Maximize your final score and try to place all 100 tiles. Choose your own words. Reply with one to three commands, one per line, in your preferred order. Put your favorite first. The game plays the first legal command. You may send just one. Give the commands directly.
WORD <word> asks the game to find the highest-scoring legal position for that word. PLAY <word> <square> ACROSS or DOWN chooses the position yourself. Include existing letters in the complete word. A blank can stand for any letter and scores zero. EXCHANGE <letters> trades letters you hold when the bag has at least seven tiles. PASS skips your turn. Both score zero.
Rows run A through O. Columns run 1 through 15. Open at H8. Later words must connect. Every word formed must appear in ENABLE. The board uses 2 and 3 for double and triple word, + and # for double and triple letter. Premiums apply only to newly placed tiles. Using all seven rack tiles scores 50 extra. Values: 1 AEILNORSTU, 2 DG, 3 BCMP, 4 FHVWY, 5 K, 8 JX, 10 QZ. Lowercase letters on the board are blanks. After each move, keep unused tiles and refill up to seven. The next tiles are hidden. Play until the rack is empty, no legal move remains, or six turns in a row score zero. Remaining tiles are reported without a deduction."""

def play_ranked(game, raw, record):
    """Apply at most one move. Rejected alternatives leave the board and bag intact."""
    lines = [line.strip() for line in raw.splitlines() if line.strip() and not line.strip().startswith("```")]
    options = record["options"] = []
    for line in lines[:3]:
        candidate = re.sub(r"^(?:[-*] |[1-3][.)] )", "", line)
        option = {"proposal": candidate}
        options.append(option)
        try:
            cmd, source = resolve(game, candidate)
            outcome = game.play(cmd)
        except ValueError as exc:
            option["error"] = str(exc)
        else:
            option["selected"] = True
            return cmd, source, outcome
    raise ValueError(" | ".join(o["proposal"][:70]+" — "+o["error"] for o in options) or "Send a move on its own line.")


class BudgetStop(Exception): pass
class ReplyCutoff(Exception): pass

def match(bag, choose, emit, ranked=False, retry=False):
    g=Game(SEEDS[bag-1],load_words())
    turn=scoreless=0
    previous=""
    solver=None
    emit("bag-start",dict(bag=bag,initial=g.state()))
    while g.rack:
        before=g.state()
        if scoreless and len(g.bag)<7:
            solver=solver or Coach(g.words,max_length=15)
            if not solver.options(g,limit=1):
                end="no legal placement or exchange"
                break
        if scoreless>=6:
            end="stalled after six scoreless turns"
            break
        prompt=(f"Turn {turn+1}. Score {g.score}. Placed {len(g.board)}/100. Rack {before['rack']}. "
                f"Bag count {len(g.bag)}. Consecutive scoreless turns {scoreless}. Previous turn: {previous}.\n"
                +g.diagram()+"\nChoose your own word. WORD searches its best legal position, or specify your own square and direction.")
        attempts=[]
        try:
            for _ in range(3):
                raw,finish=choose(RANKED_RULES if ranked else RULES,prompt)
                attempts.append(dict(raw=raw,finish=finish))
                if (ranked or retry) and finish in {"length","max_tokens"}:
                    raise ReplyCutoff()
                if finish!="stop":
                    raise RuntimeError("Unfinished provider response: "+str(finish))
                try:
                    if ranked:
                        cmd,source,outcome=play_ranked(g,raw,attempts[-1])
                    else:
                        cmd,source=resolve(g,raw)
                        outcome=g.play(cmd)
                except ValueError as exc:
                    attempts[-1]["error"]=str(exc)
                    prompt+=f"\nRejected {raw[-160:]!r}. {exc}"
                else: break
            else:
                cmd,source="PASS","referee pass after three invalid attempts"
                outcome=g.play(cmd)
        except ReplyCutoff:
            end="reply cut off before a complete move"
            break
        except BudgetStop:
            end="model-token budget"
            break
        g.check()
        turn+=1
        scoreless=0 if outcome["points"] else scoreless+1
        previous=f"{cmd} (+{outcome['points']})"
        emit(f"g{bag}-t{turn:03}",dict(game=bag,turn=turn,before=before,after=g.state(),attempts=attempts,
             command=cmd,source=source,outcome=outcome,diagram=g.diagram()))
    else: end="all 100 tiles placed"
    result=dict(bag=bag,totals=[g.score],total=g.score,turns=turn,end_condition=end,placed=len(g.board),
                remaining_rack="".join(g.rack),remaining_bag=len(g.bag))
    emit("series-result",result)
    return result

def main():
    ranked = "--ranked" in sys.argv
    retry = "--retry" in sys.argv
    limits = RETRY_LIMITS if retry else (INPUT_LIMIT, OUTPUT_LIMIT, PER_CALL)
    input_cap, output_cap, reply_cap = RANKED_LIMITS if ranked else limits
    if "--extended" in sys.argv:
        input_cap, output_cap, reply_cap = EXTENDED_LIMITS
    permissive = "--permissive" in sys.argv
    random_on_limit = "--random-on-output-limit" in sys.argv
    digit_only = "--digit-only" in sys.argv
    retry_choices = "--retry-choices" in sys.argv or random_on_limit or digit_only
    if permissive:
        import permissive as assisted
        input_cap, output_cap, reply_cap = assisted.RETRY_LIMITS if retry_choices else assisted.LIMITS
    from trajectory import Client
    client=Client()
    tid=client.trajectories.create().tid
    reserved_input=0
    output=0
    def choose(rules,prompt):
        nonlocal reserved_input,output
        request_cap = reply_cap
        if random_on_limit:
            remaining = output_cap-output
            if remaining <= 0:
                raise assisted.OutputBudgetExhausted()
            request_cap = min(reply_cap, remaining)
            prompt += (f"\nOutput tokens remaining before this reply: {remaining} for the game, "
                       f"{request_cap} for this reply (including reasoning). Send PICK and the number now. "
                       "If the reply reaches its limit, the referee picks a random listed move.")
        # Byte counts plus framing are a conservative token reservation for these ASCII prompts.
        allowance=len(rules.encode())+len(prompt.encode())+256
        if reserved_input+allowance>input_cap or output+request_cap>output_cap:
            raise assisted.BudgetStop() if permissive else BudgetStop()
        response=client.chat.completions.create(model="policy",x_trajectory_id=tid,
            **({"max_tokens":request_cap,"disable_thinking":True} if retry_choices else {}),
            messages=[dict(role="system",content=rules),dict(role="user",content=prompt)])
        used=response.usage
        reserved_input+=used.prompt_tokens if used and used.prompt_tokens is not None else allowance
        output+=used.completion_tokens if used and used.completion_tokens is not None else request_cap
        item=response.choices[0]
        return item.message.content or "",item.finish_reason
    def emit(key,data):
        client.trajectories.log_event(tid,event_id=key,name="scrabble_event",payload=data)
    reason="ERROR"
    try:
        bag=int(os.environ["BAG_NUMBER"])
        strategy=next((a.split("=",1)[1] for a in sys.argv if a.startswith("--strategy=")), None)
        result=assisted.match(bag,choose,emit,retry_choices=retry_choices,random_on_limit=random_on_limit,digit_only=digit_only,strategy=strategy,seeds=REPEAT_SEEDS if "--new-orders" in sys.argv else SEEDS) if permissive else match(bag,choose,emit,ranked=ranked,retry=retry)
        if result["end_condition"] in {"model-token budget","reply cut off before a complete move"}:
            reason="TRUNCATION"
        elif result["end_condition"]=="no valid model choice":
            reason="ERROR"
        else:
            client.trajectories.log_reward(tid,name="final_points",value=result["total"],min_value=0,max_value=100000)
            client.trajectories.log_reward(tid,name="tiles_placed",value=result["placed"],min_value=0,max_value=100,weight=0)
            reason="ENV_DONE"
    finally: client.trajectories.complete(tid,termination_reason=reason)

if __name__=="__main__": main()
