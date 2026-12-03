"""Read-only Trajectory sync and reproducible replay verification for the local run browser."""
import json
import fcntl
from concurrent.futures import ThreadPoolExecutor
import tempfile
from pathlib import Path
from collections import Counter
from replays.review import payload, ROOT, connect, LINKS, Game, Coach, load_words, SEEDS as OLD, TURNS, reference
from strategy import SEEDS, FRESH, menu, greedy, parse_pick
from replays.conversations import read_calls
from replays.cached_runs import read_index
from experiments.pilot import AGENT

INDEX = ROOT/"results"/"library.json"
TERMINAL = {"completed","failed","cancelled"}

def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as tmp:
        json.dump(value,tmp,ensure_ascii=False)
    Path(tmp.name).replace(path)

def check_replay(turns, summary, strategy):
    words=load_words()
    seeds=SEEDS if strategy else OLD
    coach=Coach(words,max_length=7 if strategy else 4)
    baseline=[]
    for number,seed in enumerate(seeds,1):
        game=Game(seed,words)
        seen=[r for r in turns if r["game"]==number]
        for expected,r in enumerate(seen,1):
            assert expected==r["turn"] and r["before"]==game.state()
            if strategy:
                choices=menu(game,coach)
                assert choices==r["menu"]
                if r["source"].startswith("model"):
                    pick=int(parse_pick(r["attempts"][-1]["raw"],{str(i) for i in range(1,len(choices)+1)}))-1
                    assert 0<=pick<len(choices) and choices[pick]["command"]==r["command"]
            assert game.play(r["command"])==r["outcome"]
            assert r["after"]==game.state()
            game.check()
        if summary:
            assert len(seen)==TURNS and game.score==summary["totals"][number-1]
        if strategy:
            control=Game(seed,words)
            for _ in range(TURNS):
                control.play(greedy(menu(control,coach))["command"])
            baseline.append(control.score)
        else:
            baseline.append(reference(seed,words,coach))
    if summary:
        assert sum(summary["totals"])==summary["total"] and len(turns)==summary["turns"]==len(seeds)*TURNS
    return baseline

def check_full_bag(turns, summary):
    import fullbag
    words=load_words()
    game=Game(fullbag.SEED,words)
    for i,r in enumerate(turns,1):
        assert r["turn"]==i and r["game"]==1 and game.state()==r["before"]
        if r["source"].startswith("model"):
            menu=r["menu"]
            pick=int(parse_pick(r["attempts"][-1]["raw"],{str(i) for i in range(1,len(menu)+1)}))
            assert menu[pick-1]["command"]==r["command"]
        assert game.play(r["command"])==r["outcome"] and game.state()==r["after"]
        game.check()
    if summary:
        assert game.score==summary["total"] and len(game.board)==summary["placed"] and len(turns)==summary["turns"]
        assert len(game.bag)==summary["remaining_bag"] and "".join(game.rack)==summary["remaining_rack"]
        if summary["end_condition"]=="all 100 tiles placed": assert len(game.board)==100
    return fullbag.match(None,lambda *_:None,words=words)

