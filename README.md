# Touchless Brightness Control

Control a Windows display using the distance between your thumb and index finger. Built from [the original project](https://github.com/santhoshiodiganti007-spec/Real-Time-Touchless-Brightness-Control-Using-Hand-Gesture-Recognition-with-OpenCV-and-MediaPipe-) using Python, OpenCV and MediaPipe Tasks.

## Run on Windows

Requires 64-bit Python 3.11, a webcam, and a display that supports software brightness control. Open PowerShell in this folder:

```powershell
powershell -ExecutionPolicy Bypass -File .\setup.ps1
```

If Python is not on PATH, pass `-Python 'C:\path\to\python.exe'` to the setup script. Setup installs isolated dependencies and downloads Google's hand landmark model. Internet access is required only for setup; camera frames are processed locally and are never uploaded or saved.

1. Double-click **Start Demo.cmd** to test tracking without changing brightness.
2. Focus the camera window and press **Space** to start. Bring your thumb and index finger together to dim; spread them to brighten.
3. Double-click **Start Brightness.cmd** for actual display control. It starts paused too.
4. Press **Space** to pause. Press **Q**, **Esc**, or close the window to quit. Original brightness is restored on normal exit or a handled error.

The default range is 10–100%. Losing the hand holds the last brightness. Only one hand is tracked. Use one hand in frame for stable results. Abrupt process termination or power loss cannot restore brightness.

## Options and troubleshooting

```powershell
.\.venv\Scripts\python.exe brightness.py --list-displays
.\.venv\Scripts\python.exe brightness.py --display 1 --camera 0 --min 20 --max 90
.\.venv\Scripts\python.exe brightness.py --demo
.\.venv\Scripts\python.exe brightness.py --closed 0.15 --open 1.5
```

`--closed` and `--open` set the thumb/index distance divided by wrist-to-middle-knuckle distance. Change them to suit your hand and comfortable gesture range. `--keep-brightness` retains the final setting on exit. The displayed percentage is a requested target, not a hardware readback.

- Camera unavailable: allow desktop camera access in Windows Settings, close Teams/Zoom, or try `--camera 1`.
- Display unavailable: use `--list-displays`. External monitors may require DDC/CI enabled in their physical menu. Some displays and remote sessions do not support brightness control; use demo mode.
- Tracking unstable: improve lighting, keep your palm visible, and keep other hands out of frame.
- Packages fail to install: use Python 3.11 x64 with the pinned requirements.

## Build and distribute

```powershell
powershell -ExecutionPolicy Bypass -File .\build.ps1
```

The build produces `dist/TouchlessBrightness-Windows.zip`. Extract the entire ZIP and run `TouchlessBrightness.exe`; recipients do not need Python. For preview, run `TouchlessBrightness.exe --demo`. Test on a second Windows computer before publishing the ZIP as a GitHub Release asset. The executable is unsigned; signing is a separate distribution step. Keep bundled dependency license notices.

This is a desktop deployment: hosting the Python process on a cloud server would control the server's hardware, not the visitor's display. A future browser demo could visualize gesture-based brightness, while actual monitor control still requires local software.

## Architecture and validation

Camera → MediaPipe VIDEO hand landmarks → palm-normalized pinch distance → clamped, smoothed target → rate-limited selected-display write. Writes are limited to about seven per second and require a change of at least two percentage points. The app starts paused and restores the initial display brightness on exit.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe brightness.py --self-test
```

Tests cover bounds, smoothing, reacquisition, write throttling and size normalization. Hardware acceptance: run demo, start/pause, remove/reintroduce your hand, test real control, verify restoration after quitting, and check camera failure handling. Accuracy and accessibility improvements require user testing; no measured accuracy claim is made.

The included GitHub Actions workflow builds and checks the executable when run manually from the Actions tab, or when a `v*` tag is pushed. Download its Windows ZIP artifact and attach it to a GitHub Release. The workflow does not publish releases automatically.

The original source is preserved locally in `upstream/` (excluded from the outer repository). This implementation keeps its core gesture while adding deployment and error handling. No application license has been assumed; choose one before public redistribution.
