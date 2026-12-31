# Nocturne — Tauri desktop rebuild

Nocturne is being rebuilt as a React + TypeScript + Tauri 2 desktop application. The existing Python music engine remains the source of truth for scanning, metadata, genre inference, embeddings, recommendations, database records, VLC playback, and equalizer processing.

## Architecture

- **Desktop shell:** Tauri 2 (Windows MSI / NSIS)
- **UI:** React, TypeScript, Vite, Framer Motion, Lucide
- **Local service:** FastAPI on `127.0.0.1:8765`, started and stopped by the Tauri host
- **Existing engine:** `app/ai`, `app/indexer`, `app/recommender`, `app/db`, `app/player`
- **Database:** Existing SQLAlchemy SQLite database `app_data.db` in the project root
- **Model:** `models/efficientnet_b3_full/best_model_full.pth`

The frontend does not reimplement the classifier or recommendation algorithms. The model still selects CUDA automatically through `torch.cuda.is_available()` and otherwise uses CPU. The playback visualizer continues to use the original 32-band Librosa Mel Spectrogram calculation. Embedded artwork is read from existing audio tags where available; tracks without embedded art receive a designed typographic cover.

## Windows prerequisites

1. Official CPython 3.12 x64 (`py -3.12` must work).
2. Node.js 20 or newer and npm.
3. Rust stable with the MSVC toolchain (Visual Studio Build Tools C++ workload).
4. Microsoft Edge WebView2 Runtime.
5. VLC desktop application (for playback; `python-vlc` is only the Python binding).

## Setup

Open PowerShell in this project folder:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\setup_windows.ps1
npm install
```

The setup script creates `.venv-tauri`, installs the Python bridge and audio-analysis dependencies, checks `nvidia-smi`, and selects a CUDA-enabled PyTorch wheel when the installed NVIDIA driver advertises CUDA 12.6 or newer. Otherwise it installs the CPU wheel. PyTorch device selection remains automatic in `app/ai/model.py`.

If you have an NVIDIA GPU but an older driver, update the NVIDIA driver or select a compatible PyTorch build from https://pytorch.org/get-started/locally/.

## Run in development

```powershell
.\run_nocturne.ps1
```

Tauri starts the local Python service automatically. The service writes diagnostic output to `nocturne-backend.log`.

To run only the browser frontend for UI work, start the backend separately:

```powershell
.\.venv-tauri\Scripts\Activate.ps1
python -m backend.server
```

In another terminal:

```powershell
npm run dev
```

## Build installer

```powershell
npm run tauri build
```

The installer output is produced under `src-tauri/target/release/bundle/`. A production installer still requires a Python runtime and VLC runtime strategy; the current development integration launches the project's `.venv-tauri` interpreter. Before distributing to other PCs, package the Python service and model as a signed Tauri sidecar (or install a managed Python runtime) and bundle the required VLC runtime legally.

## Preserve existing data and model

- Keep `app_data.db` in the project root; the backend opens the existing SQLAlchemy database at that path.
- Keep `data/label_classes_full.npy` and `data/class_weights_full.pkl`.
- Copy the real checkpoint to `models/efficientnet_b3_full/best_model_full.pth` if it is not already present. The uploaded source archive only included a `.pth.txt` note; the user separately recovered a 43,394,083-byte checkpoint locally.
- Do not copy `.pyd` or other compiled files from a virtual environment created with a different Python minor version.

## Existing functionality mapped to the new interface

- Home dashboard and recently played session list
- Folder indexing, replace-index operation, folder filtering, metadata search
- Library filtering by genre, folders, and playlist
- Playlist create/delete, add track, add KNN suggestions, M3U export
- Genre organization with copy or move
- EfficientNet-B3 / Librosa batch analysis with progress and per-file failures
- KNN cosine-distance recommendations and similar playback mode
- VLC play/pause/stop, previous/next, shuffle, queue, seeking, volume
- VLC three-band equalizer, saved to the existing user EQ config file
- Embedded cover extraction and the original 32-band Mel playback spectrum
- English / Persian interface toggle

## Current validation boundary

The Python bridge was syntax-checked and exercised with FastAPI's test client for health, library, folders, playlists, AI status, and player status. In the build container, the VLC Python binding and the actual model checkpoint were not present, so playback and real model inference were not executable there. npm package installation timed out in the build environment and Rust/Cargo are not installed there, so a full Tauri frontend build/Windows GUI test has not yet been completed. Run the setup and integration tests on the Windows machine with its real checkpoint, VLC install, and GPU driver.
