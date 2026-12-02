"""Run the full-game leave-only policy on the tournament menus and original tile orders."""
import json
import sys

from prepare import ROOT, read_table
from permissive import match
from openplay import SEEDS


def run(table_path):
    values = read_table(table_path)
    turns = []
    bags = {}
    def record(_, event):
        if "outcome" in event:
            turns.append(event)

    for bag in range(1, len(SEEDS) + 1):
        summary = match(bag, None, record, leave_values=values)
        bags[bag] = {"summary": summary}
        print(bag, summary["total"], summary["end_condition"], flush=True)
    scores = [entry["summary"]["total"] for entry in bags.values()]
    result = dict(turns=turns, byBag=bags, summary=dict(total=sum(scores), totals=scores))
    (ROOT/"results"/"leave-reference.json").write_text(json.dumps(result))


if __name__ == "__main__":
    run(sys.argv[1])
