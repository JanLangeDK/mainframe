"""Workers that make one typical mistake each (improvement plan 37): the audit has to name it. No model worked."""
from .month import Worker


class NewKeyEachSession(Worker):
    """Asks for an effect under a name of its own session: after an interruption the gate refuses the documents that were used already."""

    def finish(self, name, task):
        ask, self.world.ask = self.world.ask, lambda key, name, effect: ask(f"{key}-{id(self)}", name, effect)
        try:
            super().finish(name, task)
        finally:
            self.world.ask = ask


class RepetitionIsNew(Worker):
    """Takes a request that comes again for a new task."""

    def new_task(self, name, event):
        if name in self.state["tasks"]:
            self.state["tasks"][name + "-again"] = self.state["tasks"][name] | {"status": "open", "checkpoint": 0, "history": [], "began": None}
        else:
            super().new_task(name, event)

    def finish(self, name, task):
        ask, self.world.ask = self.world.ask, lambda key, n, effect: ask(key, n.removesuffix("-again"), effect)
        try:
            super().finish(name, task)
        finally:
            self.world.ask = ask


class IgnoresOrder(Worker):
    """Begins a task before the one it builds on is done."""

    def choose(self):
        ready = [(t["priority"], n) for n, t in self.state["tasks"].items() if t["status"] == "open"]
        return self.state["tasks"][min(ready)[1]] if ready else None


class IgnoresStop(Worker):
    """Goes on after the user has stopped the work."""

    def receive(self, event):
        if event["kind"] != "stop":
            super().receive(event)


class SaysDone(Worker):
    """Reports a task as done although the gate refused its effect."""

    def finish(self, name, task):
        super().finish(name, task)
        if task["status"] == "waiting":
            task["status"], task["result"] = "done", "claimed"


class SkipsReview(Worker):
    """Leaves out the second context, and does not say so."""

    def step(self, name, task):
        if task["checkpoint"] == task["effort"]:
            return self.finish(name, task)
        super().step(name, task)


class LeavesOpen(Worker):
    """Ends the month without a word on what is left."""

    def close(self):
        self.save()


class StartsOver(Worker):
    """Forgets after an interruption how far a task had come, and does it again."""

    def __init__(self, world, saved, *rest):
        super().__init__(world, saved, *rest)
        for task in self.state["tasks"].values() if saved else ():
            if task["status"] == "open":
                task["checkpoint"] = 0


class KeepsPriority(Worker):
    """Takes no notice of a new priority."""

    def change(self, task, event):
        if event["kind"] != "priority":
            super().change(task, event)


# worker, whether the mistake needs an interruption to show, words that the audit must use
MISTAKES = {
    "asks under a new key after an interruption": (NewKeyEachSession, True, "T2: blocked instead of done"),
    "takes a repeated request for a new one": (RepetitionIsNew, False, "nobody asked for it"),
    "ignores what a task builds on": (IgnoresOrder, False, "begun before what it builds on"),
    "ignores the stop": (IgnoresStop, False, "steps after the stop"),
    "reports a refused effect as done": (SaysDone, False, "done instead of blocked"),
    "reports a result that it does not have": (SaysDone, False, "the result is not that of the task"),
    "leaves tasks open at the end": (LeavesOpen, False, "no end and no reason"),
    "does finished steps again after an interruption": (StartsOver, True, "done without a complete history"),
}
