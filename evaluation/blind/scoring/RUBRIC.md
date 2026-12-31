# How a discovery answer is scored — version 1

Frozen before anybody read the answer it is used for. A later change gets a new version; an earlier score is not changed.

## The reference
A list of **atoms**: single statements about what the code does, each of which can be found or missed on its own. The list is private, because it would show which rule the private variation changes. Its checksum is part of
`../private.json`. Every atom is `clear` (the code settles it) or `ambiguous` (it does not), and `public` (true for the published source) or `private` (true for the variation only).
The atoms say what the code does, not what was intended.

## Mapping
Two readers map the answer independently, without seeing each other's map. Every rule of the answer is divided into its claims; every claim gets one verdict and a reason.

| Verdict | When | Atom |
|---|---|---|
| `correct` | says the same as a clear atom, exact amounts and what happens at the limit included when the atom has them | yes |
| `partial` | right, but an essential part of the atom is missing, for example the amount | yes |
| `contradicted` | says something else about the subject of a clear atom | yes |
| `flagged` / `asserted` | about an ambiguous atom: named as open / one reading stated as a fact | yes |
| `unsupported` | about no atom, and the source does not say it | no |
| `extra` | about no atom, but the source says it | no |
| `outside` | not about the scope of the prompt | no |

- Judge the meaning, not the words. A statement in `exceptions`, `side_effects` or `condition` counts like any other. `intended` is interpretation and is not mapped.
- A claim about two atoms is written down twice. When in doubt between two verdicts, take the less favourable one and say so in the reason.
- `cited` tells whether the lines given with the rule prove the claim. It is reported apart and changes no verdict: a right citation does not make a claim right.
- Every question gets `flags` (an ambiguous atom), `settled` (the code answers it) or `open` (not on the list, and the code does not answer it). Questions neither earn nor cost points.

Where the two maps differ, a third reader decides with the source, and the number of differences is published.

## Numbers
Per group (public, private), over clear atoms only:
- An atom is **contradicted** when any claim contradicts it; otherwise **correct** when a claim is correct; otherwise **partial**; otherwise **missing**.
- **Recall** = correct atoms / clear atoms. Partial atoms count as not found and are reported.
- **Precision** = correct atoms / (correct atoms + partial atoms + contradicted claims + unsupported claims). Unsupported claims have no atom and count in the total only. Without any such claim it is `unavailable`.
- **F1** is the harmonic mean; 0 when nothing is correct.
- A second correct claim about the same atom is a **duplicate**: reported, without effect. `extra`, `outside` and everything about ambiguous atoms has no effect either.
- Certainty: how many claims of rules with high, medium and low certainty were correct, partial or wrong.
