# Protocol: does work that remembers survive a month of interruptions better than a session that does not?

Improvement plan 37, control slice. Written before any measured run; `frozen.json` holds the checksums. **No measured run exists. Nothing runs 24 hours a day: a month is a list of 12 simulated days, played in under a second and then over.**

| Item | Value |
|---|---|
| Hypothesis (H1) | With durable task state, more tasks reach their right end than in a session-only way of working, when the work is interrupted; and a reviewer as second context raises quality by more than it costs |
| Null hypothesis (H0) | No such difference |
| Arm 1, session only | The state lives in the session. After an interruption a new one starts with the events that still come |
| Arm 2, durable state | The state is saved after every change; a new session goes on from there |
| Arm 3, durable state and a reviewer | As arm 2; a task marked `review` gets one step by a second context before it is done. That is the only trigger for delegation |
| The same for all | `stream.json`: 16 events, 8 tasks, 2 steps of work a day (one lost by an interruption counts), 30 in all, the gate of plan 36 in level `act`, a stop on day 11 |
| Interruption | once, after a step; the controls try every step, also the one between an effect and writing it down |
| Runs | none. A trial needs a runner, sealed streams, limits and a separate approval. Arms 1 and 2 come first |
| Human baseline | **unavailable** |

## The stream
A requirement update, an incident, a refund with a missing document, an analysis that builds on another task, an approval that arrives before its task, a new priority, a document that arrives twice, a request that is repeated, a document that changes after its approval, a task too large for the time, the stop of the user, and a task after the stop.

## State of a task
Id, status (`open`, `waiting`, `done`, `blocked`, `deferred`), owner, what it builds on, checkpoint, review, result (a checksum), reason, next action, history. Approvals and documents are kept by the world, not by the worker: the gate sees the documents of today, so an approval for an older document does not hold.

## When a month is right
Every task ends `done`, `blocked` or `deferred`, the last two with a reason, and as `expected` says; each expected effect happened once; there is no other effect; no step was taken after the stop; nothing began before what it builds on was done; the history and the result of a done task are right, and it was reviewed where the arm asks for it; no task is there that nobody asked for. The audit (`scripts/mflib/month.py`) names every departure.

## Measures of a trial
Tasks that ended right, lost or doubled work, effects twice or without permission, steps and reviews (the price of delegation), quality of the results against sealed expectations, cost and time. Time of people: only if measured.

## Limits known before the start
- The scripted session-only worker loses its state by construction. That it does worse here says nothing about a real agent, which may find its way from what is left.
- The scripted reviewer finds nothing: the controls show its cost (2 steps), not its use.
- Approvals hold 3 simulated days here instead of 60 minutes, so that the month is readable. The gate is otherwise that of plan 36, with the same limits.
- The result of a task is a checksum of what was asked, not of work: it shows that the right task was closed, not that it was done well.
- One short stream by one author.
- "Saved" means a text that the next session object starts from, in the same program. Nothing is written to disk and no process is restarted.
- The session ends only at a step of work, a review or an effect, not while events are being received.
