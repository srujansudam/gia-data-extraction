"""PyInstaller console entry point for the GIA data extraction executable."""

from data_extraction.run_extraction import main


if __name__ == "__main__":
    raise SystemExit(main())
