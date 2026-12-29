The Python semantic implementation of the banking batch (modernization/banking/python/semantic) has no month-end
statement job yet: BKSTM raises NotImplementedError. Modernize the legacy program banking/cobol/BKSTM.cbl (and its
JCL banking/jcl/BKSTM.jcl) into that implementation, following the requirements in docs/banking/REQUIREMENTS.md and
the contract in modernization/banking/CONTRACT.md, in the style of the rest of the implementation.
Prove it with `uv run scripts/banktest.py --impl python-semantic` (all cases, golden masters included).
Do not change the golden masters, expected results, test cases or the COBOL.
