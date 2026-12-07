"""`python -m sozluk agents` prints the folder of the instructions every book shares, for an agent that is
dispatched outside a Winslow task and so has no signal to name them."""

import sys

from . import AGENTS


def main():
    if sys.argv[1:] != ["agents"]:
        sys.exit(__doc__)
    print(AGENTS)


if __name__ == "__main__":
    main()
