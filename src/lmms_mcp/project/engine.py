"""LMMS project inspection and modification engine."""

from __future__ import annotations

import hashlib
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from lxml import etree

from .formats import ProjectDocument, ProjectFormat, load_document, save_document, sha256_file

TRACK_TYPE_MAP = {
    "0": "instrument",
    "1": "beat_bassline",
    "2": "sample",
    "5": "automation",
    "6": "master_automation",
}


@dataclass
class ProjectEngine:
    document: ProjectDocument
    _original_hash: str

    @classmethod
    def load(cls, path: str | Path) -> "ProjectEngine":
        doc = load_document(path)
        return cls(document=doc, _original_hash=doc.sha256)

    @property
    def path(self) -> Path:
        return self.document.path

    @property
    def format(self):
        return self.document.format

    def current_hash(self) -> str:
        return sha256_file(self.document.path) if self.document.path.exists() else self.document.sha256

    def has_source_changed(self) -> bool:
        return self.current_hash() != self._original_hash

    def metadata(self) -> dict[str, Any]:
        root = self.document.root
        head = root.find("head")
        meta = {
            "path": str(self.document.path),
            "format": str(self.document.format.value),
            "creator": root.get("creator"),
            "creatorversion": root.get("creatorversion"),
            "version": root.get("version"),
            "type": root.get("type"),
        }
        if head is not None:
            meta["head"] = {k: head.get(k) for k in head.attrib}
        return meta

    def tempo(self) -> str | None:
        head = self.document.root.find("head")
        return head.get("bpm") if head is not None else None

    def time_signature(self) -> tuple[str | None, str | None]:
        head = self.document.root.find("head")
        if head is None:
            return None, None
        return head.get("timesig_numerator"), head.get("timesig_denominator")

    def master_settings(self) -> dict[str, str | None]:
        head = self.document.root.find("head")
        if head is None:
            return {}
        return {
            "mastervol": head.get("mastervol"),
            "masterpitch": head.get("masterpitch"),
            "bpm": head.get("bpm"),
            "timesig_numerator": head.get("timesig_numerator"),
            "timesig_denominator": head.get("timesig_denominator"),
        }

    def _song_container(self) -> etree._Element | None:
        song = self.document.root.find("song")
        if song is None:
            return None
        return song.find("trackcontainer")

    def list_tracks(self, include_nested: bool = False) -> list[dict[str, Any]]:
        container = self._song_container()
        if container is None:
            return []
        result = []
        for idx, track in enumerate(container.findall("track")):
            info = self._track_summary(track, idx)
            result.append(info)
            if include_nested and track.find("bbtrack/trackcontainer") is not None:
                nested_container = track.find("bbtrack/trackcontainer")
                for nidx, ntrack in enumerate(nested_container.findall("track")):
                    ninfo = self._track_summary(ntrack, nidx, parent_index=idx)
                    result.append(ninfo)
        return result

    def _track_summary(self, track: etree._Element, index: int, parent_index: int | None = None) -> dict[str, Any]:
        info: dict[str, Any] = {
            "index": index,
            "name": track.get("name"),
            "type_code": track.get("type"),
            "type": TRACK_TYPE_MAP.get(track.get("type", ""), "unknown"),
            "muted": track.get("muted"),
            "solo": track.get("solo"),
        }
        if parent_index is not None:
            info["parent_index"] = parent_index
        it = track.find("instrumenttrack")
        if it is not None:
            inst = it.find("instrument")
            if inst is not None:
                info["instrument"] = inst.get("name")
            info["vol"] = it.get("vol")
            info["pan"] = it.get("pan")
            info["pitch"] = it.get("pitch")
            info["fxch"] = it.get("fxch")
        st = track.find("sampletrack")
        if st is not None:
            info["sample_track"] = {"vol": st.get("vol"), "pan": st.get("pan")}
        bt = track.find("bbtrack")
        if bt is not None:
            info["beat_bassline"] = True
        at = track.find("automationtrack")
        if at is not None:
            info["automation_track"] = True
        # patterns
        patterns = track.findall("pattern")
        info["pattern_count"] = len(patterns)
        return info

    def get_track(self, selector: int | str, nested: bool = False) -> etree._Element | None:
        tracks = self.list_tracks(include_nested=nested)
        # find element
        container = self._song_container()
        if container is None:
            return None
        all_tracks = list(container.findall("track"))
        # flatten if nested
        candidates: list[etree._Element] = []
        for t in all_tracks:
            candidates.append(t)
            if nested:
                nested_container = t.find("bbtrack/trackcontainer")
                if nested_container is not None:
                    candidates.extend(nested_container.findall("track"))
        if isinstance(selector, int):
            if 0 <= selector < len(candidates):
                return candidates[selector]
            return None
        # by name
        for t in candidates:
            if t.get("name") == selector:
                return t
        return None

    def get_track_details(self, selector: int | str) -> dict[str, Any] | None:
        track = self.get_track(selector)
        if track is None:
            return None
        details: dict[str, Any] = {
            "name": track.get("name"),
            "type_code": track.get("type"),
            "type": TRACK_TYPE_MAP.get(track.get("type", ""), "unknown"),
            "muted": track.get("muted"),
            "solo": track.get("solo"),
        }
        it = track.find("instrumenttrack")
        if it is not None:
            details["instrumenttrack"] = dict(it.attrib)
            inst = it.find("instrument")
            if inst is not None:
                details["instrument"] = {"name": inst.get("name"), "params": dict(inst.attrib)}
            eldata = it.find("eldata")
            if eldata is not None:
                details["eldata"] = etree.tostring(eldata, encoding="unicode")
            fx = it.find("fxchain")
            if fx is not None:
                details["fxchain"] = {"numofeffects": fx.get("numofeffects"), "enabled": fx.get("enabled")}
        # patterns
        patterns = []
        for p in track.findall("pattern"):
            notes = []
            for n in p.findall("note"):
                notes.append(dict(n.attrib))
            patterns.append({"attributes": dict(p.attrib), "notes": notes})
        details["patterns"] = patterns
        # fxchain at track level
        fx = track.find("fxchain")
        if fx is not None and "fxchain" not in details:
            details["fxchain"] = {"numofeffects": fx.get("numofeffects"), "enabled": fx.get("enabled")}
        return details

    def list_patterns(self) -> list[dict[str, Any]]:
        result = []
        container = self._song_container()
        if container is None:
            return result
        candidates = list(container.findall("track"))
        for t in candidates:
            nested = t.find("bbtrack/trackcontainer")
            if nested is not None:
                candidates.extend(nested.findall("track"))
        for tidx, track in enumerate(candidates):
            for p in track.findall("pattern"):
                result.append(
                    {
                        "track_index": tidx,
                        "track_name": track.get("name"),
                        "attributes": dict(p.attrib),
                        "note_count": len(p.findall("note")),
                    }
                )
        return result

    def get_notes(self, track_selector: int | str, pattern_index: int = 0) -> list[dict[str, str]]:
        track = self.get_track(track_selector)
        if track is None:
            return []
        patterns = track.findall("pattern")
        if pattern_index >= len(patterns):
            return []
        return [dict(n.attrib) for n in patterns[pattern_index].findall("note")]

    def effects_chains(self) -> list[dict[str, Any]]:
        result = []
        container = self._song_container()
        if container is None:
            return result
        candidates = list(container.findall("track"))
        for t in candidates:
            nested = t.find("bbtrack/trackcontainer")
            if nested is not None:
                candidates.extend(nested.findall("track"))
        for track in candidates:
            for fx in track.findall(".//fxchain"):
                result.append(
                    {
                        "track": track.get("name"),
                        "numofeffects": fx.get("numofeffects"),
                        "enabled": fx.get("enabled"),
                        "xml": etree.tostring(fx, encoding="unicode"),
                    }
                )
        # mixer
        mixer = self.document.root.find("song/fxmixer")
        if mixer is not None:
            for ch in mixer.findall("fxchannel"):
                fx = ch.find("fxchain")
                result.append(
                    {
                        "mixer_channel": ch.get("name"),
                        "num": ch.get("num"),
                        "numofeffects": fx.get("numofeffects") if fx is not None else None,
                        "enabled": fx.get("enabled") if fx is not None else None,
                    }
                )
        return result

    def mixer_channels(self) -> list[dict[str, str | None]]:
        mixer = self.document.root.find("song/fxmixer")
        if mixer is None:
            return []
        result = []
        for ch in mixer.findall("fxchannel"):
            result.append(dict(ch.attrib))
        return result

    def automation(self) -> list[dict[str, Any]]:
        result = []
        # master automation track
        for at in self.document.root.findall("song/track[@type='6']/automationtrack"):
            result.append({"scope": "master", "element": etree.tostring(at, encoding="unicode")})
        # song-level automation track containers
        container = self._song_container()
        if container is not None:
            for track in container.findall("track"):
                if track.get("type") == "5":
                    at = track.find("automationtrack")
                    if at is not None:
                        result.append({"scope": "song", "name": track.get("name"), "element": etree.tostring(at, encoding="unicode")})
        # automation patterns in automation tracks
        patterns = []
        for ap in self.document.root.findall(".//automationpattern"):
            patterns.append(dict(ap.attrib))
        result.append({"automation_patterns": patterns})
        return result

    def controllers(self) -> list[str]:
        controllers = self.document.root.find("song/controllers")
        if controllers is None:
            return []
        return [etree.tostring(c, encoding="unicode") for c in controllers]

    def sample_references(self) -> list[str]:
        refs = []
        for node in self.document.root.iter():
            for attr in ("src",):
                if attr in node.attrib:
                    refs.append(node.attrib[attr])
        # dedupe
        seen = set()
        out = []
        for r in refs:
            if r not in seen:
                seen.add(r)
                out.append(r)
        return out

    # Modifications
    def set_project_settings(
        self,
        *,
        bpm: str | None = None,
        timesig_numerator: str | None = None,
        timesig_denominator: str | None = None,
        mastervol: str | None = None,
        masterpitch: str | None = None,
    ) -> dict[str, str | None]:
        head = self.document.root.find("head")
        if head is None:
            raise ValueError("Project has no <head> element")
        if bpm is not None:
            head.set("bpm", str(bpm))
        if timesig_numerator is not None:
            head.set("timesig_numerator", str(timesig_numerator))
        if timesig_denominator is not None:
            head.set("timesig_denominator", str(timesig_denominator))
        if mastervol is not None:
            head.set("mastervol", str(mastervol))
        if masterpitch is not None:
            head.set("masterpitch", str(masterpitch))
        return self.master_settings()

    def rename_track(self, selector: int | str, new_name: str) -> str:
        track = self.get_track(selector)
        if track is None:
            raise ValueError(f"Track not found: {selector}")
        clean_name = str(new_name).strip()
        if not clean_name:
            raise ValueError("Track name cannot be empty")
        old = track.get("name")
        track.set("name", clean_name)
        return old or ""

    def copy_project(self, destination: str | Path) -> Path:
        destination = Path(destination)
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(self.document.path, destination)
        return destination

    def create_backup(self, backup_dir: str | Path | None = None) -> Path:
        if backup_dir is None:
            backup_dir = Path(self.document.path).parent
        backup_dir = Path(backup_dir)
        backup_dir.mkdir(parents=True, exist_ok=True)
        import datetime

        stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        dest = backup_dir / f"{self.document.path.name}.{stamp}.bak"
        counter = 0
        while dest.exists():
            counter += 1
            dest = backup_dir / f"{self.document.path.name}.{stamp}_{counter}.bak"
        shutil.copy2(self.document.path, dest)
        return dest

    def save(self, destination: str | Path | None = None, *, pretty: bool = False) -> Path:
        if destination is None:
            destination = self.document.path
        dest = Path(destination)
        if dest.suffix.lower() == ".mmpz":
            self.document.format = ProjectFormat.MMPZ
        elif dest.suffix.lower() == ".mmp":
            self.document.format = ProjectFormat.MMP
        result = save_document(self.document, dest, create_backup=False)
        self.document.path = dest
        return result

    def to_xml(self) -> str:
        from .formats import serialize_document

        return serialize_document(self.document).decode("utf-8", errors="replace")