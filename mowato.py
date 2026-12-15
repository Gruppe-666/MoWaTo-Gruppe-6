"""Start file of the MoWaTo agent: python mowato.py --help

The code lives in src/client/agent.py. This file is in the root folder so
that Python finds the package src, no matter from which folder the task
scheduler starts it.
"""

from src.client.agent import main

if __name__ == "__main__":
    raise SystemExit(main())
