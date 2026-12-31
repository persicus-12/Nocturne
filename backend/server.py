from __future__ import annotations

import os
import random
import shutil
import threading
import time
from collections import deque
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.responses import Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from app.db.session import SessionLocal, init_db
from app.db.models import Track, Playlist, PlaylistTrack
from app.db.playlists import (
    get_or_create_playlist, list_playlists, add_track_to_playlist,
    tracks_in_playlist, delete_playlist,
)
from app.db.utils import clear_library
from app.indexer.scan_basic import scan_folder_basic
from app.recommender.knn import Recommender

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)
init_db()

app = FastAPI(title="Nocturne Local Engine", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:1420", "http://127.0.0.1:1420", "http://tauri.localhost", "https://tauri.localhost"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_lock = threading.RLock()
_player = None
_player_error: Optional[str] = None
_recommender = Recommender()
_current_track_id: Optional[int] = None
_queue: deque[int] = deque()
_history: list[int] = []
_history_index = -1
_current_playlist_id: Optional[int] = None
_mode = "normal"
_volume = 72
_eq = {"bass": 50, "mid": 50, "treble": 50}
_eq_path = Path.home() / ".ai_music_player_eq.json"
_analysis = {"running": False, "done": 0, "total": 0, "ok": 0, "failed": [], "error": None}
_analysis_thread: Optional[threading.Thread] = None
_ai_device: Optional[str] = None
_ai_model_instance = None
_ai_model_lock = threading.RLock()
_ai_model_error: Optional[str] = None
_ai_model_loaded_at: Optional[str] = None
_ai_model_loading = False
_last_auto_advance = 0.0
_spectrum_cache: dict[str, tuple[float, object] | None] = {}


def _ai_model_status():
    checkpoint = ROOT / "models" / "efficientnet_b3_full" / "best_model_full.pth"
    labels = ROOT / "data" / "label_classes_full.npy"

    with _ai_model_lock:
        model = _ai_model_instance
        return {
            "loaded": model is not None,
            "loading": _ai_model_loading,
            "error": _ai_model_error,
            "device": model.device.type if model is not None else None,
            "architecture": "EfficientNet-B3",
            "genres": list(model.labels) if model is not None else [],
            "genre_count": len(model.labels) if model is not None else None,
            "loaded_at": _ai_model_loaded_at,
            "checkpoint_ready": checkpoint.is_file(),
            "labels_ready": labels.is_file(),
        }


def _get_ai_model():
    global _ai_model_instance, _ai_model_error
    global _ai_model_loaded_at, _ai_model_loading, _ai_device

    with _ai_model_lock:
        if _ai_model_instance is not None:
            return _ai_model_instance

        _ai_model_loading = True
        _ai_model_error = None

        try:
            from app.ai.model import GenreModel

            model = GenreModel()
            _ai_model_instance = model
            _ai_device = model.device.type
            _ai_model_loaded_at = time.strftime("%Y-%m-%dT%H:%M:%S")
            return model
        except Exception as exc:
            _ai_model_error = str(exc)
            raise
        finally:
            _ai_model_loading = False


def _reload_ai_model():
    global _ai_model_instance, _ai_model_error
    global _ai_model_loaded_at, _ai_model_loading, _ai_device

    with _ai_model_lock:
        _ai_model_instance = None
        _ai_device = None
        _ai_model_error = None
        _ai_model_loaded_at = None
        _ai_model_loading = True

        try:
            from app.ai.model import GenreModel

            model = GenreModel()
            _ai_model_instance = model
            _ai_device = model.device.type
            _ai_model_loaded_at = time.strftime("%Y-%m-%dT%H:%M:%S")
            return model
        except Exception as exc:
            _ai_model_error = str(exc)
            raise
        finally:
            _ai_model_loading = False


try:
    import json
    if _eq_path.exists():
        loaded = json.loads(_eq_path.read_text(encoding="utf-8"))
        _eq.update({k: int(loaded.get(k, 50)) for k in _eq})
except Exception:
    pass


def _get_player():
    global _player, _player_error
    if _player is None and _player_error is None:
        try:
            from app.player.player import Player
            _player = Player()
            _player.set_volume(_volume)
            _player.set_eq(**_eq)
        except Exception as exc:
            _player_error = str(exc)
    if _player is None:
        raise HTTPException(status_code=503, detail=f"Audio engine unavailable: {_player_error}")
    return _player


def _track_dict(track: Track):
    return {
        "id": track.id,
        "path": track.path,
        "title": track.title or Path(track.path).stem,
        "artist": track.artist or "Unknown artist",
        "duration": float(track.duration or 0),
        "genre": track.genre or "Unclassified",
        "confidence": float(track.confidence or 0),
        "analyzed": bool(track.emb),
        "exists": bool(track.path and Path(track.path).exists()),
    }


def _get_track(track_id: int):
    with SessionLocal() as db:
        track = db.query(Track).filter(Track.id == track_id).first()
        if not track:
            raise HTTPException(404, "Track not found")
        return _track_dict(track)


def _library_tracks(playlist_id: Optional[int] = None):
    with SessionLocal() as db:
        if playlist_id is None:
            rows = db.query(Track).order_by(Track.id.desc()).all()
        else:
            rows = (db.query(Track).join(PlaylistTrack, PlaylistTrack.track_id == Track.id)
                    .filter(PlaylistTrack.playlist_id == playlist_id)
                    .order_by(PlaylistTrack.order.asc(), Track.id.asc()).all())
        return [_track_dict(t) for t in rows]


def _similar(track_id: int, top_k: int = 6):
    """Return only close musical neighbors, ranked for continuity of listening vibe.

    EfficientNet embeddings capture learned sonic texture; genre agreement is used
    as a second guardrail. We deliberately prefer fewer safe matches over a long,
    mood-breaking list.
    """
    try:
        raw = _recommender.similar_by_track_id(track_id, top_k=max(24, top_k * 4))
    except Exception:
        _recommender.build()
        raw = _recommender.similar_by_track_id(track_id, top_k=max(24, top_k * 4))

    current = _get_track(track_id)
    current_genre = current.get("genre", "")
    curated = []
    for item in raw:
        distance = float(item.get("distance", 1.0))
        genre_match = _genre_similarity(current_genre, item.get("genre"))

        # Different genres are allowed only when the learned sonic fingerprint
        # is exceptionally close. Related genres get a slightly wider margin.
        if genre_match >= 0.99:
            max_distance = 0.36
        elif genre_match >= 0.55:
            max_distance = 0.25
        else:
            max_distance = 0.15
        if distance > max_distance:
            continue

        embedding_match = max(0.0, 1.0 - min(distance / 0.42, 1.0))
        # Genre continuity has meaningful weight so a closer but unrelated
        # genre does not outrank a slightly farther, compatible neighbor.
        vibe_score = round(100 * (0.62 * embedding_match + 0.38 * genre_match))
        warning = distance >= 0.21 or genre_match < 0.99
        curated.append({
            **item,
            "vibe_score": vibe_score,
            "vibe_warning": warning,
        })

    curated.sort(key=lambda item: (item["vibe_warning"], -item["vibe_score"], item["distance"]))
    return curated[:max(1, min(top_k, 50))]


def _play_id(track_id: int, record_history: bool = True):
    global _current_track_id, _history, _history_index
    track = _get_track(track_id)
    if not track["exists"]:
        raise HTTPException(404, "Audio file no longer exists on disk")
    player = _get_player()
    player.set_media(track["path"])
    player.play()
    player.set_volume(_volume)
    player.set_eq(**_eq)
    if record_history and _current_track_id != track_id:
        _history = _history[:_history_index + 1]
        _history.append(track_id)
        if len(_history) > 40:
            _history = _history[-40:]
        _history_index = len(_history) - 1
    _current_track_id = track_id
    return track



def _spectrum_at(path: str, position_ms: int, bars: int = 32):
    """Return the same normalized 32-band Mel spectrum used by the legacy player UI."""
    cached = _spectrum_cache.get(path, "missing")
    if cached == "missing":
        try:
            import librosa
            import numpy as np
            audio, sr = librosa.load(path, sr=None, mono=True)
            duration_ms = (len(audio) / sr) * 1000.0 if sr else 0.0
            mel = librosa.feature.melspectrogram(
                y=audio, sr=sr, n_mels=bars, n_fft=2048, hop_length=512, power=2.0
            )
            db = librosa.power_to_db(mel, ref=np.max)
            low, high = float(db.min()), float(db.max())
            normalized = np.zeros_like(db) if high - low < 1e-6 else (db - low) / (high - low)
            cached = (duration_ms, normalized)
            _spectrum_cache[path] = cached
        except Exception:
            _spectrum_cache[path] = None
            return []
    if not cached:
        return []
    duration_ms, matrix = cached
    if duration_ms <= 0 or matrix is None or matrix.size == 0:
        return []
    frames = matrix.shape[1]
    ratio = max(0.0, min(position_ms / duration_ms, 1.0))
    index = max(0, min(int(ratio * (frames - 1)), frames - 1))
    return [float(value) for value in matrix[:, index].tolist()]


def _eligible_tracks():
    with SessionLocal() as db:
        if _current_playlist_id is None:
            rows = db.query(Track).order_by(Track.id.asc()).all()
        else:
            rows = (db.query(Track).join(PlaylistTrack, PlaylistTrack.track_id == Track.id)
                    .filter(PlaylistTrack.playlist_id == _current_playlist_id)
                    .order_by(PlaylistTrack.order.asc(), Track.id.asc()).all())
        return [t.id for t in rows if t.path and Path(t.path).exists()]


def _genre_norm(value: Optional[str]) -> str:
    if not value:
        return ""
    value = value.lower().strip()
    if value in {"", "unknown", "unclassified", "none", "n/a"}:
        return ""
    mapping = {
        "rock_metal": "rock", "rock metal": "rock", "metal": "rock", "rock": "rock",
        "hiphop_rap": "rap", "hip hop": "rap", "hip-hop": "rap", "rap": "rap",
        "pop": "pop", "jazz": "jazz", "classical": "classical",
        "blues_country": "country", "country": "country",
        "latin_reggae": "latin", "latin": "latin", "reggae": "latin",
        "electronic": "electronic", "electro": "electronic",
    }
    return mapping.get(value, value)


def _genre_similarity(g1: Optional[str], g2: Optional[str]) -> float:
    a, b = _genre_norm(g1), _genre_norm(g2)
    if not a or not b:
        return 0.2
    if a == b:
        return 1.0
    related = {
        "rock": {"rock", "metal"}, "rap": {"rap", "hip hop", "hip-hop"},
        "pop": {"pop", "electronic"}, "electronic": {"electronic", "pop"},
        "jazz": {"jazz", "blues"}, "country": {"country", "blues"},
        "latin": {"latin", "reggae"},
    }
    return 0.6 if any(a in group and b in group for group in related.values()) else 0.2


def _next_track():
    global _last_auto_advance
    if _queue:
        return _play_id(_queue.popleft())
    ids = _eligible_tracks()
    if not ids:
        return None
    if _current_track_id not in ids:
        return _play_id(ids[0])
    if _mode == "shuffle":
        choices = [i for i in ids if i != _current_track_id]
        return _play_id(random.choice(choices or ids))
    if _mode == "similar":
        sims = _similar(_current_track_id, 50)
        recent_ids = set(_history[-10:])
        allowed = set(ids)
        candidates = [
            item for item in sims
            if item["id"] in allowed
            and item["id"] != _current_track_id
            and item["id"] not in recent_ids
        ]
        if candidates:
            # Clean matches are sorted first. A warned match is used only when
            # there is no unwarned neighbor left in the current library.
            candidates.sort(key=lambda item: (item.get("vibe_warning", False), -item.get("vibe_score", 0)))
            return _play_id(candidates[0]["id"])
        # Do not silently jump to a different atmosphere in Similar mode.
        return None
    idx = ids.index(_current_track_id)
    return _play_id(ids[(idx + 1) % len(ids)])


class ScanRequest(BaseModel):
    folder: str
    replace: bool = False

class PlaylistRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)

