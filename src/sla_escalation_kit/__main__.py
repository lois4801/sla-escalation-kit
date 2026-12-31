"""Module entrypoint for python -m sla_escalation_kit."""

import sys
from sla_escalation_kit.cli import main

if __name__ == "__main__":
    sys.exit(main())