def check_openplay(turns,summary,bag,seeds=None):
    from openplay import SEEDS as bags,resolve,play_ranked
    game=Game((seeds or bags)[bag-1],load_words())
    for i,r in enumerate(turns,1):
        assert r["game"]==bag and i==r["turn"] and r["before"]==game.state()
        if r["attempts"] and "options" in r["attempts"][0]:
            accepted=None
            for attempt in r["attempts"]:
                check={}
                try:
                    accepted=play_ranked(game,attempt["raw"],check)
                except ValueError:
                    assert "error" in attempt
                assert check["options"]==attempt["options"]
            if accepted:
                assert accepted==(r["command"],r["source"],r["outcome"])
            else:
                assert r["command"]=="PASS" and game.play("PASS")==r["outcome"]
        else:
            if "menu" in r:
                from permissive import select_option,explicit_choice,random_option
                from strategy import greedy
                options=r["menu"]
                if r["source"]=="model menu choice":
                    raw=r["attempts"][-1]["raw"]
                    choice=explicit_choice(raw,options) if r.get("choice_format")=="explicit" else select_option(raw,options)
                elif r["source"] in {"random: reply output limit","random: game output limit"}:
                    choice=random_option(bag,i,options)
                else:
                    choice=greedy(options)
                assert choice and choice["command"]==r["command"]
            elif r["source"].startswith("model"):
                cmd,source=resolve(game,r["attempts"][-1]["raw"])
                assert (cmd,source)==(r["command"],r["source"])
            assert game.play(r["command"])==r["outcome"]
        assert game.state()==r["after"]
        game.check()
    if summary:
        assert summary["total"]==game.score and summary["placed"]==len(game.board) and summary["turns"]==len(turns)
        assert summary["remaining_bag"]==len(game.bag) and summary["remaining_rack"]=="".join(game.rack)

def download(c,run,tid,strategy,path,known_rules,full_bag=False,open_bag=None,ended=False,seeds=None):
    turns=[]
    notes={}
    decisions=[]
    game_error=None
    summary=None
    for event in c.trajectories.list_events(tid):
        key=event.event_id
        if key.startswith("g") and "-t" in key:
            content=payload(event.event,"attempts")
            if content: turns.append(content)
        elif key.startswith("decision-"):
            record=payload(event.event,"question")
            if record: decisions.append(record)
        elif key=="game-error":
            game_error=payload(event.event,"exception")
        elif key=="series-result":
            summary=payload(event.event,"totals")
        elif key.startswith("note-"):
            content=payload(event.event,"note")
            if content: notes[content["game"]]=content["note"]
    turns.sort(key=lambda r:(r["game"],r["turn"]))
    data=dict(run_id=run.eval_run_id,trajectory_id=tid,link=LINKS.evaluation(run.eval_run_id,trajectory_id=tid),
              summary=summary,notes=notes,turns=turns,sources=dict(Counter(r["source"] for r in turns)))
    if game_error:
        data["game_error"]=game_error
    if ended or run.status in TERMINAL:
        traj=c.trajectories.retrieve(tid,include_reward_components=True)
        data["ending"]=traj.termination_reason
        data["rewards"]=[r.model_dump(mode="json") for r in traj.reward_components or []]
        usage=[]
        for step in c.trajectories.steps.list(tid):
            msgs=[m for m in step.messages or [] if m.role=="assistant"]
            if msgs: usage.append((msgs[-1].prompt_tokens,msgs[-1].completion_tokens))
        data["usage"]=usage
        if open_bag:
            data["bag"]=open_bag
            check_openplay(turns,summary,open_bag,seeds)
        elif full_bag and (summary or turns):
            control=check_full_bag(turns,summary)
            data["baseline"]=control["totals"]
            data["greedy_full_bag"]=control
        elif known_rules and (summary or turns):
            data["baseline"]=check_replay(turns,summary,strategy)
        elif summary:
            # New experiment versions can use other seeds or horizons.
            assert sum(summary["totals"])==summary["total"]
    if decisions:
        calls=[]
        for d in sorted(decisions,key=lambda entry:entry["call"]):
            calls.append(dict(game=open_bag,turn=int(d["input"].split()[1].rstrip(".")),step=d["call"],
                kind="move",finish="stop",usage=d["usage"],messages=[
                    dict(role="user",text=json.dumps({"input":d["input"],"questions":[d["question"]]},ensure_ascii=False,indent=2)),
                    dict(role="assistant",text=d["choice"])]))
        data["usage"]=[call["usage"] for call in calls]
        save(path.with_name("conversation.json"),dict(instructions=[],calls=calls,finished=bool(data.get("ending"))))
    save(path,data)