class TrackAction(BaseModel):
    track_id: int
    playlist_id: Optional[int] = None

class QueueRequest(BaseModel):
    track_ids: list[int]

class VolumeRequest(BaseModel):
    value: int = Field(ge=0, le=100)

class SeekRequest(BaseModel):
    position_ms: int = Field(ge=0)

class EqRequest(BaseModel):
    bass: int = Field(ge=0, le=100)
    mid: int = Field(ge=0, le=100)
    treble: int = Field(ge=0, le=100)

class ModeRequest(BaseModel):
    mode: str

class OrganizeRequest(BaseModel):
    destination: str
    operation: str = "copy"

class ExportRequest(BaseModel):
    path: str
    playlist_id: Optional[int] = None


@app.get("/api/health")
def health():
    try:
        _get_player()
    except HTTPException:
        pass

    model_status = _ai_model_status()
    detected_device = model_status["device"] or "cpu"
    gpu_name = None

    if detected_device == "cuda":
        try:
            import torch
            gpu_name = torch.cuda.get_device_name(0)
        except Exception:
            gpu_name = None

    checkpoint = ROOT / "models" / "efficientnet_b3_full" / "best_model_full.pth"
    labels = ROOT / "data" / "label_classes_full.npy"
    label_count = model_status["genre_count"]

    if label_count is None and labels.exists():
        try:
            import numpy as np
            label_count = len(np.load(labels, allow_pickle=True).tolist())
        except Exception:
            pass

    return {
        "ok": True,
        "app": "Nocturne",
        "python": os.sys.version.split()[0],
        "device": detected_device,
        "gpu": gpu_name,
        "player_ready": _player is not None,
        "player_error": _player_error,
        "checkpoint_ready": checkpoint.is_file(),
        "labels_ready": labels.is_file(),
        "label_count": label_count,
        "ai_model_loaded": model_status["loaded"],
        "ai_model_error": model_status["error"],
    }


