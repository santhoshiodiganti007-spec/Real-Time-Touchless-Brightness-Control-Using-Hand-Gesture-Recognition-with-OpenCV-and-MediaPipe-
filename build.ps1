$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (!(Test-Path $python)) { throw 'Run setup.ps1 first.' }
& $python -m unittest discover -s tests -v
if ($LASTEXITCODE -ne 0) { throw 'Tests failed.' }
& $python -m pip install pyinstaller==6.11.1 -c requirements-lock.txt
if ($LASTEXITCODE -ne 0) { throw 'Build dependency installation failed.' }
& $python -m PyInstaller --noconfirm --onedir --name TouchlessBrightness --exclude-module jax --exclude-module jaxlib --exclude-module mediapipe.tasks.python.genai --collect-all mediapipe --collect-all screen_brightness_control --add-data 'models/hand_landmarker.task;models' brightness.py
if ($LASTEXITCODE -ne 0) { throw 'Packaging failed.' }
& .\dist\TouchlessBrightness\TouchlessBrightness.exe --self-test
if ($LASTEXITCODE -ne 0) { throw 'Packaged model self-test failed.' }
Copy-Item README.md dist\TouchlessBrightness\README.md
Compress-Archive -Path dist\TouchlessBrightness -DestinationPath dist\TouchlessBrightness-Windows.zip -Force
Write-Host 'Share dist\TouchlessBrightness-Windows.zip. Extract the entire folder before running.'
