import os
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QListWidget, QSlider, QLabel, QMenuBar, QMenu, QFileDialog, QMessageBox
    ,QComboBox,QInputDialog,QStackedWidget
)
from PySide6.QtCore import Qt, Signal, QObject
from PySide6.QtCore import QPropertyAnimation, QEasingCurve

from ..i18n.service import I18n
from PySide6.QtWidgets import QFrame

from ..db.utils import clear_library


# ..........................ui imports......................
from ..db.session import init_db, SessionLocal
from ..db.models import Track
from ..indexer.scan_basic import scan_folder_basic


from PySide6.QtWidgets import QToolButton
from PySide6.QtGui import QFont

# ..........................models imports......................

from PySide6.QtWidgets import QProgressDialog
from ..indexer.analyze_ai import AIAnalyzeWorker


# ..........................KNN recommender......................

from ..recommender.knn import Recommender


# .......................... Player ......................
from PySide6.QtCore import Qt, Signal, QObject, QTimer
# ...
from ..player.player import Player
from ..recommender.knn import Recommender

# .......................... Playlists ......................
from ..db.playlists import list_playlists, get_or_create_playlist, add_track_to_playlist, tracks_in_playlist, delete_playlist
from ..db.models import Track, Playlist

# .......................... مرتب‌سازی......................
import shutil

# .......................... shuffel , similar , Noraml......................
from collections import deque

from enum import Enum

# .......................... showing tree ......................

from PySide6.QtWidgets import QTreeWidget, QTreeWidgetItem, QSplitter


# .......................... Spectrum ......................
import numpy as np
import librosa

from PySide6.QtGui import QPainter, QColor
from PySide6.QtCore import QRectF
from PySide6.QtCore import Qt, Signal, QObject
#.......................... EQ ......................
from PySide6.QtWidgets import QDialog
import json
import os



class TranslatorBus(QObject):
    language_changed = Signal(str)


class PlaybackMode(Enum):
    NORMAL = 1
    SHUFFLE = 2
    SIMILAR = 3

#.......................... EQ ......................

class EqDialog(QDialog):
    def __init__(self, parent, i18n: I18n, bass: int, mid: int, treble: int, on_change, on_save=None):
        super().__init__(parent)
        self.setModal(False)
        self.setObjectName("EqualizerDialog")
        self.i18n = i18n
        self.on_change = on_change
        self.on_save = on_save

        self.setWindowTitle(self.i18n.t("eq.title"))

        layout = QVBoxLayout(self)

        # Bass row
        row_bass = QHBoxLayout()
        self.lbl_bass = QLabel(self)
        self.slider_bass = QSlider(Qt.Horizontal, self)
        self.slider_bass.setRange(0, 100)
        self.slider_bass.setValue(bass)
        self.lbl_bass_val = QLabel(self)  # نمایش درصد
        row_bass.addWidget(self.lbl_bass)
        row_bass.addWidget(self.slider_bass, 1)
        row_bass.addWidget(self.lbl_bass_val)
        layout.addLayout(row_bass)

        # Mid row
        row_mid = QHBoxLayout()
        self.lbl_mid = QLabel(self)
        self.slider_mid = QSlider(Qt.Horizontal, self)
        self.slider_mid.setRange(0, 100)
        self.slider_mid.setValue(mid)
        self.lbl_mid_val = QLabel(self)
        row_mid.addWidget(self.lbl_mid)
        row_mid.addWidget(self.slider_mid, 1)
        row_mid.addWidget(self.lbl_mid_val)
        layout.addLayout(row_mid)

        # Treble row
        row_treble = QHBoxLayout()
        self.lbl_treble = QLabel(self)
        self.slider_treble = QSlider(Qt.Horizontal, self)
        self.slider_treble.setRange(0, 100)
        self.slider_treble.setValue(treble)
        self.lbl_treble_val = QLabel(self)
        row_treble.addWidget(self.lbl_treble)
        row_treble.addWidget(self.slider_treble, 1)
        row_treble.addWidget(self.lbl_treble_val)
        layout.addLayout(row_treble)


        # Reset button
        self.btn_reset = QPushButton(self)
        self.btn_save = QPushButton(self)

        layout.addWidget(self.btn_reset)
        layout.addWidget(self.btn_save)

        # سیگنال‌ها
        self.slider_bass.valueChanged.connect(self._emit_change)
        self.slider_mid.valueChanged.connect(self._emit_change)
        self.slider_treble.valueChanged.connect(self._emit_change)
        self.btn_reset.clicked.connect(self._on_reset)
        self.btn_save.clicked.connect(self._on_save_clicked)


        self._update_values_labels()
        self._retranslate()

    def _retranslate(self):
        t = self.i18n.t
        self.lbl_bass.setText(t("eq.bass"))
        self.lbl_mid.setText(t("eq.mid"))
        self.lbl_treble.setText(t("eq.treble"))
        self.btn_reset.setText(t("eq.reset"))
        self.setWindowTitle(t("eq.title"))
        self.btn_save.setText(t("eq.save"))


    def _emit_change(self):
        # اول مقدارها را روی لیبل درصدی آپدیت کن
        self._update_values_labels()

        # بعد تغییر را به MainWindow بده
        if self.on_change:
            self.on_change(
                self.slider_bass.value(),
                self.slider_mid.value(),
                self.slider_treble.value(),
            )


    def _on_reset(self):
        self.slider_bass.setValue(50)
        self.slider_mid.setValue(50)
        self.slider_treble.setValue(50)


    def _update_values_labels(self):
        self.lbl_bass_val.setText(f"{self.slider_bass.value()}%")
        self.lbl_mid_val.setText(f"{self.slider_mid.value()}%")
        self.lbl_treble_val.setText(f"{self.slider_treble.value()}%")
        
    def _on_save_clicked(self):
        """دکمه‌ی ذخیره تنظیمات کلیک شد."""
        # اول مطمئن شو لیبل‌ها و EQ در MainWindow آپدیت هستند
        self._update_values_labels()
        if self.on_save:
            self.on_save(
                self.slider_bass.value(),
                self.slider_mid.value(),
                self.slider_treble.value(),
            )


#.......................... Spectrum ......................

class SpectrumWidget(QWidget):
    def __init__(self, parent=None, bars: int = 32):
        super().__init__(parent)
        self.bars = bars
        self.values = np.zeros(self.bars, dtype=float)
        self.setMinimumHeight(40)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAutoFillBackground(False)

    def set_values(self, values):
        if values:
            arr = np.asarray(values, dtype=float)
            if arr.size != self.bars:
                x = np.linspace(0, 1, arr.size)
                x2 = np.linspace(0, 1, self.bars)
                arr = np.interp(x2, x, arr)
            arr = np.clip(arr, 0.0, 1.0)
        else:
            arr = np.zeros(self.bars)

        new = self.values.copy()
        rising = arr > self.values        # جایی که بار باید بالا برود
        falling = arr <= self.values      # جایی که بار باید بیاید پایین

        # بالا رفتن سریع‌تر
        new[rising]  = 0.4 * self.values[rising]  + 0.6 * arr[rising]
        # پایین آمدن نرم‌تر
        new[falling] = 0.9 * self.values[falling] + 0.1 * arr[falling]

        self.values = new
        self.update()

    def _color_for_bar(self, index: int) -> QColor:
        """A restrained teal-to-violet spectrum matching the app identity."""
        t = index / max(1, self.bars - 1)
        start = (54, 220, 180)
        end = (137, 112, 255)
        return QColor(*(int(a + (b - a) * t) for a, b in zip(start, end)))

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        w = self.width()
        h = self.height()

        bar_w = w / (self.bars * 1.8)
        gap = bar_w * 0.5
        x = gap

        for i, v in enumerate(self.values):
            bar_h = h * v
            y = h - bar_h

            color = self._color_for_bar(i)
            if v >= 0.72:
                color = color.lighter(112)

            rect = QRectF(x, y, bar_w, bar_h)

            # -------------------------------
            # 🔥 NEON GLOW BEHIND THE BAR
            # -------------------------------
            glow = QColor(color.red(), color.green(), color.blue(), 120)
            painter.setBrush(glow)
            painter.setPen(Qt.NoPen)
            painter.drawRoundedRect(rect.adjusted(-3, -3, 3, 3), 7, 7)

            # -------------------------------
            # 🎚 MAIN BAR ON TOP
            # -------------------------------
            painter.setBrush(color)
            painter.drawRoundedRect(rect, 4, 4)

            x += bar_w + gap