@app.get("/api/library")
def library(q: str = "", genre: str = "all", playlist_id: Optional[int] = None, folder: str = ""):
    tracks = _library_tracks(playlist_id)
    if q:
        needle = q.casefold()
        tracks = [t for t in tracks if needle in t["title"].casefold() or needle in t["artist"].casefold() or needle in t["path"].casefold()]
    if genre != "all":
        tracks = [t for t in tracks if t["genre"].casefold() == genre.casefold()]
    if folder:
        base = os.path.normcase(os.path.abspath(folder))
        def in_folder(track):
            try:
                return os.path.commonpath([base, os.path.normcase(os.path.abspath(track["path"]))]) == base
            except ValueError:
                return False
        tracks = [t for t in tracks if in_folder(t)]
    genres = sorted({t["genre"] for t in _library_tracks() if t["genre"] and t["genre"] != "Unclassified"})
    analyzed = sum(1 for t in _library_tracks() if t["analyzed"])
    return {"tracks": tracks, "total": len(_library_tracks()), "analyzed": analyzed, "genres": genres}

@app.get("/api/folders")
def folders():
    paths = set()
    for track in _library_tracks():
        if track["path"] and Path(track["path"]).exists():
            paths.add(str(Path(track["path"]).parent))
    return sorted(paths)

