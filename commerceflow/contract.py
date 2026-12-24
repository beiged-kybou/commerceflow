"""Saves the API description that the web types are generated from.

Run with: ``python -m commerceflow.contract``, then ``npm run types`` in ``web``.
"""

import json
from pathlib import Path

from commerceflow.main import app

CONTRACT_PATH = Path("web/openapi.json")


def main() -> None:
    """Write the OpenAPI description as readable JSON."""
    text = json.dumps(app.openapi(), indent=2) + "\n"
    CONTRACT_PATH.write_text(text, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
