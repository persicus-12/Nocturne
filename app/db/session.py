from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import sessionmaker
from .models import Base

engine = create_engine("sqlite:///app_data.db", future=True)

@event.listens_for(engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA journal_mode=WAL;")
    cursor.execute("PRAGMA synchronous=NORMAL;")
    cursor.close()

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)

def init_db():
    Base.metadata.create_all(engine)
    # مهاجرت سبک برای ستون emb (اگر قبلاً DB ساخته شده باشد)
    with engine.connect() as conn:
        cols = [r[1] for r in conn.execute(text("PRAGMA table_info(tracks)")).fetchall()]
        if "emb" not in cols:
            conn.execute(text("ALTER TABLE tracks ADD COLUMN emb BLOB"))
        if "confidence" not in cols:
            conn.execute(text("ALTER TABLE tracks ADD COLUMN confidence FLOAT"))
        if "genre" not in cols:
            conn.execute(text("ALTER TABLE tracks ADD COLUMN genre VARCHAR"))