@app.post("/api/library/scan")
def scan(req: ScanRequest):
    global _current_track_id, _current_playlist_id, _history_index
    folder = Path(req.folder).expanduser()
    if not folder.is_dir():
        raise HTTPException(400, "Selected folder does not exist")
    removed = clear_library() if req.replace else 0
    if req.replace:
        try:
            if _player is not None:
                _player.stop()
        except Exception:
            pass
        _current_track_id = None
        _current_playlist_id = None
        _queue.clear()
        _history.clear()
        _history_index = -1
    added = scan_folder_basic(str(folder))
    _recommender.build()
    return {"added": added, "removed": removed, "tracks": len(_library_tracks())}

@app.delete("/api/library")
def clear_all():
    global _current_track_id, _current_playlist_id, _history_index
    removed = clear_library()
    try:
        if _player is not None:
            _player.stop()
    except Exception:
        pass
    _current_track_id = None
    _current_playlist_id = None
    _history.clear()
    _history_index = -1
    _queue.clear()
    _recommender.build()
    return {"removed": removed}

@app.post("/api/library/organize")
def organize(req: OrganizeRequest):
    destination = Path(req.destination)
    if not destination.exists() or not destination.is_dir():
        raise HTTPException(400, "Destination folder does not exist")
    if req.operation not in ("copy", "move"):
        raise HTTPException(400, "Operation must be copy or move")
    moved = copied = failed = 0
    with SessionLocal() as db:
        tracks = db.query(Track).filter(Track.genre.isnot(None), Track.genre != "").all()
        for track in tracks:
            src = Path(track.path)
            if not src.is_file():
                continue
            genre = "".join(c if c not in '<>:"/\\|?*' else "_" for c in (track.genre or "Unknown"))
            target_dir = destination / genre
            target_dir.mkdir(parents=True, exist_ok=True)
            target = target_dir / src.name
            stem, suffix, n = src.stem, src.suffix, 1
            while target.exists():
                target = target_dir / f"{stem} ({n}){suffix}"
                n += 1
            try:
                if req.operation == "move":
                    shutil.move(str(src), str(target))
                    track.path = str(target)
                    moved += 1
                else:
                    shutil.copy2(str(src), str(target))
                    copied += 1
            except Exception:
                failed += 1
        db.commit()
    return {"moved": moved, "copied": copied, "failed": failed}