class SimpleAudioVisualizer:
    """
    اسپکتروم را از روی فایل صوتی (librosa) یکبار حساب کرده و cache می‌کند.
    cache[path] = (duration_ms, spec_norm)  که spec_norm شکل (bars, frames) دارد.
    """

    def __init__(self, bars: int = 32):
        self.bars = bars
        self.cache: dict[str, tuple[float, np.ndarray] | None] = {}

    def _build_for_path(self, path: str):
        if path in self.cache:
            return

        try:
            y, sr = librosa.load(path, sr=None, mono=True)
            duration_ms = (len(y) / sr) * 1000.0

            S = librosa.feature.melspectrogram(
                y=y,
                sr=sr,
                n_mels=self.bars,
                n_fft=2048,
                hop_length=512,
                power=2.0,
            )
            S_db = librosa.power_to_db(S, ref=np.max)
            # نرمال به ۰..۱
            mn = S_db.min()
            mx = S_db.max()
            if mx - mn < 1e-6:
                spec_norm = np.zeros_like(S_db)
            else:
                spec_norm = (S_db - mn) / (mx - mn)

            self.cache[path] = (duration_ms, spec_norm)
        except Exception as e:
            print("Visualizer build failed:", e)
            self.cache[path] = None

    def get_bars_for(self, path: str, pos_ms: int):
        """
        برای زمان فعلی، یک لیست طول bars از مقادیر ۰..۱ برمی‌گرداند.
        اگر آماده نبود → None
        """
        if not path:
            return None

        self._build_for_path(path)
        data = self.cache.get(path)
        if not data:
            return None

        duration_ms, spec = data
        if duration_ms <= 0 or spec is None or spec.size == 0:
            return None

        frames = spec.shape[1]
        ratio = max(0.0, min(pos_ms / duration_ms, 1.0))
        idx = int(ratio * (frames - 1))
        idx = max(0, min(idx, frames - 1))

        # spec: (bars, frames) → ستون idx
        return spec[:, idx].tolist()

    def preload(self, path: str):
        """اگر می‌خواهی قبل از شروع پخش، آماده شود."""
        self._build_for_path(path)

#.......................... MainWindow ......................

