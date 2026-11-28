param(
    [string]$ConfigPath = "$env:USERPROFILE\.config\opencode\opencode.json"
)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

Write-Host "Creating virtual environment..."
if (-not (Test-Path ".venv")) { python -m venv .venv }

Write-Host "Installing dependencies..."
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"

Write-Host "Validating LMMS..."
$lmms = (Get-Content "config\default.json" | ConvertFrom-Json).lmms_executable
if (-not (Test-Path $lmms)) { throw "LMMS executable not found: $lmms" }

Write-Host "Backing up OpenCode config..."
if (Test-Path $ConfigPath) { Copy-Item $ConfigPath "$ConfigPath.bak-lmms" -Force }

Write-Host "Configuring OpenCode..."
python -c "
import json, os
p=os.path.expanduser(r'$ConfigPath')
d=json.load(open(p))
d.setdefault('mcp',{}).setdefault('servers',{})
d['mcp']['servers']['lmms']={
 'type':'local',
 'command':[os.path.join(r'$root','.venv','Scripts','python.exe'),'-m','lmms_mcp','--config',os.path.join(r'$root','config','default.json')],
 'cwd': r'$root',
 'environment': {'PYTHONPATH': os.path.join(r'$root','src')},
 'timeout': {'startup': 60000, 'catalog': 60000, 'execution': 600000}
}
json.dump(d, open(p,'w'), indent=2)
"
Write-Host "Installation complete."