@app.get("/api/playlists")
def playlists():
    result = []
    for p in list_playlists():
        result.append({"id": p.id, "name": p.name, "count": len(tracks_in_playlist(p.id))})
    return result

@app.post("/api/playlists")
def create_playlist(req: PlaylistRequest):
    try:
        p = get_or_create_playlist(req.name.strip())
    except Exception as exc:
        raise HTTPException(400, str(exc))
    return {"id": p.id, "name": p.name}

@app.delete("/api/playlists/{playlist_id}")
def remove_playlist(playlist_id: int):
    global _current_playlist_id
    removed = delete_playlist(playlist_id)
    if _current_playlist_id == playlist_id:
        _current_playlist_id = None
    return {"removed": removed}

@app.post("/api/playlists/{playlist_id}/tracks")
def playlist_add(playlist_id: int, req: TrackAction):
    _get_track(req.track_id)
    add_track_to_playlist(playlist_id, req.track_id)
    return {"ok": True}

@app.post("/api/playlists/{playlist_id}/suggestions")
def playlist_add_suggestions(playlist_id: int, req: TrackAction):
    sims = _similar(req.track_id, 5)
    for item in sims:
        add_track_to_playlist(playlist_id, item["id"])
    return {"added": len(sims)}

@app.post("/api/playlists/export")
def export_playlist(req: ExportRequest):
    tracks = _library_tracks(req.playlist_id)
    if not tracks:
        raise HTTPException(400, "No tracks to export")
    output = ["#EXTM3U"]
    for track in tracks:
        if track["exists"]:
            output.extend([f"#EXTINF:{int(track['duration']) if track['duration'] else -1},{track['title']}", track["path"]])
    Path(req.path).write_text("\n".join(output) + "\n", encoding="utf-8")
    return {"path": req.path, "count": len(output) // 2}

@app.get("/api/tracks/{track_id}/cover")
def track_cover(track_id: int):
    track = _get_track(track_id)
    if not track["exists"]:
        raise HTTPException(404, "Audio file not found")
    try:
        from mutagen import File as MutagenFile
        audio = MutagenFile(track["path"])
        if audio is None or audio.tags is None:
            raise HTTPException(404, "No embedded artwork")
        tags = audio.tags
        picture = None
        mime = "image/jpeg"
        if hasattr(tags, "getall"):
            frames = tags.getall("APIC")
            if frames:
                picture = frames[0].data
                mime = getattr(frames[0], "mime", mime) or mime
        if picture is None and hasattr(audio, "pictures") and audio.pictures:
            picture = audio.pictures[0].data
            mime = getattr(audio.pictures[0], "mime", mime) or mime
        if picture is None and "covr" in tags and tags["covr"]:
            picture = bytes(tags["covr"][0])
            mime = "image/png" if picture[:8] == b"\x89PNG\r\n\x1a\n" else "image/jpeg"
        if not picture:
            raise HTTPException(404, "No embedded artwork")
        return Response(content=picture, media_type=mime, headers={"Cache-Control": "public, max-age=86400"})
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(404, "Artwork unavailable")

@app.get("/api/recommendations/{track_id}")
def recommendations(track_id: int, limit: int = 8):
    _get_track(track_id)
    return _similar(track_id, max(1, min(limit, 50)))

@app.post("/api/ai/analyze")
def start_analysis():
    global _analysis_thread
    with _lock:
        if _analysis["running"]:
            return {"started": False, "message": "Analysis already running"}
        with SessionLocal() as db:
            ids = [row[0] for row in db.query(Track.id).filter(Track.emb.is_(None)).all()]
        if not ids:
            return {"started": False, "message": "All tracks are already analyzed", "total": 0}
        _analysis.update({"running": True, "done": 0, "total": len(ids), "ok": 0, "failed": [], "error": None})

        def work():
            global _ai_device
            try:
                model = _get_ai_model()
                with SessionLocal() as db:
                    for index, track_id in enumerate(ids, 1):
                        track = db.query(Track).filter(Track.id == track_id).first()
                        try:
                            if track and Path(track.path).is_file():
                                result = model.predict_and_embed(track.path)
                                track.genre = result["label"]
                                track.confidence = result["confidence"]
                                track.emb = result["embedding"].tobytes()
                                _analysis["ok"] += 1
                            elif track:
                                _analysis["failed"].append(track.path)
                        except Exception:
                            _analysis["failed"].append(track.path if track else str(track_id))
                        finally:
                            _analysis["done"] = index
                            db.commit()
                _recommender.build()
            except Exception as exc:
                _analysis["error"] = str(exc)
            finally:
                _analysis["running"] = False
        _analysis_thread = threading.Thread(target=work, daemon=True, name="NocturneAIAnalysis")
        _analysis_thread.start()
    return {"started": True, "total": len(ids)}

@app.get("/api/ai/model/status")
def ai_model_status():
    return _ai_model_status()


@app.post("/api/ai/model/reload")
def reload_ai_model():
    with _lock:
        if _analysis["running"]:
            raise HTTPException(
                status_code=409,
                detail="Cannot reload the AI model while analysis is running."
            )

        try:
            model = _reload_ai_model()
            return {
                "success": True,
                "message": "AI model loaded successfully.",
                "device": model.device.type,
                "genres": model.labels,
            }
        except Exception as exc:
            raise HTTPException(
                status_code=500,
                detail=f"AI model reload failed: {exc}"
            )


@app.get("/api/ai/status")
def analysis_status():
    return dict(_analysis)

@app.get("/api/player/status")
def player_status():
    track = _get_track(_current_track_id) if _current_track_id else None
    try:
        player = _get_player()
        playing = player.is_playing()
        length = max(0, player.get_length_ms())
        position = max(0, player.get_time_ms())
        if track and not playing and length > 0 and position >= length - 800 and time.monotonic() - _last_auto_advance > 1.5:
            globals()["_last_auto_advance"] = time.monotonic()
            _next_track()
            return player_status()
    except HTTPException:
        playing, length, position = False, 0, 0
    spectrum = _spectrum_at(track["path"], position) if track and track.get("path") and playing else []
    return {
        "track": track, "playing": playing, "length_ms": length, "position_ms": position,
        "volume": _volume, "mode": _mode, "queue": [_get_track(i) for i in list(_queue)], "equalizer": dict(_eq),
        "player_error": _player_error, "spectrum": spectrum,
    }

@app.post("/api/player/play")
def play(req: TrackAction):
    global _current_playlist_id
    _current_playlist_id = req.playlist_id
    return {"track": _play_id(req.track_id)}

@app.post("/api/player/toggle")
def toggle():
    player = _get_player()
    if player.is_playing():
        player.pause()
        return {"playing": False}
    if _current_track_id is None:
        ids = _eligible_tracks()
        if ids:
            _play_id(ids[0])
    else:
        player.play()
    return {"playing": True}

@app.post("/api/player/stop")
def stop():
    _get_player().stop()
    return {"stopped": True}

@app.post("/api/player/next")
def next_track():
    return {"track": _next_track()}

@app.post("/api/player/previous")
def previous_track():
    global _current_track_id, _history_index
    if _history_index <= 0:
        return {"track": _get_track(_current_track_id) if _current_track_id else None}
    _history_index -= 1
    previous_id = _history[_history_index]
    return {"track": _play_id(previous_id, record_history=False)}

@app.post("/api/player/seek")
def seek(req: SeekRequest):
    _get_player().set_time_ms(req.position_ms)
    return {"position_ms": req.position_ms}

@app.post("/api/player/volume")
def volume(req: VolumeRequest):
    global _volume
    _volume = req.value
    _get_player().set_volume(_volume)
    return {"volume": _volume}

@app.post("/api/player/mode")
def playback_mode(req: ModeRequest):
    global _mode
    if req.mode not in ("normal", "shuffle", "similar"):
        raise HTTPException(400, "Unknown playback mode")
    _mode = req.mode
    return {"mode": _mode}

@app.post("/api/player/queue")
def queue_add(req: QueueRequest):
    for track_id in req.track_ids:
        _get_track(track_id)
        _queue.append(track_id)
    return {"queue": list(_queue)}

@app.delete("/api/player/queue/{index}")
def queue_remove(index: int):
    if index < 0 or index >= len(_queue):
        raise HTTPException(404, "Queue item not found")
    values = list(_queue)
    values.pop(index)
    _queue.clear()
    _queue.extend(values)
    return {"queue": list(_queue)}

@app.post("/api/player/equalizer")
def equalizer(req: EqRequest):
    global _eq
    _eq = req.model_dump()
    _get_player().set_eq(**_eq)
    try:
        import json
        _eq_path.write_text(json.dumps(_eq, indent=2), encoding="utf-8")
    except Exception:
        pass
    return {"equalizer": _eq}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.server:app", host="127.0.0.1", port=8765, log_level="warning")
