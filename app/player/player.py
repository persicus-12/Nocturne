# app/player/player.py
import vlc


class Player:
    def __init__(self):
        self.instance = vlc.Instance()
        self.media_player = self.instance.media_player_new()

        # مسیر فعلی آهنگ (فقط داخل کلاس استفاده می‌کنیم)
        self._current_path = None

        # اکولایزر VLC
        try:
            self.equalizer = vlc.AudioEqualizer()
            # مقدار اولیه: flat (همه صفر)
            self.media_player.set_equalizer(self.equalizer)
        except Exception as e:
            print("EQ init failed:", e)
            self.equalizer = None

    def set_media(self, path: str):
        """آهنگ جدید را آماده می‌کند."""
        if not path:
            return
        self._current_path = path
        media = self.instance.media_new(path)
        self.media_player.set_media(media)

    def play(self):
        """شروع/ادامه‌ی پخش."""
        self.media_player.play()

    def pause(self):
        """توقف موقت (toggle)."""
        self.media_player.pause()

    def stop(self):
        self.media_player.stop()

    def is_playing(self) -> bool:
        return self.media_player.is_playing() == 1

    def get_length_ms(self) -> int:
        """طول آهنگ برحسب میلی‌ثانیه؛ ممکن است اوایل -1 برگردد."""
        return int(self.media_player.get_length())

    def get_time_ms(self) -> int:
        """موقعیت فعلی پخش برحسب میلی‌ثانیه."""
        return int(self.media_player.get_time())

    def set_time_ms(self, ms: int):
        """جابجایی پخش (Seek)."""
        if ms < 0:
            ms = 0
        self.media_player.set_time(int(ms))

    def set_volume(self, vol: int):
        """vol از ۰ تا ۱۰۰."""
        self.media_player.audio_set_volume(int(vol))

    @property
    def current_path(self):
        """فقط خواندنی؛ مسیر آخرین media که ست شده."""
        return self._current_path

    def set_eq(self, bass: int, mid: int, treble: int):
        """
        bass/mid/treble : مقدار اسلایدر ۰..۱۰۰
        به dB بین حدوداً -۱۲..+۱۲ تبدیل می‌کنیم و روی باندهای VLC می‌گذاریم.
        """
        if self.equalizer is None:
            return

        # تبدیل ۰..۱۰۰ → -۱۲..+۱۲ دسی‌بل
        def map_val(v: int) -> float:
            v = max(0, min(100, int(v)))
            return (v - 50) / 50.0 * 20.0

        b_gain = map_val(bass)
        m_gain = map_val(mid)
        t_gain = map_val(treble)

        # ۱۰ باند VLC: حدوداً 60,170,310,600,1k,3k,6k,12k,14k,16k Hz
        # bass → 0,1,2  | mid → 3,4,5  | treble → 6,7,8,9
        try:
            # اول همه‌ی باندها را ریست کن
            for i in range(10):
                self.equalizer.set_amp_at_index(0.0, i)

            for i in (0, 1, 2):
                self.equalizer.set_amp_at_index(b_gain, i)
            for i in (3, 4, 5):
                self.equalizer.set_amp_at_index(m_gain, i)
            for i in (6, 7, 8, 9):
                self.equalizer.set_amp_at_index(t_gain, i)

            self.media_player.set_equalizer(self.equalizer)
        except Exception as e:
            print("EQ set failed:", e)
