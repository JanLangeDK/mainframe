# One skill for many branches (improvement plan 38)

The question: does a governed, versioned skill improve work that differs from branch to branch, or does it only make everything the same? Method: [PROTOCOL.md](PROTOCOL.md). The skill: [reconcile/2.md](reconcile/2.md).

| Part | Status |
|---|---|
| Controls (calculated answers, no model) | see docs/reviews/evidence/PLAN-38-acceptance.md |
| Trial with a real model | **not run**; needs a runner, limits and an approval of its own |

- `uv run scripts/skills.py control`: both arms, each mistake, the log of use, settings on and above the limit, changed versions.
- `uv run scripts/skills.py show`: the versions and two branches.
- `uv run scripts/skills.py private`: sealed branches, counts only.

The skill belongs to the experiment. It is not one of the skills in `.claude/skills`.
