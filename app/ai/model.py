# import random
# from collections import Counter
# from io import BytesIO
# from pathlib import Path
# import os
# import sys
# import librosa
# import librosa.display
# import matplotlib
# matplotlib.use("Agg")  # برای محیط بدون GUI
# import matplotlib.pyplot as plt
# import numpy as np
# import torch
# from PIL import Image
# from torchvision import transforms
# from torchvision.models import efficientnet_b3, EfficientNet_B3_Weights
# from torchvision.models import efficientnet_b3  # اگر EfficientNet_B3_Weights لازم نداری، می‌تونی حذفش کنی

   
# def resource_path(relative: str) -> str:
#         """
#         در حالت معمولی: مسیر نسبی از دایرکتوری فعلی پروژه
#         در حالت PyInstaller (onefile/onefolder): از داخل sys._MEIPASS
#         """
#         if hasattr(sys, "_MEIPASS"):
#             base = sys._MEIPASS
#         else:
#             base = os.path.abspath(".")

#         return os.path.join(base, relative)

# # ---- Device and paths (مثل کد خودت) ----
# # DEVICE = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
# # MODEL_PATH = './models/efficientnet_b3_full/best_model_full.pth'
# # LABELS_PATH = './data/label_classes_full.npy'

# DEVICE = torch.device('cuda' if torch.cuda.is_available() else 'cpu')

# MODEL_PATH = resource_path(os.path.join('models', 'efficientnet_b3_full', 'best_model_full.pth'))
# LABELS_PATH = resource_path(os.path.join('data', 'label_classes_full.npy'))













# class GenreModel:
#     def __init__(self):
#         # labels را دقیقاً مثل testMP3.py لود می‌کنیم
#         labels_np = np.load(LABELS_PATH, allow_pickle=True)
#         # اگر np.array از رشته‌ها باشد، باtolist راحت می‌شویم
#         self.labels = labels_np.tolist()

#         # مدل دقیقاً مثل کد خودت
#         self.model = efficientnet_b3(weights=EfficientNet_B3_Weights.IMAGENET1K_V1)
#         self.model.classifier[1] = torch.nn.Linear(self.model.classifier[1].in_features, 8)
#         state = torch.load(MODEL_PATH, map_location=DEVICE)
#         self.model.load_state_dict(state)
#         self.model.eval().to(DEVICE)

#         # ترنسفورم دقیقاً مثل testMP3.py (Resize 299، بدون normalization)
#         self.transform = transforms.Compose([
#             transforms.Resize((299, 299)),
#             transforms.ToTensor()
#         ])

#     def _segment_to_image_tensor(self, y, sr, start_sec, duration=30.0):
#         """
#         همان segment_to_image_tensor در testMP3.py
#         """
#         start_sample = int(start_sec * sr)
#         end_sample = start_sample + int(duration * sr)
#         if end_sample > len(y):
#             end_sample = len(y)
#         y_segment = y[start_sample:end_sample]
#         if y_segment.size == 0:
#             # اگر به هر دلیل بازه خالی شد، کل آهنگ را استفاده کن
#             y_segment = y

#         mel_spec = librosa.feature.melspectrogram(y=y_segment, sr=sr)
#         log_mel_spec = librosa.power_to_db(mel_spec, ref=np.max)

#         fig = plt.figure(figsize=(3, 3), dpi=100)
#         librosa.display.specshow(log_mel_spec, sr=sr)
#         plt.axis('off')
#         buf = BytesIO()
#         plt.savefig(buf, format='png', bbox_inches='tight', pad_inches=0)
#         plt.close(fig)
#         buf.seek(0)
#         img = Image.open(buf).convert("RGB")
#         img_tensor = self.transform(img).unsqueeze(0).to(self.device)
#         buf.close()
#         return img_tensor

#     @torch.no_grad()
#     def predict_and_embed(
#         self,
#         audio_path: str,
#         num_segments: int = 11,
#         segment_duration: float = 30.0,
#     ):
#         """
#         دقیقاً همان منطق predict_genre_from_random_segments:
#         - num_segments قطعه تصادفی
#         - segment_duration ثانیه برای هر قطعه
#         - رأی اکثریت روی برچسب‌ها
#         اضافه: امبدینگ = میانگین feature های همان segmentها
#         """
#         # بارگذاری دقیقا مثل اسکریپت اصلی (بدون sr=، بدون mono=)
#         y, sr = librosa.load(audio_path)
#         total_duration = librosa.get_duration(y=y, sr=sr)

