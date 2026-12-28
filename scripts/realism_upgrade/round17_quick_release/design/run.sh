cd /root/w/r16
(GBW=/root/w/r16 GB_ARGS="in=/root/w/base/GB16_Binocular_Telescope.FCStd out=/root/w/out/GB16_Binocular_Telescope.FCStd mods=r16" timeout 900 xvfb-run -a /root/w/mamba/envs/fc/bin/freecad apply_fc_gui.py > fc.log 2>&1; echo fc $? >> done.txt) &
(cat > rb.py <<'P'
import sys,bpy
bpy.ops.wm.open_mainfile(filepath='/root/w/base/GB16_Binocular_Telescope.blend')
sys.argv=['x','--','--mods','r16','--save','/root/w/out/GB16_Binocular_Telescope.blend'];__file__='/root/w/r16/apply_bl.py'
exec(compile(open(__file__).read(),__file__,'exec'))
P
timeout 900 /root/w/v/bin/python rb.py > bl.log 2>&1; echo bl $? >> done.txt) &
wait
