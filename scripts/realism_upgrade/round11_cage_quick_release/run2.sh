R=$(pwd -W); FC="/c/Programs/FreeCAD 26.3/bin/freecadcmd.exe"; BL="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
rm -f chk.log cmp.log sw.log path.log DONE cmp_fc.json
(GBW=$R MSYS_NO_PATHCONV=1 QT_QPA_PLATFORM=offscreen GB_ARGS="in=$R/in.FCStd out=$R/out/fc.FCStd mods=cage,cam" timeout 600 "/c/Programs/FreeCAD 26.3/bin/freecad.exe" "$R/apply_fc_gui.py" >/dev/null 2>&1; timeout 1200 "$FC" chk.py > chk.log 2>&1) &
(timeout 300 "$BL" -b in.blend --python apply_bl.py -- --mods cage,cam --save "$R/out/bl.blend" > bl.log 2>&1; TAG=new GBW=$R timeout 600 "$BL" -b out/bl.blend --python sweep.py > sw.log 2>&1) &
(GB_EXT=ext timeout 400 "$FC" path.py > path.log 2>&1) &
(for i in 0 1 2 3 4 5; do GB_SHARD=$i/6 GB_EXT=ext timeout 700 "$FC" ovl.py > ov$i.log 2>&1 & done; wait) &
wait; timeout 200 "$BL" -b out/bl.blend --python cmp3.py > cmp.log 2>&1; touch DONE