#         predictions_idx = []
#         img_tensors = []

#         for _ in range(num_segments):
#             if total_duration <= segment_duration:
#                 start_sec = 0.0
#             else:
#                 start_sec = random.uniform(0, total_duration - segment_duration)

#             img_tensor = self._segment_to_image_tensor(
#                 y, sr, start_sec, duration=segment_duration
#             )
#             img_tensors.append(img_tensor)

#             output = self.model(img_tensor)
#             pred_idx = int(output.argmax(dim=1).item())
#             predictions_idx.append(pred_idx)

#         # رأی اکثریت دقیقاً مثل testMP3.py
#         counts = Counter(predictions_idx)
#         best_idx, best_count = max(counts.items(), key=lambda kv: kv[1])
#         label = self.labels[best_idx]
#         confidence = best_count / len(predictions_idx)

#         # --- امبدینگ از همان segmentها ---
#         # batch: [N,3,299,299]
#         batch = torch.cat(img_tensors, dim=0)  # چون هر img_tensor [1,3,299,299] است
#         # EfficientNet-B3 در torchvision: features -> avgpool -> flatten -> classifier
#         feats = self.model.features(batch)      # [N,C,H,W]
#         feats = self.model.avgpool(feats)       # [N,C,1,1]
#         feats = torch.flatten(feats, 1)         # [N,C]
#         emb = feats.mean(dim=0, keepdim=True)   # [1,C]
#         emb = emb / (emb.norm(dim=1, keepdim=True) + 1e-9)
#         emb_np = emb.cpu().numpy()[0].astype(np.float32)

#         return {
#             "label": label,
#             "confidence": float(confidence),
#             "embedding": emb_np,
#         }



import random
from collections import Counter
from io import BytesIO
from pathlib import Path
import os
import sys

import librosa
import librosa.display
import matplotlib

matplotlib.use("Agg")  # برای محیط بدون GUI (داخل PyInstaller)
import matplotlib.pyplot as plt
import numpy as np
import torch
from PIL import Image
from torchvision import transforms
from torchvision.models import efficientnet_b3  # بدون EfficientNet_B3_Weights


def resource_path(relative: str) -> str:
    """Resolve resources relative to the project root."""
    if hasattr(sys, "_MEIPASS"):
        base = Path(sys._MEIPASS)
    else:
        base = Path(__file__).resolve().parents[2]
    return str(base / relative)


# ---- Device and paths ----
def _select_device():
    """Prefer CUDA only when the runtime can actually allocate on the GPU."""
    if torch.cuda.is_available():
        try:
            probe = torch.empty(1, device="cuda")
            del probe
            return torch.device("cuda")
        except Exception:
            # Driver/runtime mismatch or unavailable device: safely use CPU.
            pass
    return torch.device("cpu")


DEVICE = _select_device()

MODEL_PATH = resource_path(
    os.path.join("models", "efficientnet_b3_full", "best_model_full.pth")
)
LABELS_PATH = resource_path(os.path.join("data", "label_classes_full.npy"))


