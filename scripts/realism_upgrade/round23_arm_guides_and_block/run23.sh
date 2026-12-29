cd /root/w/r16; rm -f done23.txt
(GBW=/root/w/r16 GB_ARGS="in=/root/w/out9/GB16_Binocular_Telescope.FCStd out=/root/w/out10/GB16_Binocular_Telescope.FCStd mods=r23" timeout 1500 xvfb-run -a /root/w/mamba/envs/fc/bin/freecad apply_fc_gui.py > fc23.log 2>&1; echo fc $? >> done23.txt; cp apply_fc.log fc23a.log) &
sed "s#/root/w/base/#/root/w/out9/#;s#'r16','--save','/root/w/out/#'r23','--save','/root/w/out10/#" rb.py > rb23.py
timeout 900 /root/w/v/bin/python rb23.py > bl23.log 2>&1; echo bl $? >> done23.txt
wait
