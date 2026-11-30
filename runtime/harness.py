from game import Game, load_words
from coach import Coach

SEEDS = (71109, 46538, 82217)
TURNS = 8
RULES = """Play solo English Scrabble. Maximize total points across three sequential eight-turn games. Each game starts with an empty board and a fresh hidden shuffled bag of 100 tiles. Only your rack is available. Keep unplayed tiles and draw replacements after each placement. Scores are placement points; there is no leftover-rack deduction at the eight-turn horizon.
Rows A-O run down, columns 1-15 across. H8 is center. Board symbols 3/2 = triple/double word, #/+ = triple/double letter, . = plain. Occupied uppercase letters have normal value; occupied lowercase letters are zero-point blanks. Values: 1 EAIONRTLSU; 2 DG; 3 BCMP; 4 FHVWY; 5 K; 8 JX; 10 QZ.
Return one command, e.g. H7 ACROSS CAT or F8 DOWN DOG. Specify the full word including reused letters. Only lowercase NEW letters consume a ? blank. First word covers H8. Later plays connect to the board, all main and crossing words must occur in ENABLE. New premiums count in every word formed this turn, once only. Seven tiles from rack earn +50. PASS scores 0, EXCHANGE AE swaps owned tiles for zero if bag has at least seven. Ignore the example words unless they fit. Output only the command."""
def play_series(choose, emit, seeds=SEEDS):
    lexicon=load_words()
    coach=Coach(lexicon)
    notes=[]
    totals=[]
    for game_no,seed in enumerate(seeds,1):
        game=Game(seed,lexicon)
        history=[]
        for turn in range(1,TURNS+1):
            before=game.state()
            board=game.diagram()
            context=(f"Game {game_no}, turn {turn}/{TURNS}, total {game.score}, bag count {len(game.bag)}. "
                     +f"Rack: {''.join(game.rack)}\n{board}\nPrevious games' strategy notes: {notes}")
            attempts=[]
            source="model"
            outcome=None
            for attempt in range(2):
                raw,finish=choose(RULES,context)
                command=raw.strip()
                row=dict(raw=raw,finish=finish)
                attempts.append(row)
                if finish not in {"stop","length","max_tokens"}: raise RuntimeError(f"Unexpected model ending {finish}")
                try:
                    if finish!="stop": raise ValueError("Reply cut off")
                    outcome=game.play(command)
                except ValueError as e:
                    row["error"]=str(e)
                    if attempt==0:
                        suggestions=[m.command for m in coach.options(game)]
                        row["suggestions"]=suggestions
                        context+=f"\nRejected {raw!r}: {e}. Choose any legal move, or copy a verified option: {suggestions}. PASS is legal."
                else:
                    if attempt: source="assisted correction"
                    break
            if outcome is None:
                command="PASS"
                outcome=game.play(command)
                source="referee pass after two invalid attempts"
            game.check()
            history.append((command, outcome['points'], source))
            emit(f"g{game_no}-t{turn:02}",dict(game=game_no,turn=turn,before=before,attempts=attempts,
                 command=command,source=source,outcome=outcome,after=game.state(),diagram=game.diagram()))
        totals.append(game.score)
        if game_no<len(seeds):
            note,finish=choose("Write one short general strategy tip for your next solo Scrabble game. Only the tip.",
                f"Score: {game.score}. Plays (command, points, source): {history}. Last board:\n{game.diagram()}\nPast notes: {notes}")
            if finish not in {"stop","length","max_tokens"}: raise RuntimeError(f"Unexpected reflection ending {finish}")
            notes.append(note.strip()[:350] if finish=="stop" else "")
            emit(f"note-{game_no}",dict(game=game_no,note=notes[-1],finish=finish))
    emit("series-result",dict(totals=totals,total=sum(totals),turns=TURNS*len(seeds)))
    return sum(totals)

def main():
    from trajectory import Client
    client=Client()
    tid=client.trajectories.create().tid
    def choose(instructions,prompt):
        response=client.chat.completions.create(model="policy",x_trajectory_id=tid,messages=[
            dict(role="system",content=instructions),dict(role="user",content=prompt)])
        choice=response.choices[0]
        return choice.message.content or "",choice.finish_reason
    def emit(key,payload):
        client.trajectories.log_event(tid,event_id=key,name="scrabble_event",payload=payload)
    ending="ERROR"
    try:
        points=play_series(choose,emit)
        # The event and the raw reward both preserve exact, unclipped points.
        client.trajectories.log_reward(tid,name="series_points",value=points,min_value=0,max_value=1000000)
        ending="ENV_DONE"
    finally:
        client.trajectories.complete(tid,termination_reason=ending)

if __name__=="__main__":
    main()
