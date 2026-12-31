from sqlalchemy.orm import declarative_base
from sqlalchemy import Column, Integer, String, Float, DateTime, LargeBinary, UniqueConstraint,ForeignKey
from datetime import datetime

Base = declarative_base()

class Track(Base):
    __tablename__ = "tracks"
    id = Column(Integer, primary_key=True)
    path = Column(String, nullable=False)
    title = Column(String)
    artist = Column(String)
    duration = Column(Float)
    genre = Column(String)          # برچسب AI
    confidence = Column(Float)      # حداکثر احتمال
    emb = Column(LargeBinary)       # بردار امبدینگ (np.float32 bytes)
    created_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (UniqueConstraint("path", name="uq_track_path"),)




# ..................Playlist و PlaylistTrack........................

class Playlist(Base):
    __tablename__ = "playlists"
    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False, unique=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class PlaylistTrack(Base):
    __tablename__ = "playlist_tracks"
    id = Column(Integer, primary_key=True)
    playlist_id = Column(Integer, ForeignKey("playlists.id", ondelete="CASCADE"), nullable=False)
    track_id = Column(Integer, ForeignKey("tracks.id", ondelete="CASCADE"), nullable=False)
    order = Column(Integer, default=0)

    __table_args__ = (
        UniqueConstraint("playlist_id", "track_id", name="uq_playlist_track"),
    )