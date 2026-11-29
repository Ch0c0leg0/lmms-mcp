"""Regression tests for the extended LMMS compatibility layer."""

from __future__ import annotations

import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import pytest
from lxml import etree

from lmms_mcp.core.errors import ValidationError
from lmms_mcp.effects import engine as effects
from lmms_mcp.project.engine import ProjectEngine
from lmms_mcp.project.formats import ProjectDocument, ProjectFormat, save_document


def _engine(tmp_path: Path, name: str = "project.mmp") -> ProjectEngine:
    root = etree.Element(
        "lmms-project",
        {"creator": "LMMS", "type": "song", "version": "1.0", "creatorversion": "1.2.2"},
    )
    etree.SubElement(
        root,
        "head",
        {
            "bpm": "120",
            "mastervol": "100",
            "masterpitch": "0",
            "timesig_numerator": "4",
            "timesig_denominator": "4",
        },
    )
    song = etree.SubElement(root, "song")
    etree.SubElement(song, "trackcontainer", {"type": "song"})
    path = tmp_path / name
    doc = ProjectDocument(
        path=path,
        format=ProjectFormat.MMP,
        raw_bytes=b"",
        xml_bytes=b"",
        tree=etree.ElementTree(root),
        root=root,
        sha256="",
    )
    save_document(doc, path, create_backup=False)
    return ProjectEngine.load(path)


def _instrument_track(engine: ProjectEngine, name: str = "Synth"):
    from lmms_mcp.music.notes import add_notes, create_pattern
    from lmms_mcp.music.tracks import add_instrument_track

    index = add_instrument_track(engine, name, "tripleoscillator")
    pattern = create_pattern(engine, index, steps=16)
    add_notes(
        engine,
        index,
        pattern,
        [
            {"pitch": "C4", "duration_name": "eighth", "position_ticks": 10, "velocity": 90},
            {"pitch": "D4", "duration_name": "eighth", "position_ticks": 62, "velocity": 100},
        ],
    )
    return index


def test_note_transforms_and_validation(tmp_path):
    from lmms_mcp.music import notes
    from lmms_mcp.music.pitch import midi_to_note_name

    engine = _engine(tmp_path)
    index = _instrument_track(engine)
    assert len(engine.get_notes(index, 0)) == 2

    with pytest.raises(ValidationError):
        notes._ensure_pattern(engine.get_track(index), -1)

    assert notes.quantize_notes(engine, index, 0, grid_ticks=48) == 2
    positions = [int(n.get("pos")) for n in engine.get_notes(index, 0)]
    assert positions == [0, 48]

    assert notes.humanize_notes(engine, index, 0, timing_ticks=0, velocity_range=10, seed=7) == 2
    assert notes.scale_velocity(engine, index, 0, factor=0.5) == 2
    assert all(0 <= int(n.get("vol")) <= 200 for n in engine.get_notes(index, 0))

    assert notes.reverse_notes(engine, index, 0, span_ticks=192) == 2
    assert midi_to_note_name(61, prefer_sharps=True) == "C#4"
    assert midi_to_note_name(61, prefer_sharps=False) == "Db4"


def test_sample_track_level_settings(tmp_path):
    from lmms_mcp.music.samples import add_sample_track
    from lmms_mcp.music.tracks import set_track_settings

    engine = _engine(tmp_path)
    created = add_sample_track(engine, "Drums", volume=90, pan=-10)
    set_track_settings(engine, created["index"], vol=42, pan=15, name="Kicks")
    track = engine.get_track(created["index"])
    sample_track = track.find("sampletrack")
    assert track.get("name") == "Kicks"
    assert sample_track is not None
    assert sample_track.get("vol") == "42"
    assert sample_track.get("pan") == "15"
    with pytest.raises(ValueError):
        set_track_settings(engine, created["index"], name="   ")
    with pytest.raises(ValueError):
        engine.rename_track(created["index"], "  ")


def test_effects_indices_and_chain_toggles(tmp_path):
    engine = _engine(tmp_path)
    index = _instrument_track(engine)
    first = effects.add_effect(engine, index, "flanger")
    second = effects.add_effect(engine, index, "delay")
    listed = effects.list_effects(engine, index)
    assert [e["index"] for e in listed] == [0, 1]
    assert effects.move_effect(engine, index, 1, 0)["to"] == 0
    assert effects.list_effects(engine, index)[0]["name"] == "delay"
    assert effects.enable_effects(engine, index, False) is False
    assert effects.clear_effects(engine, index) == 2
    assert effects.list_effects(engine, index) == []
    assert first["index"] == 0 and second["index"] == 1


