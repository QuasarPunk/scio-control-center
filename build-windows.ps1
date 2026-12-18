$ErrorActionPreference = "Stop"
Push-Location $PSScriptRoot
try {
    if (!(Test-Path .venv\Scripts\python.exe)) {
        python -m venv .venv
        if ($LASTEXITCODE) { throw "No se pudo crear .venv." }
    }
    $python = ".venv\Scripts\python.exe"
    & $python -c "import sys,sysconfig; sys.exit(sysconfig.get_platform() != 'win-amd64')"
    if ($LASTEXITCODE) { throw "Se necesita Python para Windows x86-64." }
    & $python -m pip install -r requirements-desktop.txt
    if ($LASTEXITCODE) { throw "Error instalando dependencias." }
    & $python -m PyInstaller --noconfirm desktop.spec
    if ($LASTEXITCODE) { throw "Error generando Scio.exe." }
    Write-Output (Resolve-Path dist\Scio.exe).Path
} finally {
    Pop-Location
}
