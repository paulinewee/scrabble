"""Assisted Scrabble on the original hidden bags; every accepted move is referee-checked."""
import re
from collections import Counter

from fullbag import as_option, end_menu
from openplay import BudgetStop, SEEDS, Coach, Game, load_words
from strategy import greedy, menu

LIMITS = (100_000, 128_000, 32_768)
RULES = ("Pick a legal Scrabble move from the menu. Return just its number or listed word. "
         "You may rank options, e.g. 2, 1, 3. The first recognized option wins. "
         "AUTO delegates this and future turns to the highest-scoring menu option. "
         "Aim to use all tiles and score points. No explanation needed.")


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
    delegated = None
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
        selected = greedy(options)
        attempts = []
        if len(options) == 1:
            source = "only legal menu option"
        elif delegated:
            source = delegated
        else:
            prompt = (f"Turn {turn+1}. Rack {before['rack']}. Bag count {len(game.bag)}. "
                      f"Score {game.score}.\n{game.diagram()}\n" +
                      "\n".join(f"{i}. {o['command']} | +{o['points']} | keep {o['leave'] or 'none'}"
                                for i, o in enumerate(options, 1)))
            try:
                raw, finish = choose(RULES, prompt)
            except BudgetStop:
                delegated = source = "remaining allowance: referee choice"
            else:
                attempts.append(dict(raw=raw, finish=finish))
                if finish in {"length", "max_tokens"}:
                    end = "reply cut off before a complete move"
                    break
                if finish != "stop":
                    raise RuntimeError(f"Unexpected provider ending: {finish}")
                if raw.strip().upper().strip(".") == "AUTO":
                    delegated = source = "model delegated to referee"
                else:
                    choice = select_option(raw, options)
                    if choice:
                        selected, source = choice, "model menu choice"
                    else:
                        source = "unrecognized answer: referee choice"
                        attempts[-1]["error"] = "No listed option recognized."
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