def test_effect_aliases_and_nested_params(tmp_path):
    engine = _engine(tmp_path)
    index = _instrument_track(engine)
    effects.add_effect(engine, index, "delay")
    result = effects.set_effect_parameters(engine, index, 0, {"time": "4400", "feedback": "0.3", "band.low": "12"})
    assert set(result["applied"]) == {"DelayTimeSamples", "FeebackAmount", "band.low"}
    entry = effects.list_effects(engine, index)[0]
    assert entry["params"]["DelayTimeSamples"] == "4400"
    assert entry["xml"]["band"]["low"] == "12"


def test_sample_tracks_and_clips(tmp_path):
    from lmms_mcp.music import samples

    engine = _engine(tmp_path)
    info = samples.add_sample_track(engine, "Drums", volume=80, pan=-10)
    assert info["type"] == "sample"
    clip = samples.add_clip(
        engine,
        "Drums",
        "data:/samples/drums/kick.ogg",
        position_ticks=192,
        length_ticks=48,
        offset_ticks=12,
        reversed=True,
    )
    assert clip["index"] == 0
    clips = samples.list_clips(engine)
    assert len(clips) == 1 and clips[0]["track"] == "Drums"
    samples.set_clip(engine, "Drums", 0, {"pos": 384, "looped": 1})
    assert samples.list_clips(engine, "Drums")[0]["pos"] == "384"
    assert samples.remove_clip(engine, "Drums", 0) is True
    assert samples.list_clips(engine) == []
    samples.set_sample_track(engine, "Drums", name="Percussion", muted=True)
    assert engine.get_track("Percussion").get("muted") == "1"


def test_mixer_channels_sends_and_routing(tmp_path):
    from lmms_mcp.mixer import engine as mixer

    engine = _engine(tmp_path)
    track_index = _instrument_track(engine, "Bass")
    mixer.add_channel(engine, "Master", volume=1.0)
    mixer.add_channel(engine, "Reverb", volume=0.5)
    channels = mixer.list_channels(engine)
    assert [c["name"] for c in channels] == ["Master", "Reverb"]
    assert mixer.set_send(engine, "Reverb", "Master", 0.4)["amount"] == 0.4
    assert mixer.list_channels(engine)[1]["sends"][0]["channel"] == 0
    assert mixer.route_track(engine, track_index, "Reverb")["channel"] == 1
    assert mixer.list_routing(engine)[0]["channel"] == 1
    with pytest.raises(ValidationError):
        mixer.remove_channel(engine, 0)
    assert mixer.remove_channel(engine, "Reverb")["removed"] == 1
    assert mixer.list_routing(engine)[0]["channel"] == 0


def test_controllers_and_connections(tmp_path):
    from lmms_mcp.music import controllers

    engine = _engine(tmp_path)
    added = controllers.add_controller(engine, "midi", name="Mod wheel", params={"inputcontroller": 1})
    assert added["kind"] == "midi" and added["inputcontroller"] == "1"
    assert controllers.list_controllers(engine)[0]["attributes"]["name"] == "Mod wheel"
    controllers.set_controller(engine, "Mod wheel", {"speed": "0.3"})
    assert controllers.list_controllers(engine)[0]["attributes"]["speed"] == "0.3"

    song = engine.document.root.find("song")
    track = etree.SubElement(song, "track", {"name": "Bass"})
    instrument_track = etree.SubElement(track, "instrumenttrack", {"vol": "100"})
    param = etree.SubElement(instrument_track, "volume", {"id": "4242", "value": "0"})
    controller_node = song.find("controllers")[0]

    link = controllers.connect_controller(engine, "Mod wheel", 4242)
    assert link["target_id"] == 4242 and link["controller_id"] == "0"
    assert instrument_track.find("connection/volume").get("id") == "0"
    assert "id" not in controller_node.attrib
    assert controllers.list_controllers(engine)[0]["connections"][0]["parameter"] == "volume"
    assert controllers.disconnect_controller(engine, 4242) is True
    assert instrument_track.find("connection/volume") is None

    track_path = f"{engine.document.tree.getpath(instrument_track)}@vol"
    controllers.connect_controller(engine, 0, track_path)
    assert instrument_track.find("connection/vol").get("id") == "0"
    assert controllers.disconnect_controller(engine, track_path, controller=0) is True
    assert instrument_track.find("connection/vol") is None
    assert controllers.remove_controller(engine, 0) is True


