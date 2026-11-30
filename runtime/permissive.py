"""Assisted Scrabble on the original hidden bags; every accepted move is referee-checked."""
import re
from collections import Counter

from fullbag import as_option, end_menu
from openplay import BudgetStop, SEEDS, Coach, Game, load_words
from strategy import menu

LIMITS = (100_000, 128_000, 32_768)
RULES = ("Choose a legal Scrabble move every turn, even when the list contains one option. "
         "Reply with the number of your chosen move. Aim to maximize your final score.")


def select_option(raw, options):
    words = {o["command"].split()[-1].upper(): o for o in reversed(options)}
    for token in re.findall(r"[A-Z]+|\d+", raw.upper()):
        if token in words:
            return words[token]
        if token.isdigit() and len(token) <= 2 and 1 <= int(token) <= len(options):
            return options[int(token)-1]
    return None


def match(bag, choose, emit):
    game = Game(SEEDS[bag-1], load_words())
    standard, full = Coach(game.words, 7), Coach(game.words, 15)
    counts = Counter()
    exchanges = turn = 0
    emit("bag-start", dict(bag=bag, initial=game.state()))
    while game.rack:
        options = menu(game, standard) if game.bag else end_menu(game, full)
        if game.bag and options[0]["command"].startswith(("PASS", "EXCHANGE")):
            extra = full.options(game, limit=7)
            if extra:
                options = [as_option(game, move) for move in extra]
        if not options or options[0]["command"] == "PASS" or exchanges >= 6:
            end = "no legal placement or exchange" if exchanges < 6 else "six consecutive exchanges"
            break
        before = game.state()
        listing = "\n".join(f"{i}. {o['command']} | +{o['points']} | keep {o['leave'] or 'none'}"
                            for i, o in enumerate(options, 1))
        prompt = (f"Turn {turn+1}. Rack {before['rack']}. Bag count {len(game.bag)}. "
                  f"Score {game.score}.\n{game.diagram()}\n{listing}")
        attempts = []
        selected = None
        end = "no valid model choice"
        for _ in range(3):
            try:
                raw, finish = choose(RULES, prompt)
            except BudgetStop:
                end = "model-token budget"
                break
            attempts.append(dict(raw=raw, finish=finish))
            if finish in {"length", "max_tokens"}:
                end = "reply cut off before a complete move"
                break
            if finish != "stop":
                raise RuntimeError(f"Unexpected provider ending: {finish}")
            pick = raw.strip()
            if pick in {str(i) for i in range(1, len(options)+1)}:
                selected = options[int(pick)-1]
                break
            attempts[-1]["error"] = "Reply with one listed move number."
            prompt += "\nPlease choose one listed number."
        if selected is None:
            emit("interrupted-choice", dict(turn=turn+1, attempts=attempts, reason=end))
            break
        source = "model menu choice"
        command = selected["command"]
        outcome = game.play(command)
        game.check()
        turn += 1
        counts[source] += 1
        exchanges = exchanges+1 if outcome["action"] == "exchange" else 0
        emit(f"g{bag}-t{turn:03}", dict(game=bag, turn=turn, before=before, after=game.state(),
             source=source, attempts=attempts, command=command, outcome=outcome, menu=options, diagram=game.diagram()))
    else:
        end = "all 100 tiles placed"
    result = dict(bag=bag, totals=[game.score], total=game.score, turns=turn, placed=len(game.board),
                  remaining_rack="".join(game.rack), remaining_bag=len(game.bag), end_condition=end,
                  move_sources=dict(counts))
    emit("series-result", result)
    return result
