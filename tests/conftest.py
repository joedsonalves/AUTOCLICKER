"""One Tk for every test that needs a window.

Creating and destroying a Tk interpreter per test made Tcl fail to read its
own init.tcl in 5 runs out of 8 ("couldn't read file ... init.tcl: No error"),
under both interpreters. The program creates one Tk and keeps it; so does the
test suite.
"""
import pytest


@pytest.fixture(scope="session")
def tk_root():
    ctk = pytest.importorskip("customtkinter")
    from app.gui import theme as t

    t.apply()
    root = ctk.CTk()
    root.withdraw()
    yield root
    root.destroy()
