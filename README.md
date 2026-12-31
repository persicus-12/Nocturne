# Nocturne

**English | [فارسی](README.fa.md)**

**An intelligent, local-first music player powered by deep learning.**

Nocturne combines a modern desktop listening experience with a
custom-trained EfficientNet-B3 music genre classification model
and AI-powered music recommendations.

Powered by [persicus-12](https://github.com/persicus-12).

## Screenshots

<!-- NOCTURNE-SCREENSHOTS -->

<p align="center">
  <img src="docs/screenshots/2.png" width="100%" alt="Nocturne desktop application">
</p>

<p align="center">
  <img src="docs/screenshots/3.png" width="48%" alt="Nocturne interface">
  <img src="docs/screenshots/4.png" width="48%" alt="Nocturne interface">
</p>

<p align="center">
  <img src="docs/screenshots/5.png" width="48%" alt="Nocturne interface">
  <img src="docs/screenshots/6.png" width="48%" alt="Nocturne interface">
</p>

<p align="center">
  <img src="docs/screenshots/7.png" width="48%" alt="Nocturne interface">
  <img src="docs/screenshots/8.png" width="48%" alt="Nocturne interface">
</p>

<!-- END-NOCTURNE-SCREENSHOTS -->

## Features

- AI-powered music genre classification
- Intelligent similar-song recommendations
- Deep audio feature extraction
- Vibe-aware song selection
- AI, random shuffle, and normal playback modes
- Discover page with personalized recommendations
- Local music library management
- Playlist management
- Real-time audio spectrum visualization
- Audio equalizer
- Light and dark themes
- English and Persian language support
- Local processing without cloud AI services

## Artificial Intelligence

At the heart of Nocturne is a trained EfficientNet-B3 neural
network designed for music genre classification.

### AI processing pipeline

1. Audio files are loaded using Librosa.
2. Audio segments are converted into Mel spectrograms.
3. EfficientNet-B3 extracts deep musical features.
4. The model predicts the music genre.
5. Audio features are represented as 1536-dimensional embeddings.
6. Embeddings are normalized and stored locally.
7. K-nearest-neighbor search and cosine similarity identify
   musically related tracks.
8. Genre compatibility and similarity thresholds refine recommendations.

The recommendation system prioritizes musical continuity
and avoids unnecessarily abrupt changes in listening atmosphere.

### Supported genres

- Blues
- Classical
- Country
- Jazz
- Pop
- Rock / Metal
- Electro / Disco
- Hip Hop

### Model availability

The pretrained model is distributed separately through
GitHub Releases.

Users do not need to train the model themselves.

Download Nocturne-AI-Model.zip from:

https://github.com/persicus-12/Nocturne/releases

Extract the files into these locations:

```text
Nocturne/
  models/
    efficientnet_b3_full/
      best_model_full.pth
  data/
    label_classes_full.npy
    class_weights_full.pkl
```

The original training datasets and training pipeline are not
included in this repository.

### CPU inference

The recommended runtime uses CPU-only PyTorch to reduce
dependency sizes and avoid requiring CUDA or an NVIDIA GPU.

Analysis speed depends on the user's processor.

## Technology Stack

| Component | Technology |
|---|---|
| Desktop framework | Tauri 2 |
| Frontend | React, TypeScript, Vite |
| Backend | Python, FastAPI |
| Deep learning | PyTorch, Torchvision |
| Neural network | EfficientNet-B3 |
| Audio processing | Librosa |
| Recommendations | Scikit-learn, KNN, cosine similarity |
| Audio playback | VLC |
| Database | SQLite, SQLAlchemy |

## Development Setup

### Requirements

- Windows 10 or Windows 11
- Python 3.12
- Node.js 20 or newer
- Rust stable with the MSVC toolchain
- Microsoft C++ Build Tools
- Microsoft Edge WebView2 Runtime
- VLC Media Player (64-bit)

Clone the repository:

```powershell
git clone https://github.com/persicus-12/Nocturne.git
cd Nocturne
```

Create the Python environment:

```powershell
py -3.12 -m venv .venv-tauri

.\.venv-tauri\Scripts\python.exe -m pip install -r requirements-backend.txt

.\.venv-tauri\Scripts\python.exe -m pip install torch==2.9.0 torchvision==0.24.0 --index-url https://download.pytorch.org/whl/cpu

npm ci
```

Download and place the pretrained model in the required
folder before running AI analysis.

Start Nocturne:

```powershell
.\run_nocturne.ps1
```

## Project Status

Nocturne is under active development.

The current publicly documented setup runs from source.
Standalone Windows distribution is being improved.


## How to Use Nocturne

### 1. Launch the application

After installing the requirements and placing the pretrained
model files in the correct folders, run:

```powershell
.\run_nocturne.ps1
```

Keep the development terminal open while using the application.

### 2. Add your music library

- Open the Library page.
- Select your music folder.
- Nocturne will scan supported audio files.
- Select a song to start playback.

### 3. Analyze music using AI

- Open the AI Engine page.
- Make sure the pretrained model is available.
- Start music analysis.
- Wait for genre classification and embedding extraction.

Analysis speed depends on your CPU and library size.
Previously analyzed tracks are stored in the local database.

### 4. Discover similar music

Open Discover while playing a song to see AI-powered
recommendations based on deep audio features and genre similarity.

For better recommendations, analyze your music library first.

### 5. Playback modes

| Mode | Description |
|---|---|
| AI Mode | Selects songs based on musical similarity |
| Shuffle Mode | Selects songs randomly |
| Shuffle Off | Plays music in normal order |

### 6. Customize Nocturne

Open Settings to change the language, switch between light and
dark themes, or manage the AI model.

The Equalizer page allows adjustment of bass, mid and treble.

## Build a Local Windows Executable

After completing the development setup, run:

```powershell
npm run tauri build -- --no-bundle
```

The executable will be located at:

```text
src-tauri/target/release/nocturne.exe
```

Launch it using:

```powershell
Start-Process ".\src-tauri\target\release\nocturne.exe"
```

This executable currently depends on the local project and
its Python environment. It is not yet a standalone portable build.

## Troubleshooting

| Problem | Solution |
|---|---|
| Model not found | Verify the checkpoint and label file locations |
| Failed to fetch | Check the local Python backend and backend log |
| No audio | Verify that 64-bit VLC is installed |
| Slow AI analysis | CPU inference may take time for large libraries |
| Cargo not recognized | Verify Rust installation and PATH |
| PowerShell script blocked | Review the script and Windows execution policy |

Backend diagnostics are available in nocturne-backend.log.

## Contributing

Contributions, bug reports, feature requests, performance
improvements, and recommendation-system improvements
are welcome.

Feel free to open an issue or submit a pull request.

## Privacy

Music analysis and recommendations are performed locally.
Your personal music library and application database
are not included in the repository.

## License

The application source code is licensed under the MIT License.
See LICENSE for details.

## Author

**Powered by persicus-12**

https://github.com/persicus-12