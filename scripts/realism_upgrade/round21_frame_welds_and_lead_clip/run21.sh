cd /root/w/r16; rm -f done21.txt
(GBW=/root/w/r16 GB_ARGS="in=/root/w/out7/GB16_Binocular_Telescope.FCStd out=/root/w/out8/GB16_Binocular_Telescope.FCStd mods=r21" timeout 1500 xvfb-run -a /root/w/mamba/envs/fc/bin/freecad apply_fc_gui.py > fc21.log 2>&1; echo fc $? >> done21.txt; cp apply_fc.log fc21a.log) &
sed "s#/root/w/base/#/root/w/out7/#;s#'r16','--save','/root/w/out/#'r21','--save','/root/w/out8/#" rb.py > rb21.py
timeout 900 /root/w/v/bin/python rb21.py > bl21.log 2>&1; echo bl $? >> done21.txt
wait
