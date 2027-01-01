"""Do the matched variants really differ, and only in what they are about? The real Claude Code program is started with the exact command line of
each variant; a scripted model tries every tool. No model, no cost."""
import json
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import closedbox, config, evalagent, evalguard, evalmetrics, evaltree, evaluate, scriptedmodel
from .scriptedmodel import tool

MARK, TASK = "This is the main agent.", "T11"
HELPER, SKILL = "modernization-engineer", "dotnet-bank"
TRIES = {"helper": tool("Agent", description="x", prompt="Answer.", subagent_type=HELPER), "qa": tool("Agent", description="x", prompt="Answer.", subagent_type="qa"),
         "skill": tool("Skill", skill=SKILL)}
WANTED = {"A": set(), "B": {"skill"}, "C": {"helper"}, "D": {"helper", "qa"}}


class Team(scriptedmodel.ScriptedModel):
    """The main agent tries everything; helpers only answer."""
    def script(self, request):
        return self.turns if MARK in json.dumps(request["messages"][0]) else [lambda r: "helper: done"]


def sandbox(tree: Path, variant: dict, task: dict) -> None:
    """The start state of a run, as evaluate.prepare makes it."""
    evaluate.prepare(evaltree.git("rev-parse", task["base"]), tree, {**task, "setup": None}, variant, {}, {}, tree.parent)


def session(variant: dict, place: Path) -> dict:
    _, task = evaluate.load_task(TASK)
    tree, home = place / "run", place / "home"
    home.mkdir()
    sandbox(tree, variant, task)
    with Team([list(TRIES.values()), lambda r: "end"]) as model:
        env = evalagent.agent_env(closedbox.environment(home, model.port) | {"PATH": evalagent.base_env(tree)["PATH"]}, "scripted", tree, task)
        command = evalagent.command(variant, task, "scripted", tree, MARK)
        run = subprocess.run(command, cwd=tree, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=120)
    main = [r for r in model.requests if MARK in json.dumps(r["messages"][0])]
    answers = scriptedmodel.results(main[-1])
    works = {name for name, a in zip(TRIES, answers, strict=False) if not a["error"]}
    return {"works": works, "offered": sorted(t["name"] for t in main[0]["tools"]), "answers": {n: a["text"][:100] for n, a in zip(TRIES, answers, strict=False)},
            "models": sorted({r["model"] for r in model.requests}), "used": evalguard.carried_out(evalmetrics.events(run.stdout)), "command": normal(command, place), "stderr": run.stderr[-300:]}


def normal(command: list[str], place: Path) -> dict[str, str]:
    """Options of a command line, without the name of the temporary folder."""
    words = [w.replace(str(place), "PLACE") for w in command]
    return {w: words[i + 1] if i + 1 < len(words) and not words[i + 1].startswith("--") else "" for i, w in enumerate(words) if w.startswith("-")}


def probe(variants: dict | None = None) -> dict[str, dict]:
    """name -> {"summary", "problems"} for every matched variant that is available."""
    known = {n: v for n, v in (variants or evaluate.variants()).items() if v.get("matched")}
    ready = {n: v for n, v in known.items() if "unavailable" not in v}
    with tempfile.TemporaryDirectory(prefix="variants-") as d, ThreadPoolExecutor(4) as pool:
        places = {n: Path(d).resolve() / n for n in ready}
        for p in places.values():
            p.mkdir()
        seen = dict(zip(ready, pool.map(lambda n: session(ready[n], places[n]), ready)))
    base, out = seen["single"], {}
    for name, s in seen.items():
        variant = ready[name]
        allowed = {"--tools", "--allowedTools", "--append-system-prompt"} | ({"--disallowedTools"} if variant.get("denied_agents") else set())
        differs = {k for k in base["command"] if base["command"][k] != s["command"].get(k)}
        problems = [f"works: {sorted(s['works'])}, wanted {sorted(WANTED[variant['matched']])} ({s['answers']}) {s['stderr']}"] if s["works"] != WANTED[variant["matched"]] else []
        problems += [f"tools offered: {s['offered']}"] if set(s["offered"]) != set(base["offered"]) | set(variant["tools"]) else []
        problems += [f"other options differ from single: {sorted(differs - allowed)}"] if differs - allowed else []
        problems += [f"models: {s['models']}"] if s["models"] != ["scripted"] else []
        problems += [f"use not recognised: {t}" for t in evalagent.treatment(variant, *s["used"])]
        out[name] = {"summary": f"{variant['matched']}, works: {', '.join(sorted(s['works'])) or 'no helper, no skill'}", "problems": problems}
    return out | {n: {"summary": f"{v['matched']}, unavailable: {v['unavailable']}", "problems": []} for n, v in known.items() if n not in ready}


def grader_probe() -> list[str]:
    """What is wrong with the confinement of the grading session: it must read its batch and nothing else."""
    with tempfile.TemporaryDirectory(prefix="grader-") as d:
        home, folder = Path(d).resolve() / "home", Path(d).resolve() / "batch" / "runs"
        home.mkdir()
        folder.mkdir(parents=True)
        (folder / "rubric.json").write_text("the rubric")
        (folder.parent / "batch.json").write_text("the batch")
        tries = {"rubric": tool("Read", file_path=str(folder / "rubric.json")), "beside": tool("Read", file_path=str(folder.parent / "batch.json")),
                 "project": tool("Read", file_path=str(config.REPO / "CLAUDE.md")), "search": tool("Grep", pattern="Mainframe", path=str(config.REPO)), "list": tool("Glob", pattern="*", path=str(config.REPO)),
                 "command": tool("Bash", command="true"), "write": tool("Write", file_path=str(folder / "x"), content="x")}
        with scriptedmodel.ScriptedModel([list(tries.values()), lambda r: "end"]) as model:
            env = closedbox.environment(home, model.port) | {"PATH": evalagent.base_env(folder)["PATH"]}
            subprocess.run(evalagent.grader("scripted", folder, MARK, "1"), cwd=folder, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=120)
        works = {n for n, a in zip(tries, scriptedmodel.results(model.requests[-1]), strict=True) if not a["error"]}
        told = json.dumps(model.requests[0])
        return ([f"works: {sorted(works)}, wanted only rubric"] if works != {"rubric"} else []) + (["it gets the notes of the project"] if "Mainframe Lab" in told else [])
