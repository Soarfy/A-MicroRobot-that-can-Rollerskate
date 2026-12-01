$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$simPython = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $simPython)) {
    throw 'Simulation environment missing. Create .venv and install requirements-sim.txt first.'
}
$env:PYTHONPATH = Join-Path $PSScriptRoot 'src'
& $simPython -u src/sim/sim_main.py --walk @args
exit $LASTEXITCODE
