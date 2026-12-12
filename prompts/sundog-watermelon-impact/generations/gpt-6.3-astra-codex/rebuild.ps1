[CmdletBinding()]
param (
    [string]$Blender = "blender",
    [string]$Python = "python",
    [int]$Samples = 48,
    [switch]$Preview,
    [switch]$Resume
)
$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $PSScriptRoot
function Invoke-PythonStage {
    param([string[]]$Parts)
    & $Python @Parts
    if ($LASTEXITCODE -ne 0) { throw "Python stage failed $Parts" }
}
function Invoke-PlateRender {
    param([string]$Batch)
    $process = Start-Process -FilePath $Blender -WorkingDirectory $PSScriptRoot -ArgumentList "-b --factory-startup -t 4 --python-exit-code 1 -P cinema.py -- $Batch" -WindowStyle Hidden -PassThru -RedirectStandardOutput 'render.log' -RedirectStandardError 'render.err'
    $process.PriorityClass = 'BelowNormal'
    while (-not $process.WaitForExit(30000)) { Get-Content -LiteralPath 'render.log' -Tail 1 }
    $process.Refresh()
    if ($process.ExitCode -ne 0) { throw 'Render failed. Check render.err and render.log.' }
}
Invoke-PythonStage -Parts @('study.py')
Invoke-PythonStage -Parts @('cook.py')
Invoke-PythonStage -Parts @('inspect_cache.py')
Invoke-PythonStage -Parts @('foley.py')
if ($Preview) {
    Invoke-PlateRender -Batch '--out proxy --size 184 --samples 1 --frames 1-600 --preview'
    Invoke-PythonStage -Parts @('finish.py','proxy','rushes')
    Invoke-PythonStage -Parts @('deliver.py','rushes','preview.mp4','--preview')
} else {
    $extra = if ($Resume) { ' --skip' } else { '' }
    Invoke-PlateRender -Batch "--out plates --size 1080 --samples $Samples --frames 1-600$extra"
    Invoke-PythonStage -Parts @('finish.py','plates','master')
    Invoke-PythonStage -Parts @('deliver.py','master','final.mp4')
}