def test_automation_point_editing(tmp_path):
    from lmms_mcp.music import automation

    engine = _engine(tmp_path)
    automation.create_automation_pattern(engine, name="Master volume", points=[{"pos": 0, "value": 80}])
    patterns = automation.get_automation_patterns(engine)
    assert len(patterns) == 1 and len(patterns[0]["points"]) == 1
    assert automation.add_point(engine, 0, 96, 50)["index"] > 0
    assert automation.set_point(engine, 0, 1, {"value": 60})["value"] == "60"
    assert automation.remove_point(engine, 0, 0) is True
    assert automation.set_automation_pattern(engine, 0, {"name": "Fade", "object": "1234"})["attributes"]["object_id"] == "1234"
    assert automation.clear_points(engine, 0) == 1
    assert automation.remove_automation_pattern(engine, 0) is True


def test_midi_export(tmp_path):
    from lmms_mcp.project.midi import export_midi

    engine = _engine(tmp_path)
    _instrument_track(engine)
    out = tmp_path / "export.mid"
    result = export_midi(engine, out)
    data = out.read_bytes()
    assert data[:4] == b"MThd"
    assert struct.unpack(">H", data[8:10])[0] == 1  # type 1
    assert struct.unpack(">H", data[10:12])[0] == 2  # tempo track + one instrument track
    assert struct.unpack(">H", data[12:14])[0] == 48  # PPQ
    assert result["tracks"] == 1 and result["notes"] == 2
    assert b"MTrk" in data and data.endswith(b"\xff/\x00")


def test_midi_import_round_trip(tmp_path):
    from lmms_mcp.project.midi import export_midi, import_midi

    source_engine = _engine(tmp_path, "source.mmp")
    _instrument_track(source_engine)
    midi_file = tmp_path / "roundtrip.mid"
    export_midi(source_engine, midi_file)

    project_file = tmp_path / "imported.mmpz"
    result = import_midi(midi_file, project_file)
    assert result["notes"] == 2 and result["tracks"] == 1
    imported = ProjectEngine.load(project_file)
    tracks = imported.list_tracks()
    assert any(track["name"] == "Synth" for track in tracks)
    assert len(imported.document.root.findall(".//note")) == 2
    assert project_file.exists() and project_file.stat().st_size > 0


def test_hydrogen_import(tmp_path):
    from lmms_mcp.project.hydrogen import import_hydrogen

    source = tmp_path / "pattern.h2song"
    source.write_text(
        """<h2song formatVersion="2">
  <songProperties><bpm>128</bpm></songProperties>
  <patternlist>
    <pattern name="Beat">
      <note><position>0</position><frequency>440</frequency><velocity>1</velocity></note>
      <note><position>24</position><midiNote>48</midiNote><velocity>0.5</velocity></note>
    </pattern>
  </patternlist>
</h2song>""",
        encoding="utf-8",
    )
    project = tmp_path / "hydrogen.mmpz"
    result = import_hydrogen(source, project)
    assert result["notes"] == 2 and result["tracks"] == 1
    assert result["tempo_bpm"] == 128
    imported = ProjectEngine.load(project)
    assert len(imported.document.root.findall(".//note")) == 2


def test_project_bundle(tmp_path):
    from lmms_mcp.project.bundle import bundle_project

    engine = _engine(tmp_path)
    track_index = _instrument_track(engine)
    from lmms_mcp.music import samples

    samples.add_sample_track(engine, "Drums")
    sample_file = tmp_path / "kick.wav"
    sample_file.write_bytes(b"RIFF fake audio")
    samples.add_clip(engine, "Drums", str(sample_file))
    resources = tmp_path / "resources"
    resources.mkdir()
    (resources / "snare.wav").write_bytes(b"RIFF fake snare")
    samples.add_clip(engine, "Drums", "snare.wav")
    engine.save(engine.path)

    out = tmp_path / "bundle" / "bundled.mmp"
    result = bundle_project(engine, out, search_roots=[resources])
    assert result["copied_count"] == 2 and result["missing_count"] == 0
    assert (out.parent / "samples" / "kick.wav").exists()
    assert (out.parent / "samples" / "snare.wav").exists()
    bundled = ProjectEngine.load(out)
    srcs = bundled.sample_references()
    assert any(src.startswith("samples/") for src in srcs)


def test_settings_accept_optional_lmms_source_root(tmp_path):
    from lmms_mcp.settings import ServerSettings

    exe = tmp_path / "lmms.exe"
    exe.write_bytes(b"")
    source = tmp_path / "lmms-source"
    source.mkdir()
    settings = ServerSettings.model_validate({
        "lmms_executable": str(exe),
        "lmms_source_root": str(source),
        "working_directory": str(tmp_path),
        "backup_directory": str(tmp_path / "backups"),
        "default_export_directory": str(tmp_path / "exports"),
    })
    settings.resolve_paths()
    assert Path(settings.lmms_source_root) == source.resolve()


