$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$out = Join-Path $root "local-media"
New-Item -ItemType Directory -Path $out -Force | Out-Null
$target = Join-Path $out "hanoi.webm"
if (!(Test-Path $target)) {
  Invoke-WebRequest -UserAgent "Micro-V2P/0.1 (class-project test clip)" -Uri "https://upload.wikimedia.org/wikipedia/commons/transcoded/c/c4/Hanoi_traffic.ogv/Hanoi_traffic.ogv.240p.vp9.webm" -OutFile $target
}
Get-Item $target | Select-Object Name,Length
