"""The CAPTURA folder, in a temporary folder of its own."""
import os
from datetime import datetime
from pathlib import Path

import pytest

from app import library
from app.capture import Capture, CaptureError, Key, Move, dumps
from app.library import Library, default_name, safe_name

CAP = Capture(events=[Move(0.1, 10, 20), Key(0.2, 0x45, 0x12, False, True)], duration=0.5,
              screen=(0, 0, 1920, 1080), created="2026-11-03T18:30:12")


@pytest.fixture
def lib(tmp_path):
    return Library(tmp_path / "CAPTURA")


def test_an_empty_or_missing_folder_lists_nothing(lib):
    assert lib.entries() == []


def test_saving_creates_the_folder_and_the_capture_comes_back(lib):
    assert lib.save(CAP, "fazenda") == "fazenda"
    assert lib.folder.is_dir()
    assert lib.names() == ["fazenda"]
    assert lib.load("fazenda") == CAP


def test_saving_over_a_name_asks_first(lib):
    lib.save(CAP, "fazenda")
    with pytest.raises(FileExistsError):
        lib.save(Capture(), "fazenda")
    lib.save(Capture(), "fazenda", overwrite=True)
    assert lib.load("fazenda").empty


def test_names_differing_only_in_case_are_the_same_file_on_windows(lib):
    lib.save(CAP, "Fazenda")
    with pytest.raises(FileExistsError):
        lib.save(CAP, "fazenda")


def test_a_capture_needs_a_name(lib):
    with pytest.raises(ValueError):
        lib.save(CAP, '  ??  ')


def test_nothing_half_written_is_left_behind(lib):
    lib.save(CAP, "fazenda")
    assert [p.name for p in lib.folder.iterdir()] == ["fazenda.json"]


def test_the_newest_capture_comes_first(lib):
    for i, name in enumerate(["velha", "nova", "meio"]):
        lib.save(CAP, name)
        os.utime(lib.path_for(name), (1_000_000 + i, [1_000_000, 3_000_000, 2_000_000][i]))
    assert lib.names() == ["nova", "meio", "velha"]


def test_other_files_in_the_folder_are_ignored(lib):
    lib.save(CAP, "fazenda")
    (lib.folder / "notas.txt").write_text("x")
    (lib.folder / "pasta.json").mkdir()
    assert lib.names() == ["fazenda"]


def test_deleting_removes_it_and_deleting_twice_is_fine(lib):
    lib.save(CAP, "fazenda")
    lib.delete("fazenda")
    lib.delete("fazenda")
    assert lib.names() == []


@pytest.mark.parametrize("raw,clean", [
    ("farm: round 1?", "farm round 1"),
    ("  a   b  ", "a b"),
    ("con", "_con"),
    ("NUL.json", "_NUL.json"),
    ("fim...", "fim"),
    ("x" * 200, "x" * 80),
    ("<>|*", ""),
])
def test_names_become_valid_windows_file_names(raw, clean):
    assert safe_name(raw) == clean


def test_the_default_name_has_no_colons():
    assert default_name(datetime(2026, 11, 3, 18, 30, 12)) == "captura 2026-11-03 18-30-12"


def test_importing_copies_a_valid_capture_in_under_its_own_name(lib, tmp_path):
    source = tmp_path / "Downloads" / "pesca.json"
    source.parent.mkdir()
    source.write_text(dumps(CAP), encoding="utf-8")
    assert lib.import_file(source) == "pesca"
    assert lib.import_file(source) == "pesca (2)"
    assert lib.load("pesca (2)") == CAP
    assert source.exists()


def test_importing_a_broken_file_writes_nothing(lib, tmp_path):
    source = tmp_path / "ruim.json"
    source.write_text('{"app": "autoclicker", "kind": "capture", "version": 1, "events": [["z"]]}')
    with pytest.raises(CaptureError):
        lib.import_file(source)
    assert lib.entries() == []


def test_importing_a_file_saved_by_notepad_with_a_bom_works(lib, tmp_path):
    source = tmp_path / "bloco.json"
    source.write_text(dumps(CAP), encoding="utf-8-sig")
    assert lib.load(lib.import_file(source)) == CAP


def test_importing_something_huge_is_refused_before_reading_it(lib, tmp_path, monkeypatch):
    monkeypatch.setattr(library, "MAX_IMPORT_BYTES", 10)
    source = tmp_path / "grande.json"
    source.write_text(dumps(CAP))
    with pytest.raises(CaptureError, match="grande demais"):
        lib.import_file(source)


def test_the_folder_lives_next_to_the_program():
    assert library.app_dir() == Path(library.__file__).resolve().parent.parent
    assert Library().folder == library.app_dir() / "CAPTURA"
