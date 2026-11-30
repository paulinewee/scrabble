"""Read the saved Scrabble library without contacting Trajectory."""
import json
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent

def read_index():
    path = ROOT/"results"/"library.json"
    return json.loads(path.read_bytes()) if path.exists() else []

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

def viewer_runs():
    runs=read_index()
    settings_file=ROOT/"results"/"run-settings.json"
    settings=json.loads(settings_file.read_bytes()) if settings_file.exists() else {}
    for run in runs:
        run["limits"]=settings.get(run["run_id"],{})
    ref=ROOT/"results"/"greedy-reference.json"
    if ref.exists():
        control=json.loads(ref.read_text())
        games=[dict(bag=int(k),points=v["summary"]["total"],ending="ENV_DONE",recorded=True) for k,v in control["byBag"].items()]
        runs.append(dict(run_id="local-greedy-open",trajectory_id=None,name="Greedy reference",spec="solo-scrabble-open-full-bag-v1",
                         model="local/greedy",created=None,status="local reference",ending="ENV_DONE",recorded=len(control["turns"]),
                         points=control["summary"]["total"],local=True,games=games))
    return runs
