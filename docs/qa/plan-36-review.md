# Independent review of plan 36: bounded autonomy (2027-01-02)

Reviewer and limits as in plan-34-review.md.

| Round | Commit | Verdict |
|---|---|---|
| 1 | 029bc32 | **FAIL** |
| 2 | 7d07539 | PASS WITH FINDINGS, one medium |
| 3 | cf8c583 | PASS WITH FINDINGS, one medium, **repaired after this last review** |

No round found a way to raise a level through the gate without a person.

| Severity | Finding | Repair |
|---|---|---|
| high | The same refund went through again under a new key | one document leads to one effect |
| medium | Anybody could take an effect back, unrecorded | only a person, written down, also after a stop |
| medium | Raising a level was not tied to the gate; one record was enough for two levels | `promote`, with a record of this level made since it was entered |
| medium | An approval of a stranger blocked a good one and cost the agent a level | ignored |
| medium | A person could not allow used documents again | possible, for one request |
| medium | Through that, an approval from before the first effect allowed a second one | only an approval given after it |
| medium | Overrides, reversals, missed escalations not counted | counted; what the queue can not show is stated |
| low | Huge amounts stopped the gate; a document without a name counted | refused |
| stated | The gate is an object in the same program; whoever can write documents can get past it | in the protocol |