class GenreModel:
    def __init__(self):
        global DEVICE
        # Labels and checkpoint remain exactly the same; only runtime device selection changes.
        required_files = {
            "AI model checkpoint": MODEL_PATH,
            "Genre labels": LABELS_PATH,
        }

        missing = [
            f"{name}: {file_path}"
            for name, file_path in required_files.items()
            if not Path(file_path).is_file()
        ]

        if missing:
            raise FileNotFoundError(
                "Nocturne AI model files are missing.\n"
                "Please place the required files in the application folders:\n"
                + "\n".join(missing)
            )

        labels_np = np.load(LABELS_PATH, allow_pickle=True)
        self.labels = labels_np.tolist()
        out_features = len(self.labels)

        def load_model(device):
            model = efficientnet_b3(weights=None)
            model.classifier[1] = torch.nn.Linear(
                model.classifier[1].in_features, out_features
            )
            state = torch.load(MODEL_PATH, map_location=device)
            model.load_state_dict(state)
            model.eval().to(device)
            return model

        self.device = DEVICE
        try:
            self.model = load_model(self.device)
        except Exception:
            # A CUDA driver/runtime or VRAM issue must not make analysis unusable.
            if self.device.type != "cuda":
                raise
            self.device = torch.device("cpu")
            DEVICE = self.device
            self.model = load_model(self.device)

        # ترنسفورم دقیقاً مثل testMP3.py (Resize 299، بدون normalization)
        self.transform = transforms.Compose(
            [
                transforms.Resize((299, 299)),
                transforms.ToTensor(),
            ]
        )

    def _segment_to_image_tensor(self, y, sr, start_sec, duration=30.0):
        """
        همان segment_to_image_tensor در testMP3.py
        """
        start_sample = int(start_sec * sr)
        end_sample = start_sample + int(duration * sr)
        if end_sample > len(y):
            end_sample = len(y)
        y_segment = y[start_sample:end_sample]
        if y_segment.size == 0:
            # اگر به هر دلیل بازه خالی شد، کل آهنگ را استفاده کن
            y_segment = y

        mel_spec = librosa.feature.melspectrogram(y=y_segment, sr=sr)
        log_mel_spec = librosa.power_to_db(mel_spec, ref=np.max)

        fig = plt.figure(figsize=(3, 3), dpi=100)
        librosa.display.specshow(log_mel_spec, sr=sr)
        plt.axis("off")
        buf = BytesIO()
        plt.savefig(buf, format="png", bbox_inches="tight", pad_inches=0)
        plt.close(fig)
        buf.seek(0)
        img = Image.open(buf).convert("RGB")
        img_tensor = self.transform(img).unsqueeze(0).to(self.device)
        buf.close()
        return img_tensor

    @torch.no_grad()
    def predict_and_embed(
        self,
        audio_path: str,
        num_segments: int = 11,
        segment_duration: float = 30.0,
    ):
        """Run on CUDA when possible; retry once on CPU after a CUDA runtime failure."""
        global DEVICE
        try:
            return self._predict_and_embed_impl(audio_path, num_segments, segment_duration)
        except RuntimeError:
            if self.device.type != "cuda":
                raise
            self.device = torch.device("cpu")
            DEVICE = self.device
            self.model.to(self.device)
            try:
                torch.cuda.empty_cache()
            except Exception:
                pass
            return self._predict_and_embed_impl(audio_path, num_segments, segment_duration)

    @torch.no_grad()
    def _predict_and_embed_impl(
        self,
        audio_path: str,
        num_segments: int = 11,
        segment_duration: float = 30.0,
    ):
        """
        دقیقاً همان منطق predict_genre_from_random_segments:
        - num_segments قطعه تصادفی
        - segment_duration ثانیه برای هر قطعه
        - رأی اکثریت روی برچسب‌ها

        اضافه: امبدینگ = میانگین feature های همان segmentها
        """
        # بارگذاری دقیقا مثل اسکریپت اصلی (بدون sr=، بدون mono=)
        y, sr = librosa.load(audio_path)
        total_duration = librosa.get_duration(y=y, sr=sr)

        predictions_idx = []
        img_tensors = []

        for _ in range(num_segments):
            if total_duration <= segment_duration:
                start_sec = 0.0
            else:
                start_sec = random.uniform(0, total_duration - segment_duration)

            img_tensor = self._segment_to_image_tensor(
                y, sr, start_sec, duration=segment_duration
            )
            img_tensors.append(img_tensor)

            output = self.model(img_tensor)
            pred_idx = int(output.argmax(dim=1).item())
            predictions_idx.append(pred_idx)

        # رأی اکثریت دقیقاً مثل testMP3.py
        counts = Counter(predictions_idx)
        best_idx, best_count = max(counts.items(), key=lambda kv: kv[1])
        label = self.labels[best_idx]
        confidence = best_count / len(predictions_idx)

        # --- امبدینگ از همان segmentها ---
        # batch: [N,3,299,299]
        batch = torch.cat(img_tensors, dim=0)  # چون هر img_tensor [1,3,299,299] است
        # EfficientNet-B3 در torchvision: features -> avgpool -> flatten -> classifier
        feats = self.model.features(batch)  # [N,C,H,W]
        feats = self.model.avgpool(feats)  # [N,C,1,1]
        feats = torch.flatten(feats, 1)  # [N,C]
        emb = feats.mean(dim=0, keepdim=True)  # [1,C]
        emb = emb / (emb.norm(dim=1, keepdim=True) + 1e-9)
        emb_np = emb.cpu().numpy()[0].astype(np.float32)

        return {
            "label": label,
            "confidence": float(confidence),
            "embedding": emb_np,
        }
