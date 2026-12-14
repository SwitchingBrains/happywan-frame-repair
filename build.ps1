param(
    [Parameter(Mandatory=$true)][string]$FFmpegDirectory,
    [string]$Python = "python"
)
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
$media = (Resolve-Path $FFmpegDirectory).Path
$ffmpeg = Join-Path $media "ffmpeg.exe"
$ffprobe = Join-Path $media "ffprobe.exe"
$license = Join-Path (Split-Path $media -Parent) "LICENSE"
foreach ($path in @($ffmpeg, $ffprobe, $license)) {
    if (!(Test-Path -LiteralPath $path -PathType Leaf)) { throw "Missing $path" }
}
$filters = & $ffmpeg -hide_banner -filters
if ($LASTEXITCODE -ne 0 -or !($filters -match "\bminterpolate\b")) {
    throw "FFmpeg must include minterpolate."
}
$encoders = & $ffmpeg -hide_banner -encoders
if ($LASTEXITCODE -ne 0 -or !($encoders -match "\blibx264\b")) {
    throw "FFmpeg must include libx264."
}
& $ffprobe -version | Out-Null
if ($LASTEXITCODE -ne 0) { throw "ffprobe could not start." }
& $Python -c "import struct, tkinter; assert struct.calcsize('P') == 8"
if ($LASTEXITCODE -ne 0) { throw "Use 64-bit Windows Python with Tk." }
& $Python -m PyInstaller --clean --noconfirm --onefile --windowed --noupx `
    --name HappyWanFrameRepair --add-binary "$ffmpeg;." --add-binary "$ffprobe;." `
    --add-data "$license;." app.py
if ($LASTEXITCODE -ne 0) { throw "PyInstaller build failed." }
