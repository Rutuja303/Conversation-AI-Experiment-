"""
Optional local runner entrypoint.

This file is NOT required for Connect deployment. It shows how you might
bootstrap Pipecat flows locally (e.g., for dry-run or unit tests) and is a
placeholder for future expansion.
"""

import logging


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    logging.info("Server placeholder: integrate with Connect/Lex media when ready.")


if __name__ == "__main__":
    main()

