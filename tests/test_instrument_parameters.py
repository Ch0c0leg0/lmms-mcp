"""Regression tests for plugin discovery and deep instrument parameters."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from lxml import etree

from lmms_mcp.instruments.parameters import get_instrument_parameters, set_instrument_parameters
from lmms_mcp.plugins.source_params import extract_save_settings
from lmms_mcp.project.engine import ProjectEngine
from lmms_mcp.project.formats import ProjectDocument, ProjectFormat, save_document
from lmms_mcp.music.tracks import add_instrument_track


def _engine(tmp_path: Path) -> ProjectEngine:
    root = etree.Element("lmms-project", {"creator": "LMMS", "type": "song", "version": "1.0", "creatorversion": "1.2.2"})
    etree.SubElement(root, "head", {"bpm": "120", "mastervol": "100", "masterpitch": "0", "timesig_numerator": "4", "timesig_denominator": "4"})
    song = etree.SubElement(root, "song")
    etree.SubElement(song, "trackcontainer", {"type": "song"})
    path = tmp_path / "params.mmp"
    doc = ProjectDocument(path=path, format=ProjectFormat.MMP, raw_bytes=b"", xml_bytes=b"", tree=etree.ElementTree(root), root=root, sha256="")
    save_document(doc, path, create_backup=False)
    return ProjectEngine.load(path)


def test_extract_save_settings_handles_spaces_and_indexed_names():
    source = '''
    m_osc1.saveSettings( _doc, _this, "o1vol" );
    m_osc[i]->m_volumeModel.saveSettings( _doc, _this, "vol" + is );
    m_osc[i]->m_wave.saveSettings( _doc, _this,
        "wavetype" + QString::number( i ) );
    _this.setAttribute( "userwavefile0", m_sample->audioFile() );
    m_range.setRange( "0.1", "1" );
    '''
    params = extract_save_settings(source)
    assert "o1vol" in params
    assert "vol0" in params and "vol2" in params
    assert "wavetype0" in params and "wavetype2" in params
    assert "userwavefile0" in params
    assert "0.1" not in params and "1" not in params


def test_deep_instrument_parameters(tmp_path):
    engine = _engine(tmp_path)
    index = add_instrument_track(engine, "Bass", "lb302")
    set_instrument_parameters(engine, index, {
        "cutoff": "900",              # alias -> vcf_cut
        "vcf_res": "0.7",
        "eldata.fcut": "4200",        # dotted section path
        "eldata.elvol.att": "12",     # nested envelope
        "arpeggiator.arptime": "75",
        "vol": "80",                  # track level
        "track.muted": "1",
    })
    info = get_instrument_parameters(engine, index)
    assert info["name"] == "lb302"
    assert info["params"]["vcf_cut"] == "900"
    assert info["params"]["vcf_res"] == "0.7"
    assert info["sections"]["eldata"]["fcut"] == "4200"
    assert info["sections"]["eldata"]["elvol"]["att"] == "12"
    assert info["sections"]["arpeggiator"]["arptime"] == "75"
    assert info["track_params"]["vol"] == "80"
    assert info["track"]["muted"] == "1"


def test_instrument_parameters_missing_track(tmp_path):
    engine = _engine(tmp_path)
    try:
        get_instrument_parameters(engine, "does-not-exist")
    except ValueError as exc:
        assert "Track not found" in str(exc)
    else:
        raise AssertionError("expected ValueError")
