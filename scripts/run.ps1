# Rebuild the GB-16 scene and/or render views.
#   .\scripts\run.ps1 -Build
#   .\scripts\run.ps1 -Jobs "cam=Cam_Hero;w=2400;h=3000;spp=600"
#   .\scripts\run.ps1 -Verify
# Blender 5.3 or newer is needed. Pass -Blender <path to blender.exe> if it is not found automatically.
param(
    [switch]$Build,
    [switch]$Verify,
    [string]$Out = "",
    [string[]]$Jobs = @(),
    [string]$Blender = ""
)
$proj = Split-Path -Parent $PSScriptRoot
if (-not $Out) { $Out = Join-Path $proj "renders" }
# Blender resolves a relative output path against the drive root, not the current folder: make it absolute here
if (-not [IO.Path]::IsPathRooted($Out)) { $Out = Join-Path (Get-Location).Path $Out }
if (-not $Blender) {
    $cands = @()
    $cmd = Get-Command blender -ErrorAction SilentlyContinue
    if ($cmd) { $cands += $cmd.Source }
    $cands += Get-ChildItem "C:\Program Files\Blender Foundation" -Filter blender.exe -Recurse -ErrorAction SilentlyContinue | Sort-Object FullName -Descending | ForEach-Object { $_.FullName }
    $cands += Get-ChildItem "$env:TEMP\claude" -Filter blender.exe -Recurse -Depth 6 -ErrorAction SilentlyContinue | ForEach-Object { $_.FullName }
    $Blender = $cands | Where-Object { $_ -and (Test-Path $_) } | Select-Object -First 1
}
if (-not $Blender) { throw "blender.exe not found; install Blender 5.3+ or pass -Blender <path>" }
$filter = "Error|Traceback|File ""|line \d+|\[mass\]|\[geom\]|\[mount\]|\[scene\]|\[done\]|\[render\]|\[warn\]|\[check\]|Telescope|blocked|Worst|Unexpected|Exception"
if ($Build) {
    # 1) optical design and ray trace -> design/optical_design.json   2) build the scene from it
    & $Blender -b --factory-startup --python "$PSScriptRoot\optics_design.py" -- "$proj\design" 2>&1 | Out-Null
    $r = & $Blender -b --factory-startup --python "$PSScriptRoot\gb16_build.py" -- $proj 2>&1 | Out-String -Width 500
    ($r -split "`n" | Where-Object { $_ -match $filter } | Select-Object -First 70) -join "`n"
}
if ($Verify) {
    $r = & $Blender -b "$proj\model\GB16_Binocular_Telescope.blend" --python "$PSScriptRoot\verify_model.py" -- $proj 2>&1 | Out-String -Width 500
    ($r -split "`n" | Where-Object { $_ -match $filter } | Select-Object -First 60) -join "`n"
    $r = & $Blender -b "$proj\model\GB16_Binocular_Telescope.blend" --python "$PSScriptRoot\check_mechanics.py" -- $proj 2>&1 | Out-String -Width 500
    ($r -split "`n" | Where-Object { $_ -match $filter } | Select-Object -First 80) -join "`n"
    $r = & $Blender -b "$proj\model\GB16_Binocular_Telescope.blend" --python "$PSScriptRoot\check_cad_match.py" -- $proj 2>&1 | Out-String -Width 500
    ($r -split "`n" | Where-Object { $_ -match $filter } | Select-Object -First 60) -join "`n"
}
if ($Jobs.Count -gt 0) {
    $a = @("-b", "$proj\model\GB16_Binocular_Telescope.blend", "--python", "$PSScriptRoot\gb16_render.py", "--", $Out) + $Jobs
    $r = & $Blender @a 2>&1 | Out-String -Width 500
    ($r -split "`n" | Where-Object { $_ -match $filter } | Select-Object -First 40) -join "`n"
}
