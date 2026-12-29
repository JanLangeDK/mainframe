"""Banking batch jobs, Python architectural modernization. Usage: main.py JOB --data DIR [options]."""
import sys

from bank.cli import main

sys.exit(main())
