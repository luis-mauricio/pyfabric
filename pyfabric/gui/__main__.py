"""Opens the window: python -m pyfabric.gui [files]"""

import sys


def main():
    try:
        import PySide6.QtWidgets  # noqa: F401
    except ModuleNotFoundError as error:
        if not (error.name or "").startswith("PySide6"):
            raise
        sys.exit("The window needs PySide6. Install it with: pip install -r requirements-gui.txt")
    from .window import run

    sys.exit(run(sys.argv[1:]))


if __name__ == "__main__":
    main()
