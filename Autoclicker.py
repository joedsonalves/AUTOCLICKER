"""AutoClicker TURBO — double-click to run.

F6 clicks and presses keys at the rate I set; F9 records what I do with the
mouse and the keyboard and F10 plays it back; the captures I save live in
CAPTURA, next to this file. Everything is in app/; this file only starts it,
once it knows that the libraries it needs are installed in the Python that is
running.
"""
from app.requirements import explain_and_exit

# Everything that needs a library outside the standard one is imported inside
# the try: v1.5 caught ImportError in main(), after the imports had already
# failed, so its message never showed.
try:
    from app import winput
    from app.gui.app import App
except ImportError as missing:
    explain_and_exit(missing)


def main() -> None:
    # Physical pixels everywhere, before the first window exists: the hooks
    # report physical coordinates, and a recording would replay off by the
    # display's scaling otherwise.
    winput.make_dpi_aware()
    App().run()


if __name__ == "__main__":
    main()
