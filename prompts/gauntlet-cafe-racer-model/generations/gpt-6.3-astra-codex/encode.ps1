param([string]$Ffmpeg = 'ffmpeg', [string]$Ffprobe = 'ffprobe')
$ErrorActionPreference = 'Stop'
Push-Location -LiteralPath $PSScriptRoot
try {
    $frameCount = (Get-ChildItem -LiteralPath frames -Filter 'turn-????.png' -File).Count
    if ($frameCount -ne 360) { throw "Need 360 rendered frames, found $frameCount" }
    & $Ffmpeg -hide_banner -y -loglevel error -framerate 30 -start_number 1 -i 'frames/turn-%04d.png' -f lavfi -i 'anullsrc=channel_layout=stereo:sample_rate=48000' -map 0:v:0 -map 1:a:0 -t 12 -vf 'scale=iw:ih:out_color_matrix=bt709:out_range=tv,format=yuv420p' -c:v libx264 -threads 4 -crf 15 -preset slow -profile:v high -pix_fmt yuv420p -g 60 -r 30 -color_primaries bt709 -color_trc bt709 -colorspace bt709 -c:a aac -b:a 96k -ar 48000 -ac 2 -movflags +faststart turntable.mp4
    if ($LASTEXITCODE -ne 0) { throw 'Encoding error' }
    & $Ffprobe -v error -count_frames -show_entries 'format=duration,size:stream=codec_name,pix_fmt,width,height,r_frame_rate,nb_read_frames,duration,sample_rate,channels,color_space' -of json turntable.mp4 | Set-Content -LiteralPath 'probe.json' -Encoding ascii
    if ($LASTEXITCODE -ne 0) { throw 'Probe error' }
    $probe=Get-Content -Raw probe.json | ConvertFrom-Json
    $v=$probe.streams[0]
    $a=$probe.streams[1]
    if ($v.width -ne 1080 -or $v.height -ne 1350 -or $v.codec_name -ne 'h264' -or $v.pix_fmt -ne 'yuv420p' -or $v.r_frame_rate -ne '30/1' -or $v.nb_read_frames -ne 360 -or [double]$v.duration -ne 12 -or $a.codec_name -ne 'aac' -or [double]$a.duration -ne 12) { throw 'Format mismatch' }
    & $Ffmpeg -hide_banner -loglevel error -xerror -i turntable.mp4 -f null -
    if ($LASTEXITCODE -ne 0) { throw 'Decode error' }
    Get-Content -LiteralPath probe.json
}
finally {
    Pop-Location
}

