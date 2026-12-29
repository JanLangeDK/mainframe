Analyse the JCL and COBOL of the inherited banking batch in banking/ (the daily chain order is defined in
scripts/mflib/chain.py). List every same-day data dependency of the daily chain: job A writes or updates a dataset
that a later job B of the same business day reads. Write ANSWER.json as a JSON array of objects
{"from": "JOBA", "to": "JOBB", "dsn": "FULL.DATASET.NAME"}, one per (writer, reader, dataset), using job names as in
the JOB cards and fully qualified dataset names without generation numbers. Do not change any other file.
