"""Read model-facing text and visible replies from hosted Scrabble steps in recorded order."""
import re


def read_calls(client, tid, bag=None):
    calls = []
    game = bag or 1
    last_turn = 0
    instructions = []
    for step in sorted(client.trajectories.steps.list(tid), key=lambda step: step.step_index):
        messages = []
        for msg in step.messages or []:
            if msg.role not in {"system", "user", "assistant"}:
                continue
            content = msg.content
            if isinstance(content, list):
                content = "".join(part.text for part in content if part.type == "text")
            if msg.role == "system" and isinstance(content, str):
                if content not in instructions:
                    instructions.append(content)
                messages.append(dict(role=msg.role, instruction=instructions.index(content)))
            else:
                messages.append(dict(role=msg.role, text=content))
        prompt = next((m.get("text") or "" for m in messages if m["role"] == "user"), "")
        turn = None
        if match := re.match(r"Game (\d+), turn (\d+)", prompt, re.I):
            game, turn = map(int, match.groups())
        elif match := re.match(r"Turn (\d+)", prompt, re.I):
            turn = int(match[1])
            if not bag and turn < last_turn:
                game += 1
        if turn is not None:
            last_turn = turn
        kind = "strategy note" if prompt.startswith("Score:") else "move" if turn else "other"
        reply = next((m for m in reversed(step.messages or []) if m.role == "assistant"), None)
        finish = reply.finish_reason if reply else None
        calls.append(dict(step=step.step_index, game=game, turn=turn, kind=kind,
                          messages=messages, finish=finish,
                          usage=[reply.prompt_tokens, reply.completion_tokens] if reply else None))
    return dict(instructions=instructions, calls=calls)
