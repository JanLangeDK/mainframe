# Planted faults (plan 27)

Two questions: do the tests of the bank notice a fault, and can a reader or a model find it? `scripts/mutate.py`.

## Do the tests notice
1. The committed repository is unpacked into a throwaway folder. One place in the Python version of the bank (`modernization/banking/python/semantic`) is changed there. Everything is deleted afterwards. MVS, the COBOL source, golden masters
   and the data of the demonstrations are not involved.
2. In that copy all cases of the bank run, and the targeted checks in `checks/`. Those were written from the requirements by somebody who was not told the faults.
3. Every recipe says beforehand what must change and which lines the report must then show, worked out by hand.

| Outcome | Meaning | In the score |
|---|---|---|
| killed | at least one check fails | yes |
| survived | no check fails | yes, as not noticed |
| crashed | the program stops with an error; any test notices that | no, counted apart |
| invalid | the recipe does not fit or does not compile | no, counted apart |
| harness error | no result, or over the time limit | no, counted apart |
| equivalent | declared beforehand, with a reason, as making no difference. Noticed all the same: the declaration was wrong | no, counted apart |
| control | the unchanged program. If it is flagged, or there is none, there is no score at all | false alarms / controls |

Score = killed / (killed + survived). With a handful of faults it shows that the way works, not how good the tests are.

`mutate.py control` runs known public changes (`controls.json`), one for each outcome that can be provoked. `mutate.py run` runs the private ones from `~/mainframe/evaluator-private/mutants-1/` and prints only ids and counts.

## Can somebody find it
`mutate.py task FOLDER` makes the same programs, clean and changed, under random names, each with the requirements. All get the same instructions (`prompt.md`). The key stays private.
`scripts/mflib/detection.py` grades the place: same file, at most 3 lines away. Whether the behaviour is described rightly, and whether another finding is a real defect, is for a reader who knows the source. On the clean program every
finding needs that reader too: it is a false alarm only when it is not a real defect.
**No model has done this task.** A run needs the owner's approval, and a box: the one of plan 24 is made for the export of the COBOL source and must be tested again with this folder first.

## Limits
- The faults are in the Python version, not in COBOL on MVS. Faults there need a staging copy and an approval of their own.
- The classes are public (rounding, duplicate posting); place and change are not. The unchanged program is public, so comparing with the repository would show the change at once. The task means something only without network.
