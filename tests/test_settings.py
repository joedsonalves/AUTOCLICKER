"""config.json: written whole, read defensively, every value checked where it is used."""
import json

from app import settings as store


def test_settings_come_back_as_they_were_saved(tmp_path):
    file = tmp_path / "config.json"
    store.save({"window": {"tab": "Captura"}}, file)
    assert store.load(file) == {"version": store.VERSION, "window": {"tab": "Captura"}}
    assert not (tmp_path / "config.json.tmp").exists()


def test_no_file_a_broken_file_or_another_version_give_nothing(tmp_path):
    assert store.load(tmp_path / "missing.json") == {}
    broken = tmp_path / "broken.json"
    broken.write_text("{not json")
    assert store.load(broken) == {}
    other = tmp_path / "other.json"
    other.write_text(json.dumps({"version": 99, "window": {}}))
    assert store.load(other) == {}
    listed = tmp_path / "list.json"
    listed.write_text("[1, 2]")
    assert store.load(listed) == {}


def test_a_file_saved_by_notepad_with_a_bom_is_read(tmp_path):
    file = tmp_path / "config.json"
    file.write_text(json.dumps({"version": store.VERSION, "a": 1}), encoding="utf-8-sig")
    assert store.load(file)["a"] == 1


def test_values_are_checked_where_they_are_used():
    data = {"n": 5, "big": 10**9, "flag": True, "word": "x", "notint": "5", "boolint": True}
    assert store.pick_int(data, "n", 1, 10, 3) == 5
    assert store.pick_int(data, "big", 1, 10, 3) == 3
    assert store.pick_int(data, "notint", 1, 10, 3) == 3
    assert store.pick_int(data, "boolint", 0, 10, 3) == 3
    assert store.pick_bool(data, "flag", False) is True
    assert store.pick_bool(data, "n", False) is False
    assert store.pick_choice(data, "word", ("x", "y"), "y") == "x"
    assert store.pick_choice(data, "word", ("y",), "y") == "y"
    assert store.pick_str(data, "n", "d") == "d"
    assert store.section({"a": [1]}, "a") == {}
    assert store.section("nonsense", "a") == {}
