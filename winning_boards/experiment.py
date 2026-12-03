"""One private demonstration per training task, one fresh full game per test task."""
import json
import os
import re
from pathlib import Path

from permissive import match

RULES = ("Choose a numbered legal move to maximize your final score in solo Scrabble. "
         "Rows A–O, columns 1–15. On empty squares 3/2 mean triple/double word and "
         "#/+ mean triple/double letter. Lowercase tiles are blanks. Playing all seven "
         "rack tiles earns 50 extra points. Reply with just the number.")


def pick(raw):
    result = re.fullmatch(r"(?:PICK\s+)?([1-7])[.!]?", raw.strip(), re.I)
    return result[1] if result else ""


def grade(raw, finish, case):
    if finish in ("length", "max_tokens"):
        return "TRUNCATION", None
    if finish != "stop":
        return "ERROR", None
    choice = pick(raw)
    # A completed but malformed answer earns zero, just like a wrong choice.
    return "ENV_DONE", int(bool(choice) and int(choice) == case["answer"])


def main():
    from trajectory import Client
    client = Client()
    tid = client.trajectories.create().tid
    reason = "ERROR"

    def ask(prompt):
        response = client.chat.completions.create(model="policy", x_trajectory_id=tid,
            messages=[dict(role="system", content=RULES), dict(role="user", content=prompt)])
        answer = response.choices[0]
        return answer.message.content or "", answer.finish_reason

    def emit(key, data):
        client.trajectories.log_event(tid, event_id=key, name="scrabble_event", payload=data)

    try:
        if "CASE" in os.environ:
            case = json.loads(Path(__file__).with_name("cases.json").read_bytes())[os.environ["CASE"]]
            raw, finish = ask(case["prompt"])
            ending, score = grade(raw, finish, case)
            emit("choice", dict(case=os.environ["CASE"], reply=raw, finish=finish,
                                answer=case["answer"], score=score))
            if score is not None:
                client.trajectories.log_reward(tid, name="matches_winning_move", value=score,
                                               min_value=0, max_value=1)
            reason = ending
        else:
            def choose(_, prompt):
                raw, finish = ask(prompt)
                return pick(raw), finish
            result = match(1, choose, emit, seeds=(int(os.environ["SEED"]),))
            if result["end_condition"] in ("all 100 tiles placed", "no legal placement or exchange",
                                           "six consecutive exchanges"):
                client.trajectories.log_reward(tid, name="final_points", value=result["total"],
                                               min_value=0, max_value=5000)
                reason = "ENV_DONE"
            elif "cut off" in result["end_condition"] or "budget" in result["end_condition"]:
                reason = "TRUNCATION"
    finally:
        client.trajectories.complete(tid, termination_reason=reason)


if __name__ == "__main__":
    main()
