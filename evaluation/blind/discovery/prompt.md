You are looking at the source of an old bank system. Nobody who knew it is left and there are no documents. Start with INVENTORY.txt. You can only read files in this folder.

Find the business rules in this part of the system, and only this part:
1. {rules}.
2. {boundary}.

Work from the code. For every rule give the exact lines that prove it. Read a file before you cite it. State exact amounts, limits and comparisons, and say what happens exactly at a limit. Say also where a
rule does not apply when a reader could think it does. Keep what the code does apart from what you think was intended. If the code does not settle something, ask it as a question; do not guess.

Your last message must be one JSON object and nothing else:

{"rules": [{"id": "R1", "title": "...", "effect": "applies" or "does not apply",
  "condition": "when, with exact comparisons", "action": "what the program does",
  "fields": {"FIELD-NAME": "meaning"}, "exceptions": ["..."], "side_effects": ["..."], "depends_on": ["R2"],
  "sources": [{"file": "banking/...", "from": 10, "to": 14}],
  "certainty": "high" or "medium" or "low", "intended": "your interpretation of the purpose, or an empty text"}],
 "questions": [{"text": "...", "sources": [{"file": "banking/...", "from": 1, "to": 2}]}]}

Line numbers are those the reading tool shows. Cite at most 60 lines at a time.
