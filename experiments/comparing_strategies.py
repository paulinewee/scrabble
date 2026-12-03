"""Compare fixed move priorities and one-sentence prompt changes on five matched games."""
import sys
from experiments.repeat_tournament import BAGS, LINKS, connect, ensure_ready, submit
from permissive import RETRY_LIMITS, STRATEGY_HINTS, match
from replays.library import ROOT, save

PREFIX = "solo-scrabble-permissive-full-bag-strategies-"
MODEL = "thinkingmachines/Inkling-2-Mini"


def local(policy):
    turns = []
    def record(_, row):
        if "outcome" in row:
            turns.append(row)
    bags = {bag: {"summary": match(bag, None, record, fixed_policy=policy)} for bag in BAGS}
    totals = [entry["summary"]["total"] for entry in bags.values()]
    save(ROOT/"results"/f"strategy-{policy}.json", dict(turns=turns, byBag=bags, summary=dict(total=sum(totals), totals=totals)))
    print(policy, totals, flush=True)


def launch(retry=False, repeat=False):
    client = connect()
    model = next(m for m in client.evals.list_models().items if m.base_model_slug == MODEL)
    inputs, outputs, reply = RETRY_LIMITS
    bags = (3,) if retry else BAGS
    strategies = ("default",) if retry or repeat else STRATEGY_HINTS
    if len(bags)*len(strategies)*(model.pricing.input*inputs + model.pricing.output*outputs)/1e6 > (0.053 if retry else 0.27 if repeat else 0.79):
        raise ValueError("Current price exceeds the model-token ceiling.")
    for strategy in strategies:
        name = PREFIX+strategy+("-full-bag-retry-games-3" if retry else "")
        bid = ensure_ready(client, bags, name, "Matched tile orders with a digit-only reply. " + STRATEGY_HINTS[strategy],
                           command=f"python /app/openplay.py --permissive --digit-only --strategy={strategy}")
        title = f"Comparing Strategies · Inkling Mini · {strategy}" + (" · repeat" if repeat else "")
        existing = list(client.evals.runs.list(bid))
        run = next((r for r in existing if r.base_model_slug == MODEL and r.display_name == title), None)
        if run is None:
            run = submit(client, bench_id=bid, base_model_slug=MODEL, display_name=title,
                         idempotency_key=bid+("-inkling-mini-repeat-1" if repeat else "-inkling-mini"), options=dict(val_num_tasks=len(bags), val_trajectories_per_task=1,
                         val_max_concurrent_trajectories=len(bags), reasoning_effort="low", max_output_tokens_per_turn=reply,
                         max_output_tokens_per_trajectory=outputs, max_turns_per_trajectory=500, trajectory_timeout_seconds=5400))
        print("RUN", strategy, LINKS.evaluation(run.eval_run_id), flush=True)


if __name__ == "__main__":
    if sys.argv[1:] == ["--launch"]:
        launch()
    elif sys.argv[1:] == ["--retry-default"]:
        launch(retry=True)
    elif sys.argv[1:] == ["--repeat-default"]:
        launch(repeat=True)
    elif sys.argv[1:] == ["--local"]:
        from concurrent.futures import ProcessPoolExecutor
        with ProcessPoolExecutor(max_workers=4) as pool:
            list(pool.map(local, ("greedy", "longest", "combos", "seven")))
