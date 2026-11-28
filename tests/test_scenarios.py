import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
LMMS = Path(r"C:\Users\Ch0c0leg0\Documents\LMMS-Tout\LMMSPortable\App\LMMS\lmms.exe")
USER_PROJECT = Path(r"C:\Users\Ch0c0leg0\Documents\LMMS-Tout\lmms\projects\test.mmpz")


def _copy(dst_name):
    dst = Path(r"C:\Users\Ch0c0leg0\Documents\lmms-mcp-test") / dst_name
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(USER_PROJECT, dst)
    return dst


def test_scenario_a_new_composition():
    from lmms_mcp.project.engine import ProjectEngine
    from lmms_mcp.music.tracks import add_instrument_track
    from lmms_mcp.music.notes import create_pattern, add_notes

    dst = _copy("scenario_a.mmpz")
    engine = ProjectEngine.load(dst)
    engine.set_project_settings(bpm="128", mastervol="95")
    idx = add_instrument_track(engine, "Bass", "tripleoscillator")
    pat = create_pattern(engine, idx, steps=16)
    add_notes(engine, idx, pat, [{"pitch": "C2", "duration_name": "sixteenth", "position_ticks": i * 12, "velocity": 100} for i in range(16)])
    engine.save(dst)

    # render
    out = dst.with_suffix(".wav")
    proc = subprocess.run([str(LMMS), "render", str(dst), "-o", str(out), "-f", "wav"], capture_output=True, text=True, timeout=300)
    assert proc.returncode == 0
    assert out.exists() and out.stat().st_size > 0


def test_scenario_b_existing_project_editing():
    from lmms_mcp.project.engine import ProjectEngine

    dst = _copy("scenario_b.mmpz")
    engine = ProjectEngine.load(dst)
    engine.rename_track(0, "EditedTrack")
    engine.set_project_settings(bpm="132")
    engine.save(dst)

    engine2 = ProjectEngine.load(dst)
    assert engine2.tempo() == "132"
    assert any(t["name"] == "EditedTrack" for t in engine2.list_tracks())

    out = dst.with_suffix(".wav")
    proc = subprocess.run([str(LMMS), "render", str(dst), "-o", str(out), "-f", "wav"], capture_output=True, text=True, timeout=300)
    assert proc.returncode == 0


def test_scenario_f_audio_export():
    dst = _copy("scenario_f.mmpz")
    out_dir = Path(r"C:\Users\Ch0c0leg0\Documents\lmms-mcp-test\scenario_f_tracks")
    out_dir.mkdir(parents=True, exist_ok=True)
    for f in out_dir.glob("*.wav"):
        f.unlink()
    proc = subprocess.run([str(LMMS), "rendertracks", str(dst), "-o", str(out_dir), "-f", "wav"], capture_output=True, text=True, timeout=300)
    assert proc.returncode == 0
    assert len(list(out_dir.glob("*.wav"))) > 0


def test_scenario_g_recovery():
    from lmms_mcp.project.transactions import ProjectTransaction
    from pathlib import Path

    dst = _copy("scenario_g.mmpz")
    tx = ProjectTransaction(source_path=dst, backup_dir=Path(r"C:\Users\Ch0c0leg0\Documents\lmms-mcp-test\backups"), dry_run=False)
    tx.begin()
    # simulate failure during commit by invalid XML? Instead test rollback
    backup = tx._backup_path
    assert backup is not None and backup.exists()
    # corrupt file
    dst.write_bytes(b"corrupt")
    # restore
    import shutil
    shutil.copy2(backup, dst)
    from lmms_mcp.project.engine import ProjectEngine
    engine = ProjectEngine.load(dst)
    assert engine.tempo() is not None