def test_source_root_discovery_without_hardcoded_paths(tmp_path, monkeypatch):
    from types import SimpleNamespace

    from lmms_mcp.tools.plugins import _source_root

    monkeypatch.delenv("LMMS_SOURCE_ROOT", raising=False)
    portable = tmp_path / "LMMS-Tout" / "LMMSPortable" / "App" / "LMMS"
    portable.mkdir(parents=True)
    exe = portable / "lmms.exe"
    exe.write_bytes(b"")
    source = tmp_path / "LMMS-Tout" / "lmms-source"
    source.mkdir()
    (source / "plugins").mkdir()
    settings = SimpleNamespace(lmms_executable=str(exe), lmms_source_root=None)
    assert _source_root(settings) == source.resolve()


def test_focus_window_attaches_to_foreground_thread(monkeypatch):
    from types import SimpleNamespace

    from lmms_mcp.gui import automation as gui

    calls = []
    state = {"foreground": 100}

    def get_foreground_window():
        return state["foreground"]

    def get_window_thread_process_id(hwnd, _unused):
        return 11 if int(hwnd.value or 0) == 100 else 22

    def set_foreground_window(hwnd):
        state["foreground"] = int(hwnd.value or 0)
        return True

    def attach_thread_input(current, target, enabled):
        calls.append((current, target, enabled))
        return True

    user32 = SimpleNamespace(
        ShowWindow=lambda hwnd, command: True,
        GetForegroundWindow=get_foreground_window,
        GetWindowThreadProcessId=get_window_thread_process_id,
        AttachThreadInput=attach_thread_input,
        BringWindowToTop=lambda hwnd: True,
        SetForegroundWindow=set_foreground_window,
        SetActiveWindow=lambda hwnd: hwnd,
        keybd_event=lambda vk, scan, flags, extra: calls.append(("key", vk, flags)),
    )
    kernel32 = SimpleNamespace(GetCurrentThreadId=lambda: 33)
    monkeypatch.setattr(gui, "_user32", lambda: user32)
    monkeypatch.setattr(gui, "_kernel32", lambda: kernel32)
    monkeypatch.setattr(gui, "time", SimpleNamespace(sleep=lambda seconds: None))

    assert gui.focus_window(200) is True
    assert (33, 11, True) in calls
    assert (33, 11, False) in calls


def test_find_lmms_window_ignores_tooltips(monkeypatch):
    from lmms_mcp.gui import automation as gui

    windows = [
        {"hwnd": 1, "title": "lmms", "class": "Qt5QWindowToolTipSaveBits"},
        {"hwnd": 2, "title": "Heavy_Techno - LMMS 1.2.2", "class": "Qt5QWindowIcon"},
    ]
    monkeypatch.setattr(gui, "list_lmms_windows", lambda: windows)
    assert gui.find_lmms_window() == 2
    assert gui.find_lmms_window("Heavy_Techno") == 2


def test_paste_text_uses_clipboard(monkeypatch):
    import sys
    from types import ModuleType

    from lmms_mcp.gui import automation as gui

    calls = []
    clipboard = ModuleType("win32clipboard")
    clipboard.OpenClipboard = lambda: calls.append("open")
    clipboard.EmptyClipboard = lambda: calls.append("empty")
    clipboard.SetClipboardText = lambda text: calls.append(("text", text))
    clipboard.CloseClipboard = lambda: calls.append("close")
    monkeypatch.setitem(sys.modules, "win32clipboard", clipboard)

    assert gui.paste_text(r"C:\proj\test.mmpz") is True
    assert calls == [
        "open",
        "empty",
        ("text", r"C:\proj\test.mmpz"),
        "close",
    ]


def test_send_shortcut_releases_modifier_with_special_key(monkeypatch):
    from types import SimpleNamespace

    from lmms_mcp.gui import automation as gui

    calls = []
    user32 = SimpleNamespace(
        keybd_event=lambda vk, scan, flags, extra: calls.append((vk, flags)),
        VkKeyScanW=lambda char: ord(char),
    )
    monkeypatch.setattr(gui, "_user32", lambda: user32)
    monkeypatch.setattr(gui, "time", SimpleNamespace(sleep=lambda seconds: None))

    gui.send_shortcut(["ctrl"], "ENTER")
    assert (0x11, 0) in calls  # Ctrl down
    assert (0x11, 2) in calls  # Ctrl up
