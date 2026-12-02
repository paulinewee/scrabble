"""Assisted Scrabble on the original hidden bags; every accepted move is referee-checked."""
import random
import re
from collections import Counter

from fullbag import as_option, end_menu
from openplay import BudgetStop, SEEDS, Coach, Game, load_words
from strategy import greedy, menu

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


RETRY_LIMITS = (100_000, 65_536, 2_048)
RETRY_RULES = ("Choose the move you want. Aim for the highest final game score. "
               "Start your reply with PICK followed by its number, for example PICK 2. "
               "The number is enough. Choose even if the menu has only one move.")


def explicit_choice(raw, options):
    """Read a declared choice, never a score, coordinate or arbitrary number in prose."""
    lines = [line.strip().replace("**", "").replace("`", "") for line in raw.splitlines() if line.strip()]
    picks = set()
    for index,line in enumerate(lines):
        if index not in (0,len(lines)-1) and not re.match(r"^(?:I |I'|Choosing |Final answer:|PICK |My choice )",line,re.I):
            continue
        declared = re.match(
            r"^(?:(?:I'm choosing|I choose|I pick|Choosing|I'll play|My choice is|Final answer:)\s+)?"
            r"(?:(?:move|option|pick|choice)\s+)?#?([1-7])(?=$|[.:,)\s—-])", line, re.I)
        if not declared:
            continue
        suffix = line[declared.end():].strip()
        if suffix and suffix[0] not in ".:,)—-":
            continue
        if re.match(r"^[.:,)—-]*\s*(?:or\b|[1-7]\b)", suffix, re.I):
            return None
        picks.add(int(declared[1]))
    if len(picks)==1:
        n = picks.pop()
        if n<=len(options):
            return options[n-1]
    return None


class OutputBudgetExhausted(BudgetStop):
    pass


def random_option(bag, turn, options):
    # Independent of the hidden tile order and identical for a given replay.
    return random.Random(f"menu-fallback:{bag}:{turn}").choice(options)


STRATEGY_HINTS = {
    "default": "",
    "longest": " When deciding between otherwise promising moves, favor the longest main word.",
    "combos": " When deciding between otherwise promising moves, favor the move that scores the most separate words.",
}


def describe_options(game, options):
    for option in options:
        cmd = option["command"]
        words = [] if cmd.startswith(("PASS", "EXCHANGE")) else game.plan(cmd).words
        option.update(length=len(words[0]["word"]) if words else 0, word_count=len(words))


def fixed_pick(options, policy):
    def priority(option):
        if policy == "longest":
            return option["length"]
        if policy == "combos":
            return option["word_count"]
        if policy == "seven":
            return int(option["length"] == 7)
        if policy == "greedy":
            return 0
        raise ValueError(policy)
    return min(options, key=lambda o: (-priority(o), -o["points"], o["command"]))


def match(bag, choose, emit, retry_choices=False, random_on_limit=False, greedy_reference=False, leave_values=None, seeds=SEEDS, digit_only=False, strategy=None, fixed_policy=None):
    game = Game(seeds[bag-1], load_words())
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
        if strategy or fixed_policy:
            describe_options(game, options)
        listing = "\n".join(f"{i}. {o['command']} | +{o['points']} | keep {o['leave'] or 'none'}"
                            + (f" | main letters {o['length']} | words scored {o['word_count']}" if strategy or fixed_policy else "")
                            for i, o in enumerate(options, 1))
        prompt = (f"Turn {turn+1}. Rack {before['rack']}. Bag count {len(game.bag)}. "
                  f"Score {game.score}.\n{game.diagram()}\n{listing}")
        rules = RETRY_RULES if retry_choices else RULES
        if digit_only:
            rules = ("Maximize your final solo Scrabble score. Pick one listed move. "
                     "Your entire response must be one digit. No words, punctuation, markdown, or explanation.")
            prompt += (f"\nAllowed answers: {', '.join(str(i) for i in range(1,len(options)+1))}. "
                       "Send just the digit for your move, like 1. End your reply immediately after the digit.")
        if strategy:
            rules += STRATEGY_HINTS[strategy]
        attempts = []
        selected = None
        source = "model menu choice"
        end = "no valid model choice"
        if leave_values is not None:
            source = "leave value menu choice"
            for option in options:
                option["leave_value"] = leave_values["".join(sorted(option["leave"]))]
            selected = min(options, key=lambda o: (-o["leave_value"], -o["points"], o["command"]))
        elif fixed_policy:
            source = f"fixed {fixed_policy} choice"
            selected = fixed_pick(options, fixed_policy)
        elif greedy_reference:
            source = "greedy menu choice"
            selected = greedy(options)
        for _ in range(3):
            if selected is not None:
                break
            try:
                raw, finish = choose(rules, prompt)
            except OutputBudgetExhausted:
                if not random_on_limit:
                    raise
                source = "random: game output limit"
                selected = random_option(bag, turn+1, options)
                break
            except BudgetStop:
                end = "model-token budget"
                break
            attempts.append(dict(raw=raw, finish=finish))
            if finish in {"length", "max_tokens"}:
                end = "reply cut off before a complete move"
                if random_on_limit:
                    source = "random: reply output limit"
                    selected = random_option(bag, turn+1, options)
                    break
                if retry_choices:
                    attempts[-1]["error"] = "Reply cut off. Send just PICK and its number."
                    prompt += "\nSend only one digit." if digit_only else "\nYour reply was cut off. Send only PICK and the number."
                    continue
                break
            if finish != "stop":
                raise RuntimeError(f"Unexpected provider ending: {finish}")
            end = "no valid model choice"
            if retry_choices and not digit_only:
                selected = explicit_choice(raw, options)
                if selected is not None:
                    break
            pick = raw.strip()
            if pick in {str(i) for i in range(1, len(options)+1)}:
                selected = options[int(pick)-1]
                break
            attempts[-1]["error"] = "Reply with one listed move number."
            prompt += "\nPlease choose one listed number."
        if selected is None:
            emit("interrupted-choice", dict(turn=turn+1, attempts=attempts, reason=end))
            break
        command = selected["command"]
        outcome = game.play(command)
        game.check()
        turn += 1
        counts[source] += 1
        exchanges = exchanges+1 if outcome["action"] == "exchange" else 0
        emit(f"g{bag}-t{turn:03}", dict(game=bag, turn=turn, before=before, after=game.state(),
             source=source, attempts=attempts, **({"choice_format":"digit" if digit_only else "explicit"} if retry_choices else {}), command=command, outcome=outcome, menu=options, diagram=game.diagram()))
    else:
        end = "all 100 tiles placed"
    result = dict(bag=bag, totals=[game.score], total=game.score, turns=turn, placed=len(game.board),
                  remaining_rack="".join(game.rack), remaining_bag=len(game.bag), end_condition=end,
                  move_sources=dict(counts))
    emit("series-result", result)
    return result
