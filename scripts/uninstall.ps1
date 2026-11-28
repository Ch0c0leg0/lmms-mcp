param(
    [string]$ConfigPath = "$env:USERPROFILE\.config\opencode\opencode.json"
)
$ErrorActionPreference = "Stop"
if (Test-Path $ConfigPath) {
    $backup = "$ConfigPath.bak-lmms-uninstall"
    Copy-Item $ConfigPath $backup -Force
    python -c "
import json, os
p=os.path.expanduser(r'$ConfigPath')
d=json.load(open(p))
servers=d.get('mcp',{}).get('servers',{})
if 'lmms' in servers:
    del servers['lmms']
    json.dump(d, open(p,'w'), indent=2)
    print('Removed lmms entry.')
else:
    print('No lmms entry found.')
"
} else {
    Write-Host "Config not found."
}
Write-Host "Uninstall complete. User project files were not removed."