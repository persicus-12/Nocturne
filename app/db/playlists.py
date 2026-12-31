# app/db/playlists.py
from typing import Optional, List
from .session import SessionLocal
from .models import Playlist, PlaylistTrack, Track

def get_or_create_playlist(name: str) -> Playlist:
    sess = SessionLocal()
    try:
        pl = sess.query(Playlist).filter(Playlist.name == name).first()
        if pl:
            return pl
        pl = Playlist(name=name)
        sess.add(pl)
        sess.commit()
        sess.refresh(pl)
        return pl
    finally:
        sess.close()

def list_playlists() -> list[Playlist]:
    sess = SessionLocal()
    try:
        return sess.query(Playlist).order_by(Playlist.created_at.asc()).all()
    finally:
        sess.close()

def add_track_to_playlist(playlist_id: int, track_id: int):
    sess = SessionLocal()
    try:
        # چک نکن دوتا نشه (UniqueConstraint خودش جلوگیری می‌کنه)
        last = (
            sess.query(PlaylistTrack)
            .filter(PlaylistTrack.playlist_id == playlist_id)
            .order_by(PlaylistTrack.order.desc())
            .first()
        )
        next_order = (last.order + 1) if last else 0
        pt = PlaylistTrack(playlist_id=playlist_id, track_id=track_id, order=next_order)
        sess.add(pt)
        try:
            sess.commit()
        except Exception:
            sess.rollback()  # احتمالاً رکورد تکراری بوده
    finally:
        sess.close()

def tracks_in_playlist(playlist_id: int) -> List[Track]:
    sess = SessionLocal()
    try:
        q = (
            sess.query(Track)
            .join(PlaylistTrack, PlaylistTrack.track_id == Track.id)
            .filter(PlaylistTrack.playlist_id == playlist_id)
            .order_by(PlaylistTrack.order.asc(), Track.id.asc())
        )
        return q.all()
    finally:
        sess.close()




def delete_playlist(playlist_id: int) -> int:
    """
    پلی‌لیست و رابطه‌هایش را پاک می‌کند.
    خروجی: تعداد Trackهای جداشده (برای اطلاعات).
    """
    sess = SessionLocal()
    try:
        pl = sess.query(Playlist).filter(Playlist.id == playlist_id).first()
        if not pl:
            return 0
        # اول روابط را حذف کنیم
        count = sess.query(PlaylistTrack).filter(PlaylistTrack.playlist_id == playlist_id).count()
        sess.query(PlaylistTrack).filter(PlaylistTrack.playlist_id == playlist_id).delete()
        sess.delete(pl)
        sess.commit()
        return count
    finally:
        sess.close()