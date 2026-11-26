param([string]$Python = 'python')
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
& $Python -m venv .venv
if ($LASTEXITCODE -ne 0) { throw 'Install Python 3.11 (64-bit), or pass -Python with its full path.' }
& .\.venv\Scripts\python.exe -m pip install -r requirements.txt -c requirements-lock.txt
if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed.' }
& .\.venv\Scripts\python.exe download_model.py
if ($LASTEXITCODE -ne 0) { throw 'Model download failed.' }
Write-Host 'Ready. Double-click Start Demo.cmd to preview, or Start Brightness.cmd for real control.'
