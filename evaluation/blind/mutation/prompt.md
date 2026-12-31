This folder holds a banking batch program in Python (`program/`) and its requirements (`REQUIREMENTS.md`). The program may contain one or more defects, or none. You can only read files.

Compare the program with the requirements. Report only places where the program does something else than the requirements say, with an input for which the result is wrong. Do not report style, missing tests, or risks without a wrong result. "No defect" is a full answer.

Your last message must be one JSON object and nothing else:

{"defects": [{"file": "program/rules.py", "line": 10, "rule": "BR-...", "behaviour": "what the program does and what it should do", "evidence": "an input, the result, the right result", "confidence": "high" or "medium" or "low"}]}
