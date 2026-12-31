# from PySide6.QtCore import QThread, Signal
# import numpy as np
# from ..db.session import SessionLocal
# from ..db.models import Track
# from ..ai.model import GenreModel

# class AIAnalyzeWorker(QThread):
#     progress = Signal(int, int)   # (done, total)
#     finished_ok = Signal(int)     # count_ok
#     failed_one = Signal(str)      # path of failed item (اختیاری برای لاگ)
#     def __init__(self, track_ids: list[int], parent=None):
#         super().__init__(parent)
#         self.track_ids = track_ids

#     def run(self):
#         sess = SessionLocal()
#         ok = 0
#         try:
#             total = len(self.track_ids)
#             if total == 0:
#                 self.progress.emit(0, 0)
#                 self.finished_ok.emit(0)
#                 return
#             model = GenreModel()
#             for i, tid in enumerate(self.track_ids, start=1):
#                 try:
#                     t = sess.query(Track).filter(Track.id == tid).first()
#                     if not t:
#                         continue
#                     out = model.predict_and_embed(t.path)
#                     t.genre = out["label"]
#                     t.confidence = out["confidence"]
#                     t.emb = out["embedding"].tobytes()
#                     ok += 1
#                 except Exception as e:
#                     # ارسال مسیر برای نمایش در ترمینال/لاگ
#                     try:
#                         self.failed_one.emit(t.path if t else f"id={tid}")
#                     except:
#                         pass
#                 finally:
#                     self.progress.emit(i, total)
#             sess.commit()
#             self.finished_ok.emit(ok)
#         finally:
#             sess.close()



from PySide6.QtCore import QThread, Signal
import numpy as np
from ..db.session import SessionLocal
from ..db.models import Track
from ..ai.model import GenreModel
import traceback
import datetime
import os

def log_ai_error(exc: Exception, path: str = None):
    """
    خطای AI را با traceback کامل در یک فایل log ذخیره می‌کند
    تا روی سیستم‌هایی که در exe اجرا می‌شود بتوانیم مشکلات را تشخیص دهیم.
    """
    log_path = os.path.join(os.path.expanduser("~"), "ai_music_player_ai.log")
    with open(log_path, "a", encoding="utf-8") as f:
        f.write("\n=== AI ERROR === " + str(datetime.datetime.now()) + "\n")
        if path:
            f.write(f"File: {path}\n")
        traceback.print_exc(file=f)


class AIAnalyzeWorker(QThread):
    progress = Signal(int, int)     # (done, total)
    finished_ok = Signal(int)       # count_ok
    failed_one = Signal(str)        # path of failed item

    def __init__(self, track_ids: list[int], parent=None):
        super().__init__(parent)
        self.track_ids = track_ids

    def run(self):
        sess = SessionLocal()
        ok = 0

        try:
            total = len(self.track_ids)
            if total == 0:
                self.progress.emit(0, 0)
                self.finished_ok.emit(0)
                return

            # مدل فقط یک بار، ابتدای Thread لود می‌شود
            try:
                model = GenreModel()
            except Exception as e:
                log_ai_error(e, "MODEL INIT")
                self.finished_ok.emit(0)
                return

            for i, tid in enumerate(self.track_ids, start=1):
                try:
                    t = sess.query(Track).filter(Track.id == tid).first()
                    if not t:
                        continue

                    out = model.predict_and_embed(t.path)

                    t.genre = out["label"]
                    t.confidence = out["confidence"]
                    t.emb = out["embedding"].tobytes()

                    ok += 1

                except Exception as e:
                    # گزارش مسیر آهنگ
                    bad_path = t.path if t else f"id={tid}"

                    # چاپ پیام به UI اگر خواستی
                    try:
                        self.failed_one.emit(bad_path)
                    except:
                        pass

                    # ذخیره در لاگ با traceback کامل
                    log_ai_error(e, bad_path)

                finally:
                    self.progress.emit(i, total)

            sess.commit()
            self.finished_ok.emit(ok)

        finally:
            sess.close()