class MainWindow(QMainWindow):
    def __init__(self, i18n: I18n, bus: TranslatorBus):
        super().__init__()

        self.i18n = i18n
        self.bus = bus
        self.bus.language_changed.connect(self.on_language_changed)

        init_db()
        self.sess = SessionLocal()

        self.current_playlist_id: int | None = None
        self.folder_filter: str | None = None

        self.player = Player()
        self.recommender = Recommender()
        self.recommender.build()

        # EQ
        self.eq_bass = 50
        self.eq_mid = 50
        self.eq_treble = 50
        self._eq_config_path = os.path.join(os.path.expanduser("~"), ".ai_music_player_eq.json")

        self.eq_dialog = None

        # تلاش برای لود تنظیمات قبلی
        self.load_eq_settings()




        self.playback_mode = PlaybackMode.NORMAL
        self.play_history = deque(maxlen=10)
        self.last_played_track_id: int | None = None


        self.upcoming_queue = deque()  # صف آهنگ‌های بعدی (ID ترک‌ها)
        self.visualizer = SimpleAudioVisualizer(bars=32)#spectrum


        self._seeking = False
        self.timer = QTimer(self)
        self.timer.setInterval(30)
        self.timer.timeout.connect(self.update_playback_ui)

        self.setMinimumSize(820, 620)
        self._build_menu()
        self._build_ui()
        self._retranslate_all()
        self.apply_dark_theme()


    # ---------------- MENU BAR ----------------
    def _build_menu(self):
        self.menubar = QMenuBar(self)
        self.setMenuBar(self.menubar)

        self.menu_file = QMenu(self)
        self.menu_view = QMenu(self)
        self.menu_lang = QMenu(self)
        self.menu_library = QMenu(self)
        self.menu_playlists = QMenu(self)

        self.menubar.addMenu(self.menu_file)
        self.menubar.addMenu(self.menu_view)
        self.menubar.addMenu(self.menu_library)
        self.menubar.addMenu(self.menu_playlists)

        self.menu_view.addMenu(self.menu_lang)

        # File
        self.action_open = self.menu_file.addAction("…")
        self.action_open_replace = self.menu_file.addAction("…")
        self.menu_file.addSeparator()
        self.action_exit = self.menu_file.addAction("…")

        # View / Language
        self.action_lang_fa = self.menu_lang.addAction("FA")
        self.action_lang_en = self.menu_lang.addAction("EN")

        # Library
        self.action_clear_lib = self.menu_library.addAction("…")
        self.action_organize_genre = self.menu_library.addAction("…")

        # Playlists
        self.action_pl_new = self.menu_playlists.addAction("…")
        self.action_pl_add = self.menu_playlists.addAction("…")
        self.action_pl_add_suggestions = self.menu_playlists.addAction("…")
        self.action_pl_delete = self.menu_playlists.addAction("…")
        self.action_pl_export = self.menu_playlists.addAction("…")

        # Signals
        self.action_open.triggered.connect(self.on_open_folder)
        self.action_open_replace.triggered.connect(self.on_open_folder_replace)
        self.action_exit.triggered.connect(self.close)

        self.action_lang_fa.triggered.connect(lambda: self.bus.language_changed.emit("fa"))
        self.action_lang_en.triggered.connect(lambda: self.bus.language_changed.emit("en"))

        self.action_clear_lib.triggered.connect(self.on_clear_library)
        self.action_organize_genre.triggered.connect(self.on_organize_by_genre)

        self.action_pl_new.triggered.connect(self.on_new_playlist)
        self.action_pl_add.triggered.connect(self.on_add_to_playlist)
        self.action_pl_add_suggestions.triggered.connect(self.on_add_suggestions_to_playlist)
        self.action_pl_delete.triggered.connect(self.on_delete_playlist)
        self.action_pl_export.triggered.connect(self.on_export_playlist)

    # ---------------- CENTRAL UI ----------------
    # ---------------- CENTRAL UI ----------------
    def _build_ui(self):
        central = QWidget(self)
        self.setCentralWidget(central)

        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ---- Sidebar ----
        self.sidebar = QFrame(self)
        self.sidebar.setObjectName("Sidebar")
        self.sidebar.setMinimumWidth(64)
        self.sidebar.setMaximumWidth(224)
        self.sidebar.setFixedWidth(196)

        sb_layout = QVBoxLayout(self.sidebar)
        sb_layout.setContentsMargins(16, 20, 14, 18)
        sb_layout.setSpacing(10)

        self.btn_hamburger = QToolButton(self.sidebar)
        self.btn_hamburger.setObjectName("SidebarButton")
        self.btn_hamburger.setText("≡")
        hamb_font = QFont()
        hamb_font.setPointSize(20)
        self.btn_hamburger.setFont(hamb_font)

        self.btn_hamburger.setFixedSize(38, 38)
        self.btn_hamburger.setToolButtonStyle(Qt.ToolButtonTextOnly)

        self.btn_hamburger.setFixedWidth(38)
        f = self.btn_hamburger.font()
        f.setPointSize(14)
        self.btn_hamburger.setFont(f)

        sb_layout.addWidget(self.btn_hamburger, 0, Qt.AlignLeft)
        sb_layout.addSpacing(5)

        self.btn_nav_home = QPushButton(self.sidebar)
        self.btn_nav_library = QPushButton(self.sidebar)
        self.btn_nav_playlists = QPushButton(self.sidebar)
        self.btn_nav_analyze = QPushButton(self.sidebar)
        self.btn_nav_open_folder = QPushButton(self.sidebar)
        self.btn_nav_eq = QPushButton(self.sidebar)

        for b in (
            self.btn_nav_home,
            self.btn_nav_library,
            self.btn_nav_playlists,
            self.btn_nav_analyze,
            self.btn_nav_open_folder,
            self.btn_nav_home,
            self.btn_nav_library,
            self.btn_nav_playlists,
            self.btn_nav_analyze,
            self.btn_nav_open_folder,
            self.btn_nav_eq,
        ):
            b.setFlat(True)
            b.setCheckable(False)
            b.setStyleSheet("text-align: left; padding: 6px 10px;")

        sb_layout.addWidget(self.btn_nav_home)
        sb_layout.addWidget(self.btn_nav_library)
        sb_layout.addWidget(self.btn_nav_playlists)
        sb_layout.addWidget(self.btn_nav_analyze)
        sb_layout.addWidget(self.btn_nav_open_folder)
        sb_layout.addWidget(self.btn_nav_eq)

        sb_layout.addStretch(1)

        self.sidebar.setStyleSheet("""
            #Sidebar {
                background-color: #202020;
                color: #f0f0f0;
            }
            #Sidebar QPushButton {
                color: #f0f0f0;
                border: none;
            }
            #Sidebar QPushButton:hover {
                background-color: #232323;
            }
        """)

        root.addWidget(self.sidebar)

        # ---- Main panel ----
        self.main_panel = QWidget(self)
        layout = QVBoxLayout(self.main_panel)
        layout.setContentsMargins(26, 22, 26, 20)
        layout.setSpacing(14)

        # --- Home header: last played + quick playlists ---
        home_row = QHBoxLayout()

        self.lbl_home_title = QLabel(self.main_panel)
        self.lbl_home_title.setObjectName("TitleLabel")

        self.lbl_home_last = QLabel(self.main_panel)
        self.lbl_home_last.setText("—")

        self.combo_home_playlists = QComboBox(self.main_panel)
        self.btn_home_open_playlist = QPushButton(self.main_panel)

        home_row.addWidget(self.lbl_home_title)
        home_row.addSpacing(12)
        home_row.addWidget(self.lbl_home_last, 1)
        home_row.addWidget(self.combo_home_playlists)
        home_row.addWidget(self.btn_home_open_playlist)

        layout.addLayout(home_row)

        # Row: Analyze / Prev / Play / Pause / Next (with icons)
        row = QHBoxLayout()

        self.btn_analyze = QToolButton(self.main_panel)
        self.btn_prev = QToolButton(self.main_panel)
        self.btn_play = QToolButton(self.main_panel)
        self.btn_pause = QToolButton(self.main_panel)
        self.btn_next = QToolButton(self.main_panel)

        # آیکون‌ها (یونیکد)
        self.btn_analyze.setText("✨")
        self.btn_prev.setText("⏮")
        self.btn_play.setText("▶️")
        self.btn_pause.setText("⏯️")
        self.btn_next.setText("⏭")
        big_font = QFont()
        big_font.setPointSize(18)

        for b in (self.btn_analyze, self.btn_prev, self.btn_play, self.btn_pause, self.btn_next):
            b.setToolButtonStyle(Qt.ToolButtonTextOnly)
            b.setFont(big_font)
            b.setFixedSize(48, 46)
        self.btn_play.setObjectName("PrimaryPlayButton")
        self.btn_analyze.setObjectName("AccentToolButton")

        row.addWidget(self.btn_analyze)
        row.addWidget(self.btn_prev)
        row.addWidget(self.btn_play)
        row.addWidget(self.btn_pause)
        row.addWidget(self.btn_next)
        row.addStretch(1)

        layout.addLayout(row)

        # Playback mode buttons
        mode_row = QHBoxLayout()
        self.btn_mode_normal = QPushButton("Normal🎼", self.main_panel)
        self.btn_mode_shuffle = QPushButton("Shuffle🔀", self.main_panel)
        self.btn_mode_similar = QPushButton("Similar🤖", self.main_panel)
        for b in (self.btn_mode_normal, self.btn_mode_shuffle, self.btn_mode_similar):
            b.setCheckable(True)
            b.setFlat(True)
        mode_row.addWidget(self.btn_mode_normal)
        mode_row.addWidget(self.btn_mode_shuffle)
        mode_row.addWidget(self.btn_mode_similar)
        layout.addLayout(mode_row)

        # Hidden playlist controls (برای منطق داخلی)
        pl_row = QHBoxLayout()
        self.lbl_playlist = QLabel(self.main_panel)
        self.combo_playlist = QComboBox(self.main_panel)
        self.btn_playlist_new = QPushButton(self.main_panel)
        self.btn_playlist_add = QPushButton(self.main_panel)
        self.btn_playlist_delete = QPushButton(self.main_panel)
        self.btn_playlist_add_suggestions = QPushButton(self.main_panel)
        pl_row.addWidget(self.lbl_playlist)
        pl_row.addWidget(self.combo_playlist, 1)
        pl_row.addWidget(self.btn_playlist_new)
        pl_row.addWidget(self.btn_playlist_add)
        pl_row.addWidget(self.btn_playlist_delete)
        pl_row.addWidget(self.btn_playlist_add_suggestions)
        layout.addLayout(pl_row)
        for w in (
            self.lbl_playlist, self.combo_playlist,
            self.btn_playlist_new, self.btn_playlist_add,
            self.btn_playlist_delete, self.btn_playlist_add_suggestions
        ):
            w.hide()

        # Now playing
        now_row = QHBoxLayout()
        self.lbl_now_playing_title = QLabel(self.main_panel)
        self.lbl_now_playing_title.setObjectName("EyebrowLabel")
        self.lbl_now_playing_value = QLabel("—", self.main_panel)
        self.lbl_now_playing_value.setObjectName("NowPlayingLabel")
        self.spectrum = SpectrumWidget(self.main_panel, bars=32)
        self.spectrum.setObjectName("Spectrum")

        now_row.addWidget(self.lbl_now_playing_title)
        now_row.addWidget(self.lbl_now_playing_value, 1)
        now_row.addWidget(self.spectrum, 1)  # فضای بیشتری به اسپکتروم بده

        layout.addLayout(now_row)

        # Time + volume row
        time_row = QHBoxLayout()

        self.lbl_time_title = QLabel(self.main_panel)
        self.lbl_time_value = QLabel("00:00 / 00:00", self.main_panel)

        self.slider_seek = QSlider(Qt.Horizontal, self.main_panel)
        self.slider_seek.setRange(0, 1000)

        self.lbl_volume = QLabel(self.main_panel)
        self.slider_volume = QSlider(Qt.Horizontal, self.main_panel)
        self.slider_volume.setRange(0, 100)
        self.slider_volume.setValue(70)

        time_row.addWidget(self.lbl_time_title)
        time_row.addWidget(self.lbl_time_value)

        # نوار زمان — سهم 3 واحد
        time_row.addWidget(self.slider_seek, 3)

        # نوار صدا — سهم 1 واحد
        time_row.addWidget(self.lbl_volume)
        time_row.addWidget(self.slider_volume, 1)

        layout.addLayout(time_row)

        # Splitter: folder tree + tracks/suggestions/queue
        splitter = QSplitter(Qt.Horizontal, self.main_panel)

        # Left: folders
        folder_panel = QWidget(self.main_panel)
        folder_layout = QVBoxLayout(folder_panel)
        folder_layout.setContentsMargins(0, 0, 5, 0)
        folder_layout.setSpacing(4)

        self.lbl_folders = QLabel(folder_panel)
        self.tree_folders = QTreeWidget(folder_panel)
        self.tree_folders.setHeaderHidden(True)

        folder_layout.addWidget(self.lbl_folders)
        folder_layout.addWidget(self.tree_folders)

        # Right: tracks + suggestions + queue (with vertical splitter)
        tracks_panel = QWidget(self.main_panel)
        tracks_layout = QVBoxLayout(tracks_panel)
        tracks_layout.setContentsMargins(5, 0, 0, 0)
        tracks_layout.setSpacing(3)

        # ----- Vertical splitter for the three sections -----
        v_splitter = QSplitter(Qt.Vertical, tracks_panel)

        # ----- Section 1: Tracks -----
        tracks_section = QWidget(tracks_panel)
        tracks_section_layout = QVBoxLayout(tracks_section)
        tracks_section_layout.setContentsMargins(0, 0, 0, 0)
        tracks_section_layout.setSpacing(3)

        self.lbl_tracks = QLabel(tracks_section)
        self.list_tracks = QListWidget(tracks_section)

        tracks_section_layout.addWidget(self.lbl_tracks)
        tracks_section_layout.addWidget(self.list_tracks)

        # ----- Section 2: AI Suggestions -----
        suggest_section = QWidget(tracks_panel)
        suggest_layout = QVBoxLayout(suggest_section)
        suggest_layout.setContentsMargins(0, 0, 0, 0)
        suggest_layout.setSpacing(3)

        self.lbl_suggestions = QLabel(suggest_section)
        self.list_suggestions = QListWidget(suggest_section)

        suggest_layout.addWidget(self.lbl_suggestions)
        suggest_layout.addWidget(self.list_suggestions)

        # ----- Section 3: Play Queue -----
        queue_section = QWidget(tracks_panel)
        queue_layout = QVBoxLayout(queue_section)
        queue_layout.setContentsMargins(0, 0, 0, 0)
        queue_layout.setSpacing(3)

        # کنترل صف (دکمه اضافه کردن)
        queue_ctrl_row = QHBoxLayout()
        self.btn_add_to_queue = QPushButton(queue_section)
        queue_ctrl_row.addWidget(self.btn_add_to_queue)
        queue_ctrl_row.addStretch(1)

        self.lbl_queue = QLabel(queue_section)
        self.list_queue = QListWidget(queue_section)

        queue_layout.addLayout(queue_ctrl_row)
        queue_layout.addWidget(self.lbl_queue)
        queue_layout.addWidget(self.list_queue)

        # Add sections to vertical splitter
        v_splitter.addWidget(tracks_section)
        v_splitter.addWidget(suggest_section)
        v_splitter.addWidget(queue_section)

        # Stretch: tracks biggest → suggestions → queue
        v_splitter.setStretchFactor(0, 3)
        v_splitter.setStretchFactor(1, 2)
        v_splitter.setStretchFactor(2, 2)
        v_splitter.setSizes([420, 230, 180])

        tracks_layout.addWidget(v_splitter)

        # Add panels to main splitter
        splitter.addWidget(folder_panel)
        splitter.addWidget(tracks_panel)
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 3)
        splitter.setSizes([250, 850])

        layout.addWidget(splitter)

        root.addWidget(self.main_panel, 1)

        # Signals
        self.btn_play.clicked.connect(self.on_play_clicked)
        self.btn_pause.clicked.connect(self.on_pause_clicked)
        self.btn_analyze.clicked.connect(self.on_analyze_ai)
        self.slider_volume.valueChanged.connect(self.on_volume_changed)

        self.btn_next.clicked.connect(self.on_next_clicked)
        self.btn_prev.clicked.connect(self.on_prev_clicked)
        self.btn_add_to_queue.clicked.connect(self.on_add_to_queue_clicked)
        self.list_queue.itemDoubleClicked.connect(self.on_queue_item_double_clicked)

        self.btn_mode_normal.clicked.connect(lambda: self.set_playback_mode(PlaybackMode.NORMAL))
        self.btn_mode_shuffle.clicked.connect(lambda: self.set_playback_mode(PlaybackMode.SHUFFLE))
        self.btn_mode_similar.clicked.connect(lambda: self.set_playback_mode(PlaybackMode.SIMILAR))

        self.combo_playlist.currentIndexChanged.connect(self.on_playlist_changed)
        self.btn_playlist_new.clicked.connect(self.on_new_playlist)
        self.btn_playlist_add.clicked.connect(self.on_add_to_playlist)
        self.btn_playlist_delete.clicked.connect(self.on_delete_playlist)
        self.btn_playlist_add_suggestions.clicked.connect(self.on_add_suggestions_to_playlist)

        self.list_tracks.itemSelectionChanged.connect(self.update_suggestions)
        self.list_tracks.itemDoubleClicked.connect(self.on_track_double_clicked)
        self.list_suggestions.itemDoubleClicked.connect(self.on_suggestion_double_clicked)

        self.slider_seek.sliderPressed.connect(self.on_seek_pressed)
        self.slider_seek.sliderReleased.connect(self.on_seek_released)
        self.slider_seek.sliderMoved.connect(self.on_seek_moved)

        self.tree_folders.itemClicked.connect(self.on_folder_item_clicked)

        self.btn_nav_home.clicked.connect(self.on_nav_home)
        self.btn_nav_library.clicked.connect(self.on_nav_library)
        self.btn_nav_playlists.clicked.connect(self.on_nav_playlists)
        self.btn_nav_analyze.clicked.connect(self.on_analyze_ai)
        self.btn_nav_open_folder.clicked.connect(self.on_open_folder)
        self.btn_hamburger.clicked.connect(self.on_toggle_sidebar)
        self.btn_nav_eq.clicked.connect(self.on_nav_eq)

        self.btn_home_open_playlist.clicked.connect(self.on_home_open_playlist)

        # init
        self.set_playback_mode(PlaybackMode.NORMAL)
        self.refresh_playlists()
        self.build_folder_tree()
        self.refresh_list()


    # ---------------- Theme UI ----------------
    def apply_dark_theme(self):
        """Apply the complete Nocturne visual system to every Qt surface."""
        self.setStyleSheet(r"""
            * { font-family: "Inter", "Segoe UI", "Noto Sans", sans-serif; }
            QMainWindow, QWidget { background: #0c1016; color: #e9edf4; font-size: 10pt; }
            QMenuBar { background: #101720; color: #aeb8c8; border: 0; padding: 7px 12px; }
            QMenuBar::item { padding: 8px 13px; border-radius: 7px; }
            QMenuBar::item:selected { background: #202c38; color: #ffffff; }
            QMenu { background: #18212c; color: #e9edf4; border: 1px solid #2a3948; padding: 7px; }
            QMenu::item { padding: 8px 26px; border-radius: 6px; }
            QMenu::item:selected { background: #24463f; color: #75e2c1; }
            #Sidebar { background: #101720; border-right: 1px solid #202b37; }
            #Sidebar QPushButton { text-align: left; padding: 12px 13px; color: #94a2b5; background: transparent; border: 1px solid transparent; border-radius: 10px; font-size: 10pt; }
            #Sidebar QPushButton:hover { background: #1b2732; color: #f3f6fb; }
            #Sidebar QPushButton:pressed { background: #24463f; color: #75e2c1; }
            #Sidebar QToolButton { background: #1b2732; color: #dce5ef; border: 1px solid #2a3948; border-radius: 10px; padding: 4px; }
            #Sidebar QToolButton:hover { background: #263745; border-color: #54c9a7; }
            QLabel#TitleLabel { color: #f4f7fb; font-size: 23pt; font-weight: 750; padding: 4px 0 8px 0; }
            QLabel#EyebrowLabel { color: #7f91a7; font-size: 9pt; font-weight: 700; letter-spacing: 1px; }
            QLabel#NowPlayingLabel { color: #f2f6fb; font-size: 13pt; font-weight: 650; }
            QLabel { color: #b7c2d0; }
            QFrame { border-color: #263341; }
            QListWidget, QTreeWidget { background: #121a24; alternate-background-color: #151f2a; border: 1px solid #263341; border-radius: 12px; padding: 8px; outline: 0; }
            QListWidget::item, QTreeWidget::item { min-height: 34px; padding: 7px 10px; border-radius: 7px; color: #c8d2df; border-bottom: 1px solid #1d2935; }
            QListWidget::item:hover, QTreeWidget::item:hover { background: #1b2a35; color: #ffffff; }
            QListWidget::item:selected, QTreeWidget::item:selected { background: #1d413a; color: #8be6c9; border: 1px solid #326c5e; }
            QPushButton, QToolButton { background: #1b2732; color: #dbe4ee; border: 1px solid #2b3a49; border-radius: 10px; padding: 9px 14px; min-height: 20px; font-weight: 600; }
            QPushButton:hover, QToolButton:hover { background: #263745; border-color: #3e8b78; color: #ffffff; }
            QPushButton:pressed, QToolButton:pressed { background: #21483f; border-color: #54c9a7; }
            QPushButton:disabled, QToolButton:disabled { color: #536171; background: #151d26; border-color: #202a35; }
            QPushButton:checked { background: #1e4039; color: #8be6c9; border: 1px solid #3c806e; }
            QPushButton:checked:hover { background: #285348; }
            QToolButton#PrimaryPlayButton { background: #5bd6b2; color: #081510; border: 0; border-radius: 23px; font-size: 18pt; font-weight: 800; }
            QToolButton#PrimaryPlayButton:hover { background: #80e7c8; }
            QToolButton#AccentToolButton { color: #75e2c1; border-color: #326c5e; }
            QComboBox { background: #151f2a; color: #e2e9f1; border: 1px solid #2b3a49; border-radius: 9px; padding: 8px 12px; min-height: 22px; }
            QComboBox:hover { border-color: #54c9a7; }
            QComboBox QAbstractItemView { background: #18232e; color: #e2e9f1; selection-background-color: #24463f; border: 1px solid #2b3a49; }
            QSlider::groove:horizontal { height: 5px; background: #2a3744; border-radius: 2px; }
            QSlider::sub-page:horizontal { background: #55cba8; border-radius: 2px; }
            QSlider::handle:horizontal { background: #d9fff2; border: 2px solid #55cba8; width: 13px; height: 13px; margin: -5px 0; border-radius: 7px; }
            QSlider::handle:horizontal:hover { background: #ffffff; border-color: #82e9ca; }
            QSplitter::handle { background: #1d2935; width: 5px; height: 5px; border-radius: 2px; }
            QSplitter::handle:hover { background: #4ab996; }
            QScrollBar:vertical { background: #111923; width: 10px; margin: 3px; border-radius: 5px; }
            QScrollBar::handle:vertical { background: #344555; min-height: 28px; border-radius: 5px; }
            QScrollBar::handle:vertical:hover { background: #4b9b84; }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
            QProgressDialog, QDialog { background: #111923; color: #e9edf4; }
            QMessageBox { background: #111923; }
            QHeaderView::section { background: #18232e; color: #aebdca; border: 0; padding: 8px; }
        """)


    # -------------- TRANSLATION --------------
    def _retranslate_all(self):
        t = self.i18n.t

        self.setWindowTitle(t("app.title"))

        self.menu_file.setTitle(t("menu.file"))
        self.action_open.setText(t("menu.open_folder"))
        self.action_open_replace.setText(t("action.open_folder_replace"))
        self.action_exit.setText(t("menu.exit"))

        self.menu_view.setTitle(t("menu.view"))
        self.menu_lang.setTitle(t("menu.language"))
        self.action_lang_fa.setText(t("lang.fa"))
        self.action_lang_en.setText(t("lang.en"))

        self.menu_library.setTitle(t("menu.library"))
        self.action_clear_lib.setText(t("action.clear_library"))
        self.action_organize_genre.setText(t("action.organize_by_genre"))

        self.menu_playlists.setTitle(t("label.playlist"))
        self.action_pl_new.setText(t("btn.playlist.new"))
        self.action_pl_add.setText(t("btn.playlist.add"))
        self.action_pl_add_suggestions.setText(t("btn.playlist.add_suggestions"))
        self.action_pl_delete.setText(t("btn.playlist.delete"))
        self.action_pl_export.setText(t("action.playlist.export"))

        self.btn_play.setToolTip(t("btn.play"))
        self.btn_pause.setToolTip(t("btn.pause"))
        self.btn_analyze.setToolTip(t("btn.analyze"))
        self.lbl_volume.setText(t("label.volume"))
        self.lbl_tracks.setText(t("label.tracks"))
        self.lbl_suggestions.setText(t("label.suggestions"))
        self.lbl_now_playing_title.setText(t("label.now_playing"))
        self.lbl_time_title.setText(t("label.time"))
        self.lbl_folders.setText(t("label.folders"))

        self.btn_nav_home.setText("⌂   " + t("nav.home"))
        self.btn_nav_library.setText("♫   " + t("nav.library"))
        self.btn_nav_playlists.setText("▤   " + t("nav.playlists"))
        self.btn_nav_analyze.setText("✧   " + t("nav.analyze"))
        self.btn_nav_open_folder.setText("▱   " + t("nav.open_folder"))


        self.btn_next.setToolTip(t("btn.next"))
        self.btn_prev.setToolTip(t("btn.previous"))
        self.lbl_queue.setText(t("label.queue"))
        self.btn_add_to_queue.setText(t("btn.add_to_queue"))


        self.btn_nav_eq.setText("◌   " + t("nav.eq"))

        self.lbl_home_title.setText(t("home.title"))
        self.btn_home_open_playlist.setText(t("home.open_playlist"))
        # پر کردن متن آخرین آهنگ:
        self.update_home_last_played()
        # و پر کردن کامبو:
        self.refresh_home_playlists()


        self.refresh_playlists()
        self.build_folder_tree()
        self.refresh_list()

    def on_language_changed(self, lang_code: str):
        self.i18n.switch(lang_code)
        self._retranslate_all()
        self.update_home_last_played()
        if self.eq_dialog is not None:
             self.eq_dialog._retranslate()

    # -------------- BASIC HELPERS --------------
    def closeEvent(self, e):
        try:
            self.sess.close()
        finally:
            super().closeEvent(e)

    def _format_time(self, ms: int) -> str:
        ms = max(0, ms)
        s = ms // 1000
        m = s // 60
        s = s % 60
        return f"{m:02d}:{s:02d}"

    def _current_track_record(self):
        item = self.list_tracks.currentItem()
        if not item:
            return None
        text = item.text()
        try:
            track_id = int(text.split("]")[0].strip()[1:])
        except Exception:
            return None
        return self.sess.query(Track).filter(Track.id == track_id).first()

    def _register_play(self, track_id: int):
        if track_id:
            self.play_history.append(track_id)
            self.last_played_track_id = track_id
            self.update_home_last_played()

    # -------------- MENU ACTIONS (LIBRARY) --------------
    def on_open_folder(self):
        t = self.i18n.t
        folder = QFileDialog.getExistingDirectory(self, t("menu.open_folder"))
        if not folder:
            return
        added = scan_folder_basic(folder)
        self.refresh_list()
        self.refresh_playlists()
        self.build_folder_tree()
        self.recommender.build()
        QMessageBox.information(
            self,
            t("msg.index.done.title"),
            f"{t('msg.index.done.body')} ({added} new)",
        )

    def on_open_folder_replace(self):
        t = self.i18n.t
        folder = QFileDialog.getExistingDirectory(self, t("menu.open_folder"))
        if not folder:
            return
        removed = clear_library()
        added = scan_folder_basic(folder)
        self.refresh_list()
        self.refresh_playlists()
        self.build_folder_tree()
        self.upcoming_queue.clear()
        self.refresh_queue_view()
        self.recommender.build()
        QMessageBox.information(
            self,
            t("msg.index.done.title"),
            f"{t('msg.clear.done')} (-{removed})\n"
            f"{t('msg.index.done.body')} (+{added})",
        )

    def on_clear_library(self):
        t = self.i18n.t
        ret = QMessageBox.question(
            self,
            t("msg.clear.confirm.title"),
            t("msg.clear.confirm.body"),
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if ret != QMessageBox.Yes:
            return
        removed = clear_library()
        self.refresh_list()
        self.refresh_playlists()
        self.build_folder_tree()
        self.upcoming_queue.clear()
        self.refresh_queue_view()
        QMessageBox.information(
            self,
            t("msg.clear.confirm.title"),
            f"{t('msg.clear.done')} (-{removed})",
        )

    # -------------- ORGANIZE BY GENRE --------------
    def on_organize_by_genre(self):
        t = self.i18n.t
        tracks = (
            self.sess.query(Track)
            .filter(Track.genre != None)   # noqa
            .filter(Track.genre != "")
            .all()
        )
        valid_tracks = [tr for tr in tracks if tr.path and os.path.exists(tr.path)]
        if not valid_tracks:
            QMessageBox.information(self, t("organize.confirm.title"), t("organize.no_tracks"))
            return

        QMessageBox.information(
            self,
            t("organize.confirm.title"),
            t("organize.confirm.body").format(count=len(valid_tracks)),
        )

        base_folder = QFileDialog.getExistingDirectory(self, t("organize.confirm.title"))
        if not base_folder:
            QMessageBox.information(self, t("organize.confirm.title"), t("organize.no_folder"))
            return

        ret = QMessageBox.question(
            self,
            t("organize.confirm.title"),
            t("organize.ask.move_or_copy"),
            QMessageBox.Yes | QMessageBox.No | QMessageBox.Cancel,
            QMessageBox.Yes,
        )
        if ret == QMessageBox.Cancel:
            return
        move_files = (ret == QMessageBox.Yes)

        from PySide6.QtWidgets import QProgressDialog
        prog = QProgressDialog(self)
        prog.setWindowTitle(t("organize.confirm.title"))
        prog.setLabelText(t("organize.progress"))
        prog.setCancelButtonText(t("progress.cancel"))
        prog.setRange(0, len(valid_tracks))
        prog.setValue(0)
        prog.show()

        moved = copied = failed = 0

        for i, tr in enumerate(valid_tracks, start=1):
            if prog.wasCanceled():
                break
            src = tr.path
            genre = tr.genre or "Unknown"
            safe_genre = "".join(c if c not in r'<>:"/\\|?*' else "_" for c in genre)
            dest_dir = os.path.join(base_folder, safe_genre)
            os.makedirs(dest_dir, exist_ok=True)

            base_name = os.path.basename(src)
            dest_path = os.path.join(dest_dir, base_name)
            if os.path.exists(dest_path):
                name, ext = os.path.splitext(base_name)
                k = 1
                while True:
                    candidate = f"{name} ({k}){ext}"
                    dest_path = os.path.join(dest_dir, candidate)
                    if not os.path.exists(dest_path):
                        break
                    k += 1
            try:
                if move_files:
                    shutil.move(src, dest_path)
                    tr.path = dest_path
                    moved += 1
                else:
                    shutil.copy2(src, dest_path)
                    copied += 1
            except Exception:
                failed += 1
            prog.setValue(i)

        if move_files:
            try:
                self.sess.commit()
            except Exception:
                self.sess.rollback()

        prog.close()
        self.build_folder_tree()
        self.refresh_list()
        QMessageBox.information(
            self,
            t("organize.result.title"),
            t("organize.result.body").format(moved=moved, copied=copied, failed=failed),
        )

    # -------------- REFRESH LIST & FOLDERS --------------
    def refresh_list(self):
        self.list_tracks.clear()

        if self.current_playlist_id is None:
            tracks = self.sess.query(Track).order_by(Track.id.desc()).all()
        else:
            tracks = tracks_in_playlist(self.current_playlist_id)

        if self.folder_filter:
            # هر دو مسیر را مطلق و نرمال می‌کنیم
            base = os.path.normpath(os.path.abspath(self.folder_filter))

            def in_folder(tr: Track) -> bool:
                if not tr.path:
                    return False
                p = os.path.normpath(os.path.abspath(tr.path))
                try:
                    common = os.path.commonpath([base, p])
                except ValueError:
                    # اگر روی درایو/ریشه‌ی متفاوتی باشند
                    return False
                return common == base

            tracks = [tr for tr in tracks if in_folder(tr)]


        for tr in tracks:
            if not tr.path:
                continue
            name = os.path.basename(tr.path)
            label = tr.genre if tr.genre else "—"
            self.list_tracks.addItem(f"[{tr.id}] {name}  —  {label}")

    def build_folder_tree(self):
        t = self.i18n.t
        self.tree_folders.clear()

        root_all = QTreeWidgetItem([t("folder.all")])
        root_all.setData(0, Qt.UserRole, None)
        self.tree_folders.addTopLevelItem(root_all)

        tracks = self.sess.query(Track).all()
        dir_set = set()

        # تمام فولدرهای واقعی (مطلق) که آهنگ داخلشان هست
        for tr in tracks:
            if not tr.path:
                continue
            if not os.path.exists(tr.path):
                continue
            d = os.path.dirname(os.path.abspath(tr.path))   # 👈 حتماً absolute
            dir_set.add(os.path.normpath(d))

        path_to_item: dict[str, QTreeWidgetItem] = {}

        for d in sorted(dir_set):
            norm = os.path.normpath(d)          # مثل: E:\music_genre_classifier\test for AI\more songs
            parts = norm.split(os.sep)          # ['E:', 'music_genre_classifier', 'test for AI', 'more songs']

            parent_item = root_all
            current_path = ""

            for i, part in enumerate(parts):
                if i == 0 and part.endswith(":"):
                    # درایو ویندوز: 'E:' → 'E:\'
                    current_path = part + os.sep
                elif i == 0:
                    current_path = part
                else:
                    current_path = os.path.join(current_path, part)

                # اگر این مسیر قبلاً نودش ساخته شده، دوباره نساز
                if current_path in path_to_item:
                    parent_item = path_to_item[current_path]
                    continue

                item = QTreeWidgetItem([part])
                # 👈 اینجا همیشه مسیر مطلق/ثابت ذخیره می‌کنیم
                item.setData(0, Qt.UserRole, current_path)
                parent_item.addChild(item)
                path_to_item[current_path] = item
                parent_item = item

        self.tree_folders.expandItem(root_all)


    def on_folder_item_clicked(self, item: QTreeWidgetItem, column: int):
        data = item.data(0, Qt.UserRole)
        if data is None:
            self.folder_filter = None
        else:
            self.folder_filter = data
        self.refresh_list()
        self.update_suggestions()

    # -------------- AI ANALYZE --------------
    def on_analyze_ai(self):
        t = self.i18n.t

        def run_once():
            todo = self.sess.query(Track).filter(Track.emb == None).all()  # noqa
            ids = [tr.id for tr in todo]
            if not ids:
                QMessageBox.information(
                    self,
                    t("msg.ai.done.title"),
                    t("msg.ai.done.body") + " 0",
                )
                return

            from PySide6.QtWidgets import QProgressDialog
            prog = QProgressDialog(self)
            prog.setWindowTitle(t("app.title"))
            prog.setLabelText(t("progress.analyzing"))
            prog.setCancelButtonText(t("progress.cancel"))
            prog.setRange(0, len(ids))
            prog.setValue(0)
            prog.show()

            self.btn_analyze.setEnabled(False)
            self.worker = AIAnalyzeWorker(ids, parent=self)

            def on_progress(done, total):
                prog.setValue(done)
                prog.setLabelText(f"{t('progress.analyzing')} ({done}/{total})")

            def on_finished(ok_count):
                prog.close()
                self.refresh_list()
                self.recommender.build()
                remaining = self.sess.query(Track).filter(Track.emb == None).count()  # noqa
                if remaining > 0:
                    run_once()
                else:
                    self.btn_analyze.setEnabled(True)
                    QMessageBox.information(
                        self,
                        t("msg.ai.done.title"),
                        f"{t('msg.ai.done.body')} {ok_count}",
                    )

            self.worker.progress.connect(on_progress)
            self.worker.finished_ok.connect(on_finished)
            self.worker.start()

        run_once()

    # -------------- PLAYER ----------------
    def on_play_clicked(self):
        tr = self._current_track_record()
        if not tr:
            return
        self._register_play(tr.id)

        if self.player.current_path != tr.path:
            self.visualizer.preload(tr.path)
            self.player.set_media(tr.path)
        self.player.play()
        self.player.set_volume(self.slider_volume.value())

        display_name = tr.title or os.path.basename(tr.path)
        self.lbl_now_playing_value.setText(display_name)

        if not self.timer.isActive():
            self.timer.start()

    def on_pause_clicked(self):
        self.player.pause()

    def on_volume_changed(self, value: int):
        self.player.set_volume(value)

    def update_playback_ui(self):
        length = self.player.get_length_ms()
        if length <= 0:
            self.lbl_time_value.setText("00:00 / 00:00")
            self.spectrum.set_values([])
            return

        pos = self.player.get_time_ms()
        self.lbl_time_value.setText(
            f"{self._format_time(pos)} / {self._format_time(length)}"
        )

        if not self._seeking:
            self.slider_seek.setRange(0, max(1, length))
            self.slider_seek.setValue(max(0, min(pos, length)))

        # 👇 این بخش جدید
        tr = self._current_track_record()
        if tr and tr.path:
            bars = self.visualizer.get_bars_for(tr.path, pos)
            if bars is not None:
                self.spectrum.set_values(bars)
        else:
            self.spectrum.set_values([])

        if not self.player.is_playing() and pos >= length - 1000:
            self.play_next_track()


    def on_seek_pressed(self):
        self._seeking = True

    def on_seek_released(self):
        self._seeking = False
        self.on_seek_moved(self.slider_seek.value())

    def on_seek_moved(self, value: int):
        length = self.player.get_length_ms()
        if length <= 0:
            return
        value = max(0, min(value, length))
        self.player.set_time_ms(value)
        self.lbl_time_value.setText(
            f"{self._format_time(value)} / {self._format_time(length)}"
        )

    def _play_track_by_id(self, track_id: int):
        tr = self.sess.query(Track).filter(Track.id == track_id).first()
        if not tr:
            return

        self._register_play(track_id)

        for i in range(self.list_tracks.count()):
            it = self.list_tracks.item(i)
            try:
                tid = int(it.text().split("]")[0].strip()[1:])
            except Exception:
                continue
            if tid == track_id:
                self.list_tracks.setCurrentRow(i)
                break
       
        self.visualizer.preload(tr.path)  
        self.player.set_media(tr.path)
        self.player.play()
        self.player.set_volume(self.slider_volume.value())

        display_name = tr.title or os.path.basename(tr.path)
        self.lbl_now_playing_value.setText(display_name)

        if not self.timer.isActive():
            self.timer.start()

    # -------------- PLAYBACK MODE & NEXT TRACK --------------
    def set_playback_mode(self, mode: PlaybackMode):
        self.playback_mode = mode
        self.btn_mode_normal.setChecked(mode == PlaybackMode.NORMAL)
        self.btn_mode_shuffle.setChecked(mode == PlaybackMode.SHUFFLE)
        self.btn_mode_similar.setChecked(mode == PlaybackMode.SIMILAR)

    def _norm_genre(self, g: str | None) -> str:
        if not g:
            return ""
        g = g.lower().strip()
        mapping = {
            "rock_metal": "rock",
            "rock metal": "rock",
            "metal": "rock",
            "rock": "rock",
            "hiphop_rap": "rap",
            "hip hop": "rap",
            "hip-hop": "rap",
            "rap": "rap",
            "pop": "pop",
            "jazz": "jazz",
            "classical": "classical",
            "blues_country": "country",
            "country": "country",
            "latin_reggae": "latin",
            "latin": "latin",
            "reggae": "latin",
            "electronic": "electronic",
            "electro": "electronic",
        }
        return mapping.get(g, g)

    def _genre_similarity(self, g1: str, g2: str) -> float:
        g1 = self._norm_genre(g1)
        g2 = self._norm_genre(g2)
        if not g1 or not g2:
            return 0.2
        if g1 == g2:
            return 1.0

        related = {
            "rock": {"rock", "metal"},
            "rap": {"rap", "hip hop", "hip-hop"},
            "pop": {"pop", "electronic"},
            "electronic": {"electronic", "pop"},
            "jazz": {"jazz", "blues"},
            "country": {"country", "blues"},
            "latin": {"latin", "reggae"},
        }
        for group in related.values():
            if g1 in group and g2 in group:
                return 0.6
        return 0.2

    def play_next_track(self):
        # پایه: پلی‌لیست یا کل لایبرری
        if self.current_playlist_id is None:
            tracks = self.sess.query(Track).order_by(Track.id.asc()).all()
        else:
            tracks = tracks_in_playlist(self.current_playlist_id)
        if not tracks:
            return

        current = self._current_track_record()
        if not current:
            return

        # SHUFFLE
        if self.playback_mode == PlaybackMode.SHUFFLE:
            import random
            self._play_track_by_id(random.choice(tracks).id)
            return

        # SIMILAR
        if self.playback_mode == PlaybackMode.SIMILAR:
            sims = self.recommender.similar_by_track_id(current.id, top_k=50)
            allowed_ids = {t.id for t in tracks}
            recent_ids = set(self.play_history)
            current_genre = current.genre or ""

            candidates: list[tuple[int, float]] = []

            for s in sims:
                sid = s["id"]
                dist = s["distance"]
                cand_genre = s.get("genre")

                if dist > 0.45:
                    continue
                if sid not in allowed_ids:
                    continue
                if sid == current.id:
                    continue
                if sid in recent_ids:
                    continue

                genre_sim = self._genre_similarity(current_genre, cand_genre)
                dist_norm = min(dist / 0.5, 1.0)
                score = 0.7 * dist_norm + 0.3 * (1.0 - genre_sim)
                candidates.append((sid, score))

            if candidates:
                candidates.sort(key=lambda x: x[1])
                best_id, _ = candidates[0]
                self._play_track_by_id(best_id)
                return
            # اگر کاندید نبود، می‌افتیم روی NORMAL

        # NORMAL
        ids = [t.id for t in tracks]
        try:
            idx = ids.index(current.id)
            next_id = ids[idx + 1] if idx + 1 < len(ids) else ids[0]
        except ValueError:
            next_id = ids[0]
        self._play_track_by_id(next_id)

    # -------------- PLAYLISTS --------------
    def refresh_playlists(self):
        t = self.i18n.t
        self.combo_playlist.blockSignals(True)
        self.combo_playlist.clear()
        self.combo_playlist.addItem(t("playlist.all"), userData=None)
        pls = list_playlists()

        self.refresh_home_playlists()

        for pl in pls:
            self.combo_playlist.addItem(pl.name, userData=pl.id)
        if self.current_playlist_id is None:
            self.combo_playlist.setCurrentIndex(0)
        else:
            for i in range(1, self.combo_playlist.count()):
                if self.combo_playlist.itemData(i) == self.current_playlist_id:
                    self.combo_playlist.setCurrentIndex(i)
                    break
            else:
                self.current_playlist_id = None
                self.combo_playlist.setCurrentIndex(0)
        self.combo_playlist.blockSignals(False)

    def on_playlist_changed(self, index: int):
        pid = self.combo_playlist.itemData(index)
        self.current_playlist_id = pid
        self.refresh_list()

    def on_new_playlist(self):
        t = self.i18n.t
        name, ok = QInputDialog.getText(
            self,
            t("dialog.playlist.new.title"),
            t("dialog.playlist.new.label"),
        )
        if not ok or not name.strip():
            return
        pl = get_or_create_playlist(name.strip())
        self.current_playlist_id = pl.id
        self.refresh_playlists()
        self.refresh_list()

    def on_delete_playlist(self):
        t = self.i18n.t
        pls = list_playlists()
        if not pls:
            QMessageBox.information(self, t("app.title"), t("msg.playlist.none"))
            return
        names = [pl.name for pl in pls]
        default_index = 0
        if self.current_playlist_id is not None:
            for i, pl in enumerate(pls):
                if pl.id == self.current_playlist_id:
                    default_index = i
                    break
        name, ok = QInputDialog.getItem(
            self,
            t("btn.playlist.delete"),
            t("label.playlist"),
            names,
            default_index,
            False,
        )
        if not ok or not name:
            return
        playlist_id = None
        for pl in pls:
            if pl.name == name:
                playlist_id = pl.id
                break
        if playlist_id is None:
            return
        ret = QMessageBox.question(
            self,
            t("msg.playlist.delete.confirm.title"),
            t("msg.playlist.delete.confirm.body").format(name=name),
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if ret != QMessageBox.Yes:
            return
        delete_playlist(playlist_id)
        if self.current_playlist_id == playlist_id:
            self.current_playlist_id = None
        self.refresh_playlists()
        self.refresh_list()
        QMessageBox.information(
            self,
            t("app.title"),
            t("msg.playlist.deleted").format(name=name),
        )

    def _ensure_playlist_for_add(self) -> int | None:
        t = self.i18n.t
        if self.current_playlist_id is not None:
            return self.current_playlist_id
        pls = list_playlists()
        if not pls:
            ret = QMessageBox.question(
                self,
                t("dialog.playlist.new.title"),
                t("msg.playlist.no_selection"),
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.Yes,
            )
            if ret != QMessageBox.Yes:
                return None
            self.on_new_playlist()
            return self.current_playlist_id
        names = [pl.name for pl in pls]
        name, ok = QInputDialog.getItem(
            self,
            t("btn.playlist.add"),
            t("label.playlist"),
            names,
            0,
            False,
        )
        if not ok or not name:
            return None
        for pl in pls:
            if pl.name == name:
                return pl.id
        return None

    def on_add_to_playlist(self):
        t = self.i18n.t
        tr = self._current_track_record()
        if not tr:
            QMessageBox.warning(self, t("app.title"), t("msg.track.no_selection"))
            return
        pid = self._ensure_playlist_for_add()
        if pid is None:
            return
        add_track_to_playlist(pid, tr.id)
        self.current_playlist_id = pid
        self.refresh_playlists()
        self.refresh_list()

    def on_add_suggestions_to_playlist(self):
        t = self.i18n.t
        tr = self._current_track_record()
        if not tr:
            QMessageBox.warning(self, t("app.title"), t("msg.track.no_selection"))
            return
        pid = self._ensure_playlist_for_add()
        if pid is None:
            return
        sims = self.recommender.similar_by_track_id(tr.id, top_k=5)
        for s in sims:
            add_track_to_playlist(pid, s["id"])
        self.current_playlist_id = pid
        self.refresh_playlists()
        self.refresh_list()
        QMessageBox.information(
            self,
            t("app.title"),
            f"{len(sims)} " + t("msg.playlist.suggestions_added"),
        )

    def on_export_playlist(self):
        t = self.i18n.t
        if self.current_playlist_id is None:
            tracks = self.sess.query(Track).order_by(Track.id.asc()).all()
            if not tracks:
                QMessageBox.information(self, t("msg.playlist.export.title"), t("msg.playlist.export.none"))
                return
            default_name = "all_tracks.m3u8"
        else:
            pl = self.sess.query(Playlist).filter(Playlist.id == self.current_playlist_id).first()
            tracks = tracks_in_playlist(self.current_playlist_id)
            if not tracks:
                QMessageBox.information(self, t("msg.playlist.export.title"), t("msg.playlist.export.none"))
                return
            pl_name = pl.name if pl else "playlist"
            default_name = f"{pl_name}.m3u8"
        file_path, selected_filter = QFileDialog.getSaveFileName(
            self,
            t("msg.playlist.export.title"),
            default_name,
            "M3U playlist (*.m3u *.m3u8)",
        )
        if not file_path:
            return
        root, ext = os.path.splitext(file_path)
        if not ext:
            ext = ".m3u8"
            file_path = root + ext
        try:
            with open(file_path, "w", encoding="utf-8") as f:
                f.write("#EXTM3U\n")
                for tr in tracks:
                    if not tr.path or not os.path.exists(tr.path):
                        continue
                    title = tr.title or os.path.basename(tr.path)
                    duration = int(tr.duration) if tr.duration else -1
                    f.write(f"#EXTINF:{duration},{title}\n")
                    f.write(tr.path + "\n")
            QMessageBox.information(
                self,
                t("msg.playlist.export.title"),
                t("msg.playlist.export.success").format(path=file_path),
            )
        except Exception as e:
            QMessageBox.critical(
                self,
                t("msg.playlist.export.title"),
                t("msg.playlist.export.error").format(error=str(e)),
            )

    # -------------- RECOMMENDER LIST --------------
    def update_suggestions(self):
        self.list_suggestions.clear()
        item = self.list_tracks.currentItem()
        if not item:
            return
        text = item.text()
        try:
            track_id = int(text.split("]")[0].strip()[1:])
        except Exception:
            return
        sims = self.recommender.similar_by_track_id(track_id, top_k=5)
        for s in sims:
            basename = os.path.basename(s["path"])
            genre = s.get("genre") or "?"
            dist = s["distance"]
            self.list_suggestions.addItem(f"[{s['id']}] {basename} — {genre} (d={dist:.3f})")

    def on_suggestion_double_clicked(self, item):
        text = item.text()
        try:
            track_id = int(text.split("]")[0].strip()[1:])
        except Exception:
            return
        for i in range(self.list_tracks.count()):
            it = self.list_tracks.item(i)
            try:
                tid = int(it.text().split("]")[0].strip()[1:])
            except Exception:
                continue
            if tid == track_id:
                self.list_tracks.setCurrentRow(i)
                self.on_play_clicked()
                break

    def on_track_double_clicked(self, item):
        self.on_play_clicked()

    # -------------- SIDEBAR NAVIGATION --------------
    def on_toggle_sidebar(self):
        if self.sidebar.width() > 80:
            self.sidebar.setFixedWidth(64)
        else:
            self.sidebar.setFixedWidth(196)

    def on_nav_home(self):
        self.current_playlist_id = None
        self.folder_filter = None
        self.refresh_playlists()
        self.refresh_list()
        self.update_suggestions()

    def on_nav_library(self):
        self.on_nav_home()

    def on_nav_playlists(self):
        # انتخاب پلی‌لیست از طریق دیالوگ
        t = self.i18n.t
        pls = list_playlists()
        if not pls:
            QMessageBox.information(self, t("app.title"), t("msg.playlist.none"))
            return
        names = [pl.name for pl in pls]
        current_name = t("playlist.all")
        if self.current_playlist_id is not None:
            for pl in pls:
                if pl.id == self.current_playlist_id:
                    current_name = pl.name
                    break
        index_default = 0
        if current_name in names:
            index_default = names.index(current_name)
        name, ok = QInputDialog.getItem(
            self,
            t("label.playlist"),
            t("label.playlist"),
            names,
            index_default,
            False,
        )
        if not ok or not name:
            return
        for pl in pls:
            if pl.name == name:
                self.current_playlist_id = pl.id
                break
        self.refresh_playlists()
        self.refresh_list()
        self.update_suggestions()
        # انتخاب پلی‌لیست از طریق دیالوگ
        t = self.i18n.t
        pls = list_playlists()
        if not pls:
            QMessageBox.information(self, t("app.title"), t("msg.playlist.none"))
            return
        names = [pl.name for pl in pls]
        current_name = t("playlist.all")
        if self.current_playlist_id is not None:
            for pl in pls:
                if pl.id == self.current_playlist_id:
                    current_name = pl.name
                    break
        index_default = 0
        if current_name in names:
            index_default = names.index(current_name)
        name, ok = QInputDialog.getItem(
            self,
            t("label.playlist"),
            t("label.playlist"),
            names,
            index_default,
            False,
        )
        if not ok or not name:
            return
        for pl in pls:
            if pl.name == name:
                self.current_playlist_id = pl.id
                break
        self.refresh_playlists()
        self.refresh_list()
        self.update_suggestions()


    def refresh_queue_view(self):
        """لیست گرافیکی صف را با self.upcoming_queue همگام می‌کند."""
        self.list_queue.clear()
        for tid in self.upcoming_queue:
            tr = self.sess.query(Track).filter(Track.id == tid).first()
            if not tr or not tr.path:
                continue
            name = os.path.basename(tr.path)
            label = tr.genre or "—"
            self.list_queue.addItem(f"[{tid}] {name}  —  {label}")

    def on_add_to_queue_clicked(self):
        """
        آهنگ انتخاب‌شده را به صف اضافه می‌کند.
        اگر در لیست پیشنهادها چیزی انتخاب شده باشد، همان؛
        در غیر این صورت از لیست آهنگ‌ها استفاده می‌شود.
        """
        item = self.list_suggestions.currentItem()
        if not item:
            item = self.list_tracks.currentItem()
        if not item:
            return

        text = item.text()
        try:
            track_id = int(text.split("]")[0].strip()[1:])
        except Exception:
            return

        self.upcoming_queue.append(track_id)
        self.refresh_queue_view()
    
    
    def on_queue_item_double_clicked(self, item):
        """با دابل‌کلیک روی یک آیتم در صف، آن آهنگ پخش و از صف حذف می‌شود."""
        text = item.text()
        try:
            track_id = int(text.split("]")[0].strip()[1:])
        except Exception:
            return

        # اولین occurrence از این track_id را در صف حذف کن
        try:
            self.upcoming_queue.remove(track_id)
        except ValueError:
            pass

        self.refresh_queue_view()
        self._play_track_by_id(track_id)


    def on_next_clicked(self):
        """
        اگر صف خالی نباشد → از صف پخش می‌کند.
        اگر صف خالی باشد → از منطق play_next_track استفاده می‌کند.
        """
        if self.upcoming_queue:
            next_id = self.upcoming_queue.popleft()
            self.refresh_queue_view()
            self._play_track_by_id(next_id)
        else:
            self.play_next_track()


    def on_prev_clicked(self):
        """
        به آهنگ قبلی (از play_history) برمی‌گردد.
        حداقل باید دو آهنگ در history باشد.
        """
        if len(self.play_history) < 2:
            return

        # آخرین آهنگ پخش‌شده
        current_id = self.play_history[-1]
        prev_id = self.play_history[-2]

        # آخرین مورد را پاک می‌کنیم تا حلقه عجیب نشود
        self.play_history.pop()

        self._play_track_by_id(prev_id)


    def on_nav_eq(self):
        """باز کردن/ساخت دیالوگ اکولایزر از طریق منوی همبرگری."""
        if self.eq_dialog is None:
            self.eq_dialog = EqDialog(
                self,
                self.i18n,
                self.eq_bass,
                self.eq_mid,
                self.eq_treble,
                self.on_eq_changed,
                self.on_eq_save_clicked,  # 👈 callback جدید

            )
        # به‌روزرسانی مقدار اسلایدرها با آخرین وضعیت
        self.eq_dialog.slider_bass.setValue(self.eq_bass)
        self.eq_dialog.slider_mid.setValue(self.eq_mid)
        self.eq_dialog.slider_treble.setValue(self.eq_treble)

        self.eq_dialog.show()
        self.eq_dialog.raise_()
        self.eq_dialog.activateWindow()

    def on_eq_changed(self, bass: int, mid: int, treble: int):
        """هر تغییر اسلایدر EQ از اینجا می‌آید."""
        self.eq_bass = bass
        self.eq_mid = mid
        self.eq_treble = treble
        self.player.set_eq(bass, mid, treble)


    def update_home_last_played(self):
        t = self.i18n.t
        if self.last_played_track_id is None:
            self.lbl_home_last.setText(t("home.last_played.none"))
            return
        tr = self.sess.query(Track).filter(Track.id == self.last_played_track_id).first()
        if not tr:
            self.lbl_home_last.setText(t("home.last_played.none"))
            return
        title = tr.title or os.path.basename(tr.path)
        self.lbl_home_last.setText(t("home.last_played").format(title=title))


    def refresh_home_playlists(self):
        """کامبو بالای صفحه را با پلی‌لیست‌ها پر می‌کند."""
        t = self.i18n.t
        self.combo_home_playlists.clear()
        self.combo_home_playlists.addItem(t("home.quick_playlists"), userData=None)

        pls = list_playlists()
        for pl in pls:
            self.combo_home_playlists.addItem(pl.name, userData=pl.id)


    def on_home_open_playlist(self):
        """از روی کامبوی Home پلی‌لیست انتخاب‌شده را فعال می‌کند."""
        idx = self.combo_home_playlists.currentIndex()
        pid = self.combo_home_playlists.itemData(idx)
        # اگر None بود یعنی عنوان «پلی‌لیست‌ها»
        if pid is None:
            return
        self.current_playlist_id = pid
        self.refresh_playlists()
        self.refresh_list()
        self.update_suggestions()


    def load_eq_settings(self):
        """تنظیمات EQ را از فایل مخفی کاربر لود می‌کند (اگر موجود باشد)."""
        try:
            if os.path.exists(self._eq_config_path):
                with open(self._eq_config_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                self.eq_bass = int(data.get("bass", 50))
                self.eq_mid = int(data.get("mid", 50))
                self.eq_treble = int(data.get("treble", 50))
        except Exception as e:
            print("Load EQ settings failed:", e)
            self.eq_bass = 50
            self.eq_mid = 50
            self.eq_treble = 50

        # اعمال روی پلیر
        self.player.set_eq(self.eq_bass, self.eq_mid, self.eq_treble)

    def save_eq_settings(self):
        """تنظیمات فعلی EQ را در فایل ذخیره می‌کند."""
        data = {
            "bass": int(self.eq_bass),
            "mid": int(self.eq_mid),
            "treble": int(self.eq_treble),
        }
        try:
            with open(self._eq_config_path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print("Save EQ settings failed:", e)


    def on_eq_save_clicked(self, bass: int, mid: int, treble: int):
        """وقتی در دیالوگ دکمه‌ی ذخیره EQ زده می‌شود."""
        # مطمئن می‌شویم وضعیت داخلی به‌روز است
        self.eq_bass = bass
        self.eq_mid = mid
        self.eq_treble = treble
        self.player.set_eq(bass, mid, treble)
        self.save_eq_settings()

        from PySide6.QtWidgets import QMessageBox
        t = self.i18n.t
        QMessageBox.information(
            self,
            t("eq.title"),
            t("eq.saved"),
        )
