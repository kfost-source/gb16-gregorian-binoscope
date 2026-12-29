cd /root/w/r16; rm -f done22.txt
(GBW=/root/w/r16 GB_ARGS="in=/root/w/out8/GB16_Binocular_Telescope.FCStd out=/root/w/out9/GB16_Binocular_Telescope.FCStd mods=r22" timeout 1500 xvfb-run -a /root/w/mamba/envs/fc/bin/freecad apply_fc_gui.py > fc22.log 2>&1; echo fc $? >> done22.txt; cp apply_fc.log fc22a.log) &
sed "s#/root/w/base/#/root/w/out8/#;s#'r16','--save','/root/w/out/#'r22','--save','/root/w/out9/#" rb.py > rb22.py
timeout 900 /root/w/v/bin/python rb22.py > bl22.log 2>&1; echo bl $? >> done22.txt
wait
