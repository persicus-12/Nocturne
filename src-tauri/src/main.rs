#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use std::fs::OpenOptions;
use std::path::PathBuf;
use std::process::{Child, Command, Stdio};
use std::sync::Mutex;
use tauri::{Manager, RunEvent};

struct BackendProcess(Mutex<Option<Child>>);

fn project_root() -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .parent()
        .expect("project root")
        .to_path_buf()
}

fn python_executable(root: &PathBuf) -> String {
    if let Ok(value) = std::env::var("NOCTURNE_PYTHON") {
        return value;
    }
    for relative in [
        ".venv-tauri/Scripts/python.exe",
        ".venv-clean/Scripts/python.exe",
        ".venv313/Scripts/python.exe",
        ".venv/Scripts/python.exe",
    ] {
        let candidate = root.join(relative);
        if candidate.exists() {
            return candidate.to_string_lossy().to_string();
        }
    }
    "python".to_string()
}

fn main() {
    let root = project_root();
    let python = python_executable(&root);
    let log_file = OpenOptions::new()
        .create(true)
        .append(true)
        .open(root.join("nocturne-backend.log"));

    let mut command = Command::new(python);

    // Launch Python without a visible console window.
    #[cfg(windows)]
    {
        use std::os::windows::process::CommandExt;
        command.creation_flags(0x08000000);
    }
    command
        .args(["-m", "backend.server"])
        .current_dir(&root)
        .stdin(Stdio::null());

    // Avoid loading incompatible DLLs from unrelated Conda or MSYS2 installs.
    if let Ok(path) = std::env::var("PATH") {
        let cleaned = path
            .split(';')
            .filter(|entry| {
                let lower = entry.to_ascii_lowercase();
                !lower.contains("anaconda3")
                    && !lower.contains("miniconda")
                    && !lower.contains("msys64")
                    && !lower.contains("mingw")
            })
            .collect::<Vec<_>>()
            .join(";");
        command.env("PATH", cleaned);
    }

    if let Ok(log) = log_file {
        if let Ok(stderr) = log.try_clone() {
            command.stdout(Stdio::from(log)).stderr(Stdio::from(stderr));
        }
    }

    let child = command.spawn().ok();
    let app = tauri::Builder::default()
        .plugin(tauri_plugin_dialog::init())
        .plugin(tauri_plugin_opener::init())
        .manage(BackendProcess(Mutex::new(child)))
        .build(tauri::generate_context!())
        .expect("error while building Nocturne");

    app.run(|handle, event| {
        if let RunEvent::Exit = event {
            if let Some(state) = handle.try_state::<BackendProcess>() {
                if let Ok(mut child_guard) = state.0.lock() {
                    if let Some(child) = child_guard.as_mut() {
                        let _ = child.kill();
                    }
                }
            }
        }
    });
}
