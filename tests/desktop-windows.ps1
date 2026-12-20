# Prueba gráfica opcional. Ejecutar con Scio.exe cerrado.
param([switch]$ExistingServer)
$ErrorActionPreference = "Stop"
$exe = (Resolve-Path "$PSScriptRoot\..\dist\Scio.exe").Path

function Get-ScioListener {
    Get-NetTCPConnection -State Listen -LocalPort 8080 -LocalAddress 127.0.0.1 -ErrorAction SilentlyContinue
}

function Wait-ScioWindow($Process) {
    for ($i = 0; $i -lt 100; $i++) {
        if ($Process.HasExited) { break }
        # En modo onefile, el proceso hijo es el dueño de la ventana.
        $child = Get-CimInstance Win32_Process -Filter "ParentProcessId=$($Process.Id) AND Name='Scio.exe'"
        if ($child) {
            $window = Get-Process -Id $child.ProcessId -ErrorAction SilentlyContinue
            if ($window.MainWindowTitle) { return $window }
        }
        Start-Sleep -Milliseconds 200
    }
    throw "No se encontró la ventana de Scio."
}

function Close-ScioWindow($Process, $Window) {
    if ($Window -and !$Window.HasExited) { [void]$Window.CloseMainWindow() }
    if (!$Process.WaitForExit(15000)) { throw "Scio sigue activo." }
}

$listener = Get-ScioListener
if ($ExistingServer.IsPresent -ne [bool]$listener) { throw "Revisa el estado del puerto 8080." }
if (Get-Process Scio -ErrorAction SilentlyContinue) { throw "Cierra Scio antes de la prueba." }

$process = Start-Process -FilePath $exe -WorkingDirectory $env:TEMP -PassThru
try {
    $window = Wait-ScioWindow $process
    if ($window.MainWindowTitle -ne "Scio — QuasarPunk Control Center") { throw $window.MainWindowTitle }
    $duplicate = Start-Process -FilePath $exe -WorkingDirectory $PSScriptRoot -PassThru
    try {
        $dialog = Wait-ScioWindow $duplicate
        if ($dialog.MainWindowTitle -ne "Error de Scio") { throw "Ventana duplicada." }
    } finally {
        Close-ScioWindow $duplicate $dialog
    }
    foreach ($path in "/salud", "/", "/static/icons/quasar.svg", "/static/icons/actions.svg",
                     "/static/icons/canopy.svg", "/static/css/scio.css", "/static/js/clock.js") {
        $code = curl.exe --noproxy "*" -s --max-time 10 -o NUL -w "%{http_code}" "http://127.0.0.1:8080$path"
        if ($code -ne "200") { throw "$path HTTP $code" }
    }
    $page = (curl.exe --noproxy "*" -fsS --max-time 10 http://127.0.0.1:8080/) -join "`n"
    foreach ($marker in "v0.2.0", "Windows", "PowerShell", "Procesador", "GiB", "/lanzar/files") {
        if (!$page.Contains($marker)) { throw "Falta $marker en el panel." }
    }
    $tree = Get-CimInstance Win32_Process
    $ids = @($process.Id, $window.Id)
    do {
        $children = @($tree | Where-Object { $_.ParentProcessId -in $ids -and $_.ProcessId -notin $ids })
        foreach ($child in $children) { $ids += $child.ProcessId }
    } while ($children.Count)
    if (!($tree | Where-Object { $_.ProcessId -in $ids -and $_.Name -eq "msedgewebview2.exe" })) {
        throw "Falta WebView2."
    }
} finally {
    Close-ScioWindow $process $window
}
if ($process.ExitCode -ne 0) { throw "Código de salida $($process.ExitCode)" }
$after = Get-ScioListener
if ($after.OwningProcess -ne $listener.OwningProcess) { throw "Cambió el dueño del puerto." }
if (Get-Process -Id $ids -ErrorAction SilentlyContinue) { throw "Quedan procesos activos." }
Write-Output "OK. Ventana, segunda apertura, recursos y cierre de $($ids.Count) procesos. Servidor previo = $ExistingServer"
