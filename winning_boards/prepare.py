"""Recover the winning model replay on each archived tile order, checking it against the referee."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(ROOT), str(ROOT / "runtime")]
from replays.cached_runs import read_index
from game import Game, load_words
from openplay import SEEDS, REPEAT_SEEDS

# Fixed independently of outcomes. These orders are exclusively for full-game evaluation.
TEST_SEEDS = (27041017, 27041033, 27041051)


def prepare():
    winners = {}
    for row in read_index():
        spec = row["spec"]
        if not spec.startswith("solo-scrabble-permissive-full-bag-") or "strategies-" in spec:
            continue
        if row.get("ending") != "ENV_DONE" or row.get("points") is None:
            continue
        series = "repeat" if "new-orders" in spec else "original"
        key = series, row["bag"]
        if key not in winners or (row["points"], row["trajectory_id"]) > (
                winners[key]["points"], winners[key]["trajectory_id"]):
            winners[key] = row
    assert len(winners) == len(SEEDS) + len(REPEAT_SEEDS)
    assert set(TEST_SEEDS).isdisjoint((*SEEDS, *REPEAT_SEEDS))
    words = load_words()
    cases, sources = {}, []
    for (series, bag), row in sorted(winners.items()):
        replay = json.loads((ROOT / "results" / row["trajectory_id"] / "moves.json").read_bytes())
        game = Game((REPEAT_SEEDS if series == "repeat" else SEEDS)[bag-1], words)
        n = 0
        for turn in replay["turns"]:
            before = game.state()
            assert before == turn["before"]
            menu = turn["menu"]
            choice = next(i for i, o in enumerate(menu, 1) if o["command"] == turn["command"])
            if len(menu) > 1 and turn["source"].startswith("model"):
                options = "\n".join(f"{i}. {o['command']} | +{o['points']} | keep {o['leave'] or 'none'}"
                                    for i, o in enumerate(menu, 1))
                prompt = (f"Turn {turn['turn']}. Rack {before['rack']}. Bag count {before['bag_count']}. "
                          f"Score {before['total']}.\n{game.diagram()}\n{options}")
                cases[f"{series}-{bag:02}-turn-{turn['turn']:02}"] = dict(prompt=prompt, answer=choice, options=len(menu))
                n += 1
            outcome = game.play(turn["command"])
            assert outcome["points"] == turn["outcome"]["points"] and game.state() == turn["after"]
        assert game.score == row["points"] and n > 0
        sources.append(dict(series=series, bag=bag, points=game.score, model=row["model"], cases=n,
                            run=row["run_id"], trajectory=row["trajectory_id"]))
    assert len({c["prompt"] for c in cases.values()}) == len(cases)
    return cases, sources


if __name__ == "__main__":
    cases, sources = prepare()
    (HERE / "cases.json").write_text(json.dumps(cases, sort_keys=True, indent=1) + "\n")
    (HERE / "sources.json").write_text(json.dumps(sources, indent=2) + "\n")
    print(len(cases), "decisions from", len(sources), "winning boards")
    print([(r["series"], r["bag"], r["points"]) for r in sources])
