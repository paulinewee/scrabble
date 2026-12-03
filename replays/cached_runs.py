"""Read the saved Scrabble library without contacting Trajectory."""
import json
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

STRATEGIES = ("greedy", "longest", "combos", "seven")
CONTROLS = (
    *((f"strategy-{s}", f"strategy-{s}.json", "solo-scrabble-permissive-full-bag-strategies-"+s)
      for s in STRATEGIES),
    ("repeat-menu","repeat-menu-reference.json","solo-scrabble-permissive-full-bag-new-orders"),
    ("repeat-leave","repeat-leave-reference.json","solo-scrabble-permissive-full-bag-new-orders"),
    ("open", "greedy-reference.json", "solo-scrabble-open-full-bag-v1"),
    ("leave", "leave-reference.json", "solo-scrabble-permissive-full-bag-v2"),
    ("menu", "greedy-menu-reference.json", "solo-scrabble-permissive-full-bag-v2"),
)

def control_model(mode):
    if mode.startswith("strategy-"):
        return "local/" + mode
    return "local/leave" if mode.endswith("leave") else "local/greedy"


def read_index():
    path = ROOT/"results"/"library.json"
    rows = json.loads(path.read_bytes()) if path.exists() else []
    training_games = ROOT / "winning_boards" / "games.json"
    if training_games.exists():
        rows.extend(json.loads(training_games.read_bytes()))
    records = sorted((ROOT/"results").glob("jev-separate-decisions-game-[1-5]/record.json"))
    records += sorted((ROOT/"results").glob("repeat-jev-separate-decisions-game-*/record.json"))
    rows[:0] = [json.loads(record.read_bytes()) for record in records]
    return rows

@lru_cache(maxsize=256)
def final_positions(path, modified):
    turns = json.loads(path.read_bytes())["turns"]
    last = {turn["game"]: turn for turn in turns}
    return [dict(game=game, turn=turn["turn"], score=turn["after"]["total"], board=turn["after"]["board"])
            for game, turn in sorted(last.items())]

def finished_boards():
    entries = []
    for run in read_index():
        if run.get("ending") != "ENV_DONE":
            continue
        path = ROOT/"results"/run["trajectory_id"]/"moves.json"
        for position in final_positions(path, path.stat().st_mtime_ns):
            entries.append(dict(run=run["run_id"], model=run["model"], spec=run["spec"], name=run.get("name"), **position))
    for mode, filename, spec in CONTROLS:
        control=ROOT/"results"/filename
        if not control.exists():continue
        for position in final_positions(control, control.stat().st_mtime_ns):
            entries.append(dict(run="local-greedy-"+mode, model=control_model(mode), spec=spec, **position))
    return entries

@lru_cache(maxsize=512)
def recorded_usage(folder, moves_version, conversation_version):
    replay = json.loads((folder/"moves.json").read_bytes())
    calls = json.loads((folder/"conversation.json").read_bytes())["calls"]
    pairs = replay.get("usage")
    if pairs is None:
        pairs = [call.get("usage") for call in calls]
    def total(column):
        if not pairs or any(not p or p[column] is None for p in pairs):
            return None
        return sum(pair[column] for pair in pairs)
    return dict(input=total(0), output=total(1), replies=len(calls),
                finish=calls[-1].get("finish") if calls else None, link=replay.get("link"))

@lru_cache(maxsize=64)
def tradeoffs(path, modified):
    counts = {key: [0, 0] for key in ("length", "word_count")}
    for row in json.loads(path.read_bytes())["turns"]:
        menu = row["menu"]
        choice = next(o for o in menu if o["command"] == row["command"])
        points = max(o["points"] for o in menu)
        for key, count in counts.items():
            best = max(o[key] for o in menu)
            if all(o[key] < best for o in menu if o["points"] == points):
                count[1] += 1
                count[0] += int(choice[key] == best)
    return counts


def viewer_runs():
    runs=read_index()
    settings_file=ROOT/"results"/"run-settings.json"
    settings=json.loads(settings_file.read_bytes()) if settings_file.exists() else {}
    for run in runs:
        run["limits"]=run.get("limits") or settings.get(run["run_id"],{})
        if run.get("trajectory_id"):
            folder = ROOT/"results"/run["trajectory_id"]
            moves, conversation = folder/"moves.json", folder/"conversation.json"
            if moves.exists() and conversation.exists():
                if "full-bag-strategies-" in run["spec"]:
                    run["tradeoffs"] = tradeoffs(moves, moves.stat().st_mtime_ns)
                run["usage"] = recorded_usage(folder, moves.stat().st_mtime_ns, conversation.stat().st_mtime_ns)
    for mode, filename, spec in CONTROLS:
        ref=ROOT/"results"/filename
        if not ref.exists():continue
        control=json.loads(ref.read_text())
        games=[dict(bag=int(k),points=v["summary"]["total"],ending="ENV_DONE",recorded=True) for k,v in control["byBag"].items()]
        runs.append(dict(run_id="local-greedy-"+mode,trajectory_id=None,name="Leave value player" if mode.endswith("leave") else "Greedy reference",spec=spec,
                         model=control_model(mode),created=None,status="local reference",ending="ENV_DONE",recorded=len(control["turns"]),
                         points=control["summary"]["total"],local=True,games=games))
    return runs
