"""The message for a missing library: which one, which Python, and the exact pip line."""
import pytest

from app.requirements import explain_and_exit, is_missing_library, missing_library_message

HERMES = r"C:\Users\romeu\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe"


def test_the_message_names_the_library_the_python_and_the_pip_line_for_that_python():
    text = missing_library_message("pynput", HERMES)
    assert '"pynput"' in text
    assert HERMES in text
    assert f'"{HERMES}" -m pip install pynput' in text


def test_a_library_i_do_not_know_is_named_as_it_is():
    assert "pip install foo" in missing_library_message("foo", "py")


def test_only_third_party_libraries_count_as_missing():
    assert is_missing_library(ModuleNotFoundError("x", name="pynput"))
    assert is_missing_library(ModuleNotFoundError("x", name="customtkinter.windows"))
    assert not is_missing_library(ImportError("cannot import name 'Thing' from 'app.clicker'",
                                              name="app.clicker"))


def test_a_mistake_in_my_own_code_is_not_disguised_as_a_missing_library():
    error = ImportError("cannot import name 'Thing'", name="app.clicker")
    with pytest.raises(ImportError):
        explain_and_exit(error)
