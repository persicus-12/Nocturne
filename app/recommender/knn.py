# app/recommender/knn.py
import numpy as np
from sklearn.neighbors import NearestNeighbors

from ..db.session import SessionLocal
from ..db.models import Track

class Recommender:
    def __init__(self):
        self.nbrs = None
        self.ids = []
        self.X = None

    def build(self):
        """
        امبدینگ همهٔ ترک‌هایی که emb دارند را لود می‌کند و مدل KNN می‌سازد.
        """
        sess = SessionLocal()
        try:
            tracks = sess.query(Track).filter(Track.emb != None).all()
            self.ids = []
            embs = []
            for t in tracks:
                if t.emb is None:
                    continue
                emb = np.frombuffer(t.emb, dtype=np.float32)
                if emb.size == 0:
                    continue
                self.ids.append(t.id)
                embs.append(emb)
            if not embs:
                self.X = None
                self.nbrs = None
                return
            self.X = np.stack(embs)
            # KNN بر اساس فاصله کسینوسی
            self.nbrs = NearestNeighbors(
                metric="cosine",
                n_neighbors=min(10, len(self.ids))
            )
            self.nbrs.fit(self.X)
        finally:
            sess.close()

    def similar_by_track_id(self, track_id: int, top_k: int = 5):
        """
        برمی‌گرداند لیست آهنگ‌های مشابه:
        [{id, path, title, artist, genre, distance}, ...]
        """
        if self.nbrs is None or self.X is None or not self.ids:
            self.build()
        if self.nbrs is None:
            return []

        # پیدا کردن اندیس track_id در self.ids
        try:
            idx = self.ids.index(track_id)
        except ValueError:
            return []

        q = self.X[idx:idx+1]  # shape [1, dim]
        dists, idxs = self.nbrs.kneighbors(q, n_neighbors=min(top_k+1, len(self.ids)))

        sess = SessionLocal()
        results = []
        try:
            for dist, i in zip(dists[0], idxs[0]):
                cand_id = self.ids[i]
                if cand_id == track_id:
                    continue  # خود آهنگ را حذف کن
                t = sess.query(Track).filter(Track.id == cand_id).first()
                if not t:
                    continue
                results.append({
                    "id": t.id,
                    "path": t.path,
                    "title": t.title or "",
                    "artist": t.artist or "",
                    "genre": t.genre or "",
                    "distance": float(dist)
                })
                if len(results) >= top_k:
                    break
        finally:
            sess.close()
        return results
