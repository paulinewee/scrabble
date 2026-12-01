"""Read the saved Scrabble library without contacting Trajectory."""
import json
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent

def read_index():
    path = ROOT/"results"/"library.json"
    rows = json.loads(path.read_bytes()) if path.exists() else []
    decision_record = ROOT/"results"/"jev-separate-decisions-game-1"/"record.json"
    if decision_record.exists():
        rows.insert(0,json.loads(decision_record.read_bytes()))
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
            entries.append(dict(run=run["run_id"], model=run["model"], spec=run["spec"], **position))
    control = ROOT/"results"/"greedy-reference.json"
    if control.exists():
        for position in final_positions(control, control.stat().st_mtime_ns):
            entries.append(dict(run="local-greedy-open", model="local/greedy", spec="solo-scrabble-open-full-bag-v1", **position))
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

def viewer_runs():
    runs=read_index()
    settings_file=ROOT/"results"/"run-settings.json"
    settings=json.loads(settings_file.read_bytes()) if settings_file.exists() else {}
    for run in runs:
        run["limits"]=settings.get(run["run_id"],{})
        if run.get("trajectory_id"):
            folder = ROOT/"results"/run["trajectory_id"]
            moves, conversation = folder/"moves.json", folder/"conversation.json"
            if moves.exists() and conversation.exists():
                run["usage"] = recorded_usage(folder, moves.stat().st_mtime_ns, conversation.stat().st_mtime_ns)
    ref=ROOT/"results"/"greedy-reference.json"
    if ref.exists():
        control=json.loads(ref.read_text())
        games=[dict(bag=int(k),points=v["summary"]["total"],ending="ENV_DONE",recorded=True) for k,v in control["byBag"].items()]
        runs.append(dict(run_id="local-greedy-open",trajectory_id=None,name="Greedy reference",spec="solo-scrabble-open-full-bag-v1",
                         model="local/greedy",created=None,status="local reference",ending="ENV_DONE",recorded=len(control["turns"]),
                         points=control["summary"]["total"],local=True,games=games))
    return runs
