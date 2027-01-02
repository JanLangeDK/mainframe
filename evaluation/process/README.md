# Ways of working compared (improvement plan 33)

The question: is a process redesigned around AI and human decisions better than the old process with AI added? Protocol, measures and what may be said: [PROTOCOL.md](PROTOCOL.md).

| Part | Status |
|---|---|
| Controls (this folder, scripted, no model) | see docs/reviews/evidence/PLAN-33-acceptance.md |
| Measured comparison of B and C | **one block of three run**: both arms 14 of 14 in every run ([RESULTS.md](RESULTS.md)) |
| Harder task, protocol version 3 | difficulty tried once: 38 of 44, "fits", but both arms made the same three mistakes ([RESULTS.md](RESULTS.md)); **no comparison run** |
| The same with more points open without a hint, protocol version 4 | difficulty tried once: 26 of 44, "fits", again the same mistakes in both arms; **no comparison run** |
| People without AI (arm A) | **unavailable** |

A passed control shows that the scorer accepts and refuses the scripted runs it was given, as it must. It says nothing about the question.

## The arms
```mermaid
flowchart LR
    subgraph B [B: AI inside the conventional gates]
        R[requirements<br>analyst] --> D[design<br>designer] --> I[implementation<br>implementer] --> T[test<br>tester] --> AC[acceptance<br>acceptor]
    end
    subgraph C [C: AI-native]
        DI[discovery<br>builder] --> CI[implementation<br>builder] --> CA[acceptance<br>acceptor]
    end
    O((owner<br>prepared answers)) -. only when asked .-> R
    O -. only when asked .-> DI
    O -. only when asked .-> CI
```
The arrows are handovers: four in B, two in C. That is how they are built, not a result. Task, examples, owner answers, oracle, definition of done, model and limits are the same. A failed review goes back to implementation.

## Commands
- `uv run scripts/process.py control`: right scripted runs are accepted in both arms, and each way to fail is refused for its own reason.
- `uv run scripts/process.py show B` or `show C`: the events and the scorecard of one scripted run, with what is simulated or unavailable. The run fails its first review and returns once.
- `uv run scripts/process.py rehearse`: the real runner with a scripted stand-in instead of the model: 46 runs through closed box, relay and clock, with every way to end. It also checks that every stage gets exactly what the treatment says.
- `uv run scripts/process.py try`: how hard is the harder task? One run with B, one with C, paid, never a result; refused until the owner approves it.
- `uv run scripts/process.py run`: an approved block; refused now, there are no fresh variants.
- `uv run scripts/process.py private`: the two sealed tasks are built like the public one, and a second author, told to work without the results, came to the same. Counts only. The two were agents of this session: kept apart by instruction and folder, not by a wall.

## Files
`treatments.json` the arms; `rehearsal/` the small public task (request, owner's answers, form, 20 cases); `harder/` the harder one (30 cases); `instructions/` what each role is told; `config.json` model and limits; `frozen.json` the checksums. The sealed tasks X and Y are in the private folder (`process-1`), under the checksum of `evaluation/blind/private.json`.

## Closed
The owner stopped the comparison on 2027-01-02: no difference shown, the three planned blocks were not run. Reasons: RESULTS.md. Paid runs altogether: 8 runs, 1.31 USD.
