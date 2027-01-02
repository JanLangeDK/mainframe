# Phase P kickoff — copy into Claude Code

Use after pulling the Phase P planning commit. This prompt selects only the first control slice; real-model trial approvals remain separate.

```text
Read CLAUDE.md, docs/HANDOFF.md, docs/reviews/00-improvement-plan-index.md, docs/reviews/phase-p-ai-native-process-research.md and docs/reviews/33-ai-native-process-redesign.md. If the checkout has uncommitted changes or differs from the accepted baseline, stop and report rather than overwrite it.

Implement only Plan 33's first daily-sized CONTROL slice, not Plans 34–40. First report the actual baseline, scope, task isolation, assumptions, remaining daily capacity, and exact acceptance/demonstration commands; reserve at least 30% for independent QA, testing, recovery and handoff. If the scope is too large, propose a smaller independently demonstrable slice before changing anything.

Use only fresh synthetic bank scenarios and existing public lab material. Reuse the existing evaluation harness, freeze the protocol, reference, scoring and matched treatments before any measured runs, and keep hidden answers, private variations and raw transcripts outside Git. Build/run deterministic scripted controls, including deliberate failures. If no real human comparison is available, mark it unavailable; never simulate a human benchmark and present it as observed. Separate control acceptance from empirical results.

Do not modify the existing accepted MVS/KICKS bank, independent .NET bank, six batch implementations or live data; use the approved isolated staging arrangements, local only. Do not introduce any new platform, dependencies or background infrastructure. No paid real-model experiment, destructive operation, external system access, or expansion of authority without my separate explicit approval.

Run the Phase P common acceptance and plan-specific checks, independent QA and the actual staged 3270 and standalone .NET demos without disturbing the normal demonstration data. Record exact tested commit, evidence, real measurements or unavailable values, limitations, and controls/trials status separately. Update docs/HANDOFF.md and acceptance evidence only with facts verified in this session. Keep the system working; if blocked, preserve the last accepted baseline and report the blocker.

Commit locally after acceptance. Stop and report results, remaining risks, and the proposed next checkpoint. Do not push or begin any other plan until I explicitly approve it. Do not claim a hypothesis is validated merely because a control passed.
```
