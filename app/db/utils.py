from .session import SessionLocal
from .models import Track

def clear_library() -> int:
    """حذف همه‌ی رکوردهای tracks. خروجی: تعداد رکورد حذف‌شده."""
    sess = SessionLocal()
    try:
        count = sess.query(Track).count()
        sess.query(Track).delete()
        sess.commit()
        return count
    finally:
        sess.close()

def delete_tracks_by_ids(ids: list[int]) -> int:
    """حذف تعدادی رکورد خاص (حذف از DB، نه فایل)."""
    if not ids:
        return 0
    sess = SessionLocal()
    try:
        q = sess.query(Track).filter(Track.id.in_(ids))
        count = q.count()
        q.delete(synchronize_session=False)
        sess.commit()
        return count
    finally:
        sess.close()
