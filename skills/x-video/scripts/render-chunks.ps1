# Render a frame range on the laptop in small chunks, at low priority, guarding free memory.
# Runs on the laptop in Windows PowerShell 5.1.
#
# Usage:
#   powershell -ExecutionPolicy Bypass -File render-chunks.ps1 -Blender <blender.exe> -Blend <final.blend>
#       -Script <render_final.py> -Start <first> -End <last> [-Out frames] [-Chunk 45] [-MinFreeGB 4.5]
#       [-Extra "--samples 16 --pct 25"]
#
# Each chunk is one Blender run: blender -b <Blend> --python <Script> -- --start A --end B --out <Out>
# The render script must skip frames that already exist, so a stopped run restarts where it left off.
# Before each chunk the script waits until MinFreeGB of memory is free. It stops at the first chunk
# that fails. Writes <blend folder>\logs\laptop-render.log and laptop-render.pid (this script's PID,
# removed at the end); the last log line is "LAPTOP RENDER FINISHED" or "LAPTOP RENDER FAILED".
param(
  [Parameter(Mandatory = $true)][string]$Blender,
  [Parameter(Mandatory = $true)][string]$Blend,
  [Parameter(Mandatory = $true)][string]$Script,
  [Parameter(Mandatory = $true)][int]$Start,
  [Parameter(Mandatory = $true)][int]$End,
  [string]$Out = "frames",
  [int]$Chunk = 45,
  [double]$MinFreeGB = 4.5,
  [string]$Extra = ""
)
$ErrorActionPreference = "Stop"
$Blend = (Resolve-Path $Blend).Path
$Script = (Resolve-Path $Script).Path
$dir = Split-Path $Blend
if (-not [System.IO.Path]::IsPathRooted($Out)) { $Out = Join-Path $dir $Out }  # relative -Out means next to the .blend, not the current folder
$logs = Join-Path $dir "logs"
New-Item -ItemType Directory -Force $logs | Out-Null
$log = Join-Path $logs "laptop-render.log"
$pidFile = Join-Path $logs "laptop-render.pid"
Set-Content -Path $pidFile -Value $PID -Encoding ascii

function Say([string]$text) {
  $line = "{0} {1}" -f (Get-Date -Format "yyyy-MM-ddTHH:mm:ss"), $text
  Add-Content -Path $log -Value $line -Encoding utf8
  Write-Output $line
}
function FreeGB { [math]::Round((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory / 1MB, 1) }

Say "LAPTOP RENDER START frames $Start-$End chunk $Chunk guard $MinFreeGB GB"
$failed = $false
for ($a = $Start; $a -le $End; $a += $Chunk) {
  $b = [math]::Min($a + $Chunk - 1, $End)
  while ((FreeGB) -lt $MinFreeGB) {
    Say "WAITING free memory $(FreeGB) GB is under $MinFreeGB GB"
    Start-Sleep -Seconds 60
  }
  $chunkLog = Join-Path $logs ("laptop-chunk-{0:D4}-{1:D4}.log" -f $a, $b)
  $argLine = "-b `"$Blend`" --python `"$Script`" -- --start $a --end $b --out `"$Out`" $Extra"
  $p = Start-Process -FilePath $Blender -ArgumentList $argLine -PassThru -WindowStyle Hidden `
    -RedirectStandardOutput $chunkLog -RedirectStandardError "$chunkLog.err"
  $null = $p.Handle   # PowerShell 5.1 loses the exit code unless the handle is read before the wait
  try { $p.PriorityClass = "BelowNormal" } catch {}
  Say "CHUNK $a-$b started (blender pid $($p.Id), free memory $(FreeGB) GB)"
  $p.WaitForExit()
  $text = Get-Content $chunkLog -Raw
  if ($p.ExitCode -ne 0 -or $text -notmatch "RENDER FINISHED") {
    Say "CHUNK $a-$b FAILED (exit $($p.ExitCode)); see $chunkLog"
    $failed = $true
    break
  }
  $device = ($text -split "`n" | Where-Object { $_ -match "^RENDER DEVICE" } | Select-Object -First 1)
  Say "CHUNK $a-$b done. $device"
}
Remove-Item $pidFile -ErrorAction SilentlyContinue
if ($failed) { Say "LAPTOP RENDER FAILED"; exit 1 }
Say "LAPTOP RENDER FINISHED frames $Start-$End"
