"""Run five independent Scrabble games using Jev's typed decisions, one task per game."""
import os
import re
from permissive import BudgetStop, OutputBudgetExhausted, RETRY_LIMITS, match


def main():
    from trajectory import Client
    client = Client()
    tid = client.trajectories.create().tid
    bag = int(os.environ["BAG_NUMBER"])
    input_limit, output_limit, _ = RETRY_LIMITS
    inputs = outputs = calls = 0

    def emit(key, data):
        client.trajectories.log_event(tid, event_id=key, name="scrabble_event", payload=data)

    def choose(_rules, prompt):
        nonlocal inputs, outputs, calls
        if outputs >= output_limit:
            raise OutputBudgetExhausted()
        values = re.findall(r"^(\d+)\. ", prompt, re.M)
        if len(values) == 1:
            values.append("Ask again")
        instructions = "Choose the numbered legal move that will maximize your final solo Scrabble score."
        state = f"{prompt}\nRemaining game output tokens: {output_limit-outputs}."
        reservation = len((state+instructions+str(values)).encode())+256
        if inputs+reservation > input_limit:
            raise BudgetStop()
        calls += 1
        question = dict(type="choice", name=f"move_{calls}", instructions=instructions, choices=[dict(value=v) for v in values])
        resp = client.decisions.create(model="policy", input=state, questions=[question],
            x_trajectory_id=tid, idempotency_key=f"{tid}-move-{calls}")
        result = resp.result
        if result is None or result.choice not in values:
            raise RuntimeError("No final listed decision returned")
        usage = [result.usage.prompt_tokens,result.usage.completion_tokens] if result.usage else [None,None]
        inputs += reservation if usage[0] is None else usage[0]
        outputs += 1 if usage[1] is None else usage[1]
        emit(f"decision-{calls}",dict(call=calls,input=state,question=question,choice=result.choice,usage=usage))
        return result.choice, "stop"

    reason = "ERROR"
    try:
        result = match(bag, choose, emit, retry_choices=True, random_on_limit=True)
        if result["end_condition"] == "model-token budget":
            reason = "TRUNCATION"
        elif result["end_condition"] != "no valid model choice":
            for name,value in [("final_points",result["total"]),("tiles_placed",result["placed"])]:
                client.trajectories.log_reward(tid,name=name,value=value,min_value=0,
                    max_value=100 if name=="tiles_placed" else 100000,weight=int(name=="final_points"))
            reason = "ENV_DONE"
    except Exception as exc:
        body = getattr(exc, "body", None)
        detail = body.get("error", body) if isinstance(body, dict) else {}
        detail = detail if isinstance(detail, dict) else {}
        emit("game-error", dict(call=calls, exception=type(exc).__name__,
             status=getattr(exc, "status_code", None), code=detail.get("code"),
             message=str(detail.get("message") or str(exc))[:500]))
        raise
    finally:
        client.trajectories.complete(tid,termination_reason=reason)


if __name__ == "__main__":
    main()