def sync(prefix=None):
    INDEX.parent.mkdir(parents=True,exist_ok=True)
    with (INDEX.parent/".sync.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        return sync_locked(prefix)

def sync_locked(prefix=None):
    c=connect()
    items=[row for row in json.loads(INDEX.read_bytes()) if not row["spec"].startswith(prefix)] if prefix and INDEX.exists() else []
    jobs=[]
    settings_path=INDEX.with_name("run-settings.json")
    settings=json.loads(settings_path.read_bytes()) if prefix and settings_path.exists() else {}
    specs=[s for s in c.benchmarks.list(search=prefix or "scrabble",latest_only=False)
           if s.agent_id==AGENT and s.name.lower().startswith(prefix or "solo-scrabble")
           and not s.name.startswith("solo-scrabble-winning-boards-")]
    from openplay import REPEAT_SEEDS
    def fetch(job):
        run,spec,t,base,bag=job
        tid=t.trajectory_id
        path=ROOT/"results"/tid/"moves.json"
        data=json.loads(path.read_text()) if path.exists() else {}
        if not data.get("ending") or (bag and data.get("bag")!=bag):
            download(c,run,tid,base["strategy"],path,spec.name in {"solo-scrabble-sequential-8turn-v1","solo-scrabble-legal-strategy-v2","solo-scrabble-legal-strategy-v2-1"},
                     full_bag=spec.name=="solo-scrabble-full-bag-v1",open_bag=bag,ended=bool(t.termination_reason),seeds=REPEAT_SEEDS if "-new-orders" in spec.name else None)
            data=json.loads(path.read_text())
        archive=path.with_name("conversation.json")
        if not (archive.exists() and data.get("ending") and json.loads(archive.read_text()).get("finished")):
            if data.get("usage") and "jev-decision-v1" in spec.name and archive.exists():
                conversation=json.loads(archive.read_text())
            else:
                conversation=read_calls(c,tid,bag)
            save(archive,dict(conversation,finished=bool(data.get("ending"))))
        summary=data.get("summary") or {}
        moves=data.get("turns",[])
        backups=sum(any(any(o.get("selected") for o in a.get("options",[])[1:]) for a in row["attempts"]) for row in moves)
        last=moves[-1]["after"] if moves else {}
        return dict(base,backup_plays=backups,visible_score=last.get("total"),
                    visible_tiles=len(last.get("board",{})),trajectory_id=tid,ending=data.get("ending"),recorded=len(data.get("turns",[])),
                    points=summary.get("total"),bag=bag,placed=summary.get("placed"),end_condition=summary.get("end_condition"))
    for spec in specs:
        open_play=spec.name.startswith(("solo-scrabble-open-full-bag","solo-scrabble-ranked-full-bag","solo-scrabble-catalog-full-bag","solo-scrabble-permissive-full-bag"))
        bags={t.task_id:int(t.env_vars["BAG_NUMBER"]) for t in c.benchmarks.tasks.list(spec.bench_id)} if open_play else {}
        for run in c.evals.runs.list(spec.bench_id):
            if run.display_name=="Permissive Play · diagnostic":continue
            settings[run.eval_run_id]=run.options.model_dump(mode="json",exclude_none=True)
            base=dict(run_id=run.eval_run_id,name=run.display_name or spec.name,spec=spec.name,
                      created=run.created_at.isoformat(),model=run.base_model_slug,status=run.status,
                      strategy=spec.name.startswith("solo-scrabble-legal-strategy"))
            trajectories=list(c.trajectories.list(eval_run_id=run.eval_run_id))
            if not trajectories: items.append(dict(base,trajectory_id=None))
            jobs.extend((run,spec,t,base,bags.get(t.task_id)) for t in trajectories)
    with ThreadPoolExecutor(max_workers=5) as pool:
        items.extend(pool.map(fetch,jobs))
    items.sort(key=lambda r:(r["created"],-(r.get("bag") or 0)),reverse=True)
    save(INDEX.with_name("run-settings.json"),settings)
    save(INDEX,items)
    return items

if __name__=="__main__":
    print([(r["run_id"],r["status"]) for r in sync()])
