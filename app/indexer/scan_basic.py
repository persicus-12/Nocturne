import os
from typing import Optional, Tuple
from mutagen import File as MutagenFile
from ..db.session import SessionLocal
from ..db.models import Track

AUDIO_EXT = {".mp3", ".wav", ".flac", ".ogg", ".m4a", ".aac", ".wma", ".aiff", ".alac"}

def _extract_meta(path: str) -> Tuple[str, Optional[str], Optional[float]]:
    """
    title, artist, duration_sec
    """
    try:
        m = MutagenFile(path, easy=True)
        if m is not None:
            title = (m.get("title", [None]) or [None])[0]
            artist = (m.get("artist", [None]) or [None])[0]
            # مدت‌زمان:
            dur = getattr(m.info, "length", None)
        else:
            title = None
            artist = None
            dur = None
    except Exception:
        title, artist, dur = None, None, None

    if not title:
        title = os.path.splitext(os.path.basename(path))[0]
    return title, artist, dur

def scan_folder_basic(folder: str) -> int:
    """
    تمام فایل‌های صوتی را وارد DB می‌کند (بدون AI).
    خروجی: تعداد رکوردهای جدید.
    """
    sess = SessionLocal()
    created = 0
    try:
        for root, _, files in os.walk(folder):
            for f in files:
                if os.path.splitext(f)[1].lower() in AUDIO_EXT:
                    p = os.path.join(root, f)
                    # آیا قبلاً هست؟
                    exists = sess.query(Track).filter(Track.path == p).first()
                    if exists:
                        continue
                    title, artist, dur = _extract_meta(p)
                    t = Track(path=p, title=title, artist=artist, duration=dur)
                    sess.add(t)
                    created += 1
        sess.commit()
        return created
    finally:
        sess.close()
