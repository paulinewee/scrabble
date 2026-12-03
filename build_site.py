"""Build a host-independent, read-only snapshot from the saved Scrabble games."""
import json
import shutil
from pathlib import Path

from replays.cached_runs import CONTROLS, ROOT, finished_boards, viewer_runs


def build(destination):
    destination.mkdir(parents=True, exist_ok=True)
    shutil.copytree(ROOT/"viewer", destination, dirs_exist_ok=True)
    shutil.copyfile(ROOT/"runtime"/"enable1.txt", destination/"enable1.txt")
    page = destination/"index.html"
    page.write_text(page.read_text().replace('<html lang="en">', '<html lang="en" data-snapshot>'))
    api = destination/"api"
    for name in ("conversation", "replay"):
        (api/name).mkdir(parents=True, exist_ok=True)
    runs = viewer_runs()
    (api/"runs.json").write_text(json.dumps({"runs": runs, "syncing": False, "error": None}))
    (api/"boards.json").write_text(json.dumps(finished_boards()))
    for run in runs:
        tid = run.get("trajectory_id")
        if tid:
            source = ROOT/"results"/tid
            shutil.copyfile(source/"moves.json", api/"replay"/(tid+".json"))
            shutil.copyfile(source/"conversation.json", api/"conversation"/(tid+".json"))
    for mode, filename, _ in CONTROLS:
        control = ROOT/"results"/filename
        if control.exists():
            shutil.copyfile(control, api/("control.json" if mode=="open" else f"{mode}-control.json"))
    (destination/".nojekyll").touch()


if __name__ == "__main__":
    build(ROOT/"dist")
