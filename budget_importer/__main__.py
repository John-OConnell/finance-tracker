"""Package entrypoint for python -m budget_importer."""

from .cli import main


if __name__ == "__main__":
    raise SystemExit(main())
