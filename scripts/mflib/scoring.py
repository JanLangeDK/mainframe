"""Scores a mapped discovery answer by evaluation/blind/scoring/RUBRIC.md. The verdicts come from readers; here they are only checked for form and counted."""
from collections import Counter

ON_CLEAR, ON_AMBIGUOUS, WITHOUT_ATOM = ("correct", "partial", "contradicted"), ("flagged", "asserted"), ("unsupported", "extra", "outside")
QUESTION = ("flags", "settled", "open")
GROUPS = ("public", "private")


def problems(mapping: dict, answer: dict, atoms: list[dict]) -> list[str]:
    labels, rules, bad = {a["id"]: a["label"] for a in atoms}, {r["id"] for r in answer["rules"]}, []
    for i, claim in enumerate(mapping["claims"], 1):
        verdict, label = claim.get("verdict"), labels.get(claim.get("atom"))
        fits = label == "clear" if verdict in ON_CLEAR else label == "ambiguous" if verdict in ON_AMBIGUOUS else verdict in WITHOUT_ATOM and claim.get("atom") is None
        if not fits:
            bad.append(f"claim {i}: verdict and atom do not fit")
        if claim.get("rule") not in rules:
            bad.append(f"claim {i}: no such rule")
        if not claim.get("says") or not claim.get("why") or not isinstance(claim.get("cited"), bool):
            bad.append(f"claim {i}: says, why or cited is missing")
    bad += [f"rule {r} is not mapped" for r in sorted(rules - {c.get("rule") for c in mapping["claims"]})]
    if [q.get("question") for q in mapping["questions"]] != list(range(1, len(answer["questions"]) + 1)):
        bad.append("the questions are not mapped one by one")
    bad += [f"question {q.get('question')}: verdict, atom or reason" for q in mapping["questions"]
            if q.get("verdict") not in QUESTION or not q.get("why") or (q["verdict"] == "flags") != (labels.get(q.get("atom")) == "ambiguous")]
    return bad


def status(atom: str, claims: list[dict]) -> str:
    verdicts = {c["verdict"] for c in claims if c["atom"] == atom}
    return next((v for v in ("contradicted", "correct", "partial") if v in verdicts), "missing")


def numbers(ids: list[str], claims: list[dict], unsupported: int = 0) -> dict:
    states = Counter(status(i, claims) for i in ids)
    right, wrong = states["correct"], sum(c["verdict"] == "contradicted" and c["atom"] in ids for c in claims)
    said = right + states["partial"] + wrong + unsupported
    recall, precision = right / len(ids) if ids else None, right / said if said else None
    repeated = sum(max(0, sum(c["atom"] == i and c["verdict"] == "correct" for c in claims) - 1) for i in ids)
    return {"atoms": len(ids), **{s: states[s] for s in ("correct", "partial", "contradicted", "missing")}, "wrong_claims": wrong, "duplicates": repeated,
            "recall": recall, "precision": precision, "f1": 2 * right / (len(ids) + said) if ids else None}


def score(mapping: dict, answer: dict, atoms: list[dict]) -> dict:
    claims, clear = mapping["claims"], [a for a in atoms if a["label"] == "clear"]
    verdicts = Counter(c["verdict"] for c in claims)
    certainty = {r["id"]: r["certainty"] for r in answer["rules"]}
    ambiguous = [a["id"] for a in atoms if a["label"] == "ambiguous"]
    named = {c["atom"] for c in claims if c["verdict"] == "flagged"} | {q["atom"] for q in mapping["questions"] if q["verdict"] == "flags"}
    return {"total": numbers([a["id"] for a in clear], claims, verdicts["unsupported"]),
            **{g: numbers([a["id"] for a in clear if a["group"] == g], claims) for g in GROUPS},
            "claims": {v: verdicts[v] for v in ON_CLEAR + ON_AMBIGUOUS + WITHOUT_ATOM},
            "ambiguous": {"atoms": len(ambiguous), "named_as_open": len(named)},
            "questions": {v: sum(q["verdict"] == v for q in mapping["questions"]) for v in QUESTION},
            "citations": {"proving": sum(c["cited"] for c in claims if c["verdict"] == "correct"), "of_correct_claims": verdicts["correct"]},
            "certainty": {level: {"correct": sum(c["verdict"] == "correct" and certainty[c["rule"]] == level for c in claims), "partial": sum(c["verdict"] == "partial" and certainty[c["rule"]] == level for c in claims),
                                  "wrong": sum(c["verdict"] in ("contradicted", "unsupported") and certainty[c["rule"]] == level for c in claims)} for level in ("high", "medium", "low")}}


def differences(one: dict, two: dict, atoms: list[dict]) -> list[str]:
    """Atoms and questions on which two maps disagree. Claims are cut differently by every reader, so atoms are compared."""
    found = [a["id"] for a in atoms if a["label"] == "clear" and status(a["id"], one["claims"]) != status(a["id"], two["claims"])]
    return found + [f"question {q['question']}" for q, p in zip(one["questions"], two["questions"]) if (q["verdict"], q.get("atom")) != (p["verdict"], p.get("atom"))]
