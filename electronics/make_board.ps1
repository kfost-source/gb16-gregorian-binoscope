# make_board.ps1 -- the controller board from circuit script to manufacturing files, with KiCad 10.
#
#   powershell -File electronics\make_board.ps1 [-KiCad <folder with kicad-cli.exe>] [-NoFab]
#
#   1 gb16_controller.py   circuit, rule check, parts list, places                 -> out\
#   2 kicad_board.py build KiCad project with library footprints and planes        -> kicad\
#   3 gb16_router.py       tracks and vias                                         -> kicad\routes.json
#   4 kicad_board.py route tracks into the board, planes filled                    -> kicad\GB16_Controller_P1.kicad_pcb
#   5 kicad-cli pcb drc    KiCad's design-rule check                               -> kicad\drc.rpt, drc.json
#   6 kicad-cli pcb export Gerbers, drill, placement, STEP, plots, pictures        -> kicad\fab\, kicad\plots\
param([string]$KiCad = "$env:LOCALAPPDATA\Programs\KiCad\10.0\bin", [switch]$NoFab)
$ErrorActionPreference = "Stop"
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$py = Join-Path $KiCad "python.exe"; $cli = Join-Path $KiCad "kicad-cli.exe"
$prj = Join-Path $here "kicad"; $pcb = Join-Path $prj "GB16_Controller_P1.kicad_pcb"
function Step($name, [scriptblock]$run) { Write-Host "== $name"; & $run; if ($LASTEXITCODE -ne 0) { throw "$name failed (exit $LASTEXITCODE)" } }
Step "circuit" { & $py (Join-Path $here "gb16_controller.py") | Select-Object -Last 1 }
Step "KiCad project" { $o = & $py (Join-Path $here "kicad_board.py") build; $o | Select-Object -First 3 }
# The safety loop (December 2026) was added to a routed board: the router starts from the tracks of that board and lays only what changed.
$env:GB16_ROUTE_FROM = Join-Path $prj "routes_before_safety_loop.json"; $env:GB16_ROUTE_NEW = "U9,U10,Q12,R50,R51,R52,R53,R54,R55,C31,C32,C33,D39"
$env:GB16_ROUTE_AFRESH = "AZ_EN,ALT_EN"; $env:GB16_ROUTE_TURNS = "40"; $env:GB16_ROUTE_SEED = "3"
Step "router" { & $py (Join-Path $here "gb16_router.py") }
Step "tracks into the board" { & $py (Join-Path $here "kicad_board.py") route }
Write-Host "== design-rule check"
& $cli pcb drc --severity-all --all-track-errors --format report -o (Join-Path $prj "drc.rpt") $pcb
& $cli pcb drc --severity-all --all-track-errors --format json -o (Join-Path $prj "drc.json") $pcb | Out-Null
$d = Get-Content (Join-Path $prj "drc.json") -Raw | ConvertFrom-Json
$err = @($d.violations | Where-Object { $_.severity -eq "error" }).Count
$warn = @($d.violations | Where-Object { $_.severity -eq "warning" }).Count
$unc = @($d.unconnected_items).Count
Write-Host ("DRC: {0} errors, {1} warnings, {2} unconnected" -f $err, $warn, $unc)
if (-not $NoFab) {
    $fab = Join-Path $prj "fab"; $plots = Join-Path $prj "plots"
    New-Item -ItemType Directory -Force $fab, $plots | Out-Null
    Get-ChildItem $fab -File | Remove-Item -Force -Confirm:$false
    Step "Gerbers" { & $cli pcb export gerbers -o ($fab + "/") --layers "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts" --subtract-soldermask --use-drill-file-origin $pcb | Select-Object -Last 1 }
    Step "drill files" { & $cli pcb export drill -o ($fab + "/") --format excellon --drill-origin plot --excellon-separate-th --generate-map --map-format pdf $pcb | Select-Object -Last 1 }
    Step "placement file" { & $cli pcb export pos -o (Join-Path $fab "GB16_Controller_P1-pos.csv") --format csv --units mm --side both --use-drill-file-origin --exclude-dnp $pcb | Select-Object -Last 1 }
    Step "netlist for the bare-board test" { & $cli pcb export ipcd356 -o (Join-Path $fab "GB16_Controller_P1.d356") $pcb | Select-Object -Last 1 }
    Step "STEP model" { & $cli pcb export step -o (Join-Path $prj "GB16_Controller_P1.step") --force --drill-origin --subst-models --no-dnp $pcb | Select-Object -Last 1 }
    foreach ($p in @(@("copper_top", "F.Cu,Edge.Cuts"), @("copper_bottom", "B.Cu,Edge.Cuts"), @("plane_ground", "In1.Cu,Edge.Cuts"), @("plane_power", "In2.Cu,Edge.Cuts"),
                     @("assembly_top", "F.Fab,F.SilkS,Edge.Cuts"))) {
        Step ("plot " + $p[0]) { & $cli pcb export pdf -o (Join-Path $plots ($p[0] + ".pdf")) --layers $p[1] --black-and-white --mode-single $pcb | Select-Object -Last 1 }
    }
    Step "picture, top" { & $cli pcb render -o (Join-Path $plots "board_top.png") --side top -w 2400 -h 1800 --quality high --background opaque $pcb | Select-Object -Last 1 }
    Step "picture, oblique" { & $cli pcb render -o (Join-Path $plots "board_oblique.png") --side top -w 2400 -h 1600 --quality high --background opaque --perspective --rotate "-50,0,25" --zoom 0.85 $pcb | Select-Object -Last 1 }
}
if ($err -gt 0 -or $unc -gt 0) { exit 1 }
