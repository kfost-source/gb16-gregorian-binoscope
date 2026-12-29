cd /root/w/r16; rm -f done19.txt
(GBW=/root/w/r16 GB_ARGS="in=/root/w/out5/GB16_Binocular_Telescope.FCStd out=/root/w/out6/GB16_Binocular_Telescope.FCStd mods=r19,r19x" timeout 900 xvfb-run -a /root/w/mamba/envs/fc/bin/freecad apply_fc_gui.py > fc19.log 2>&1; echo fc $? >> done19.txt; cp apply_fc.log fc19a.log) &
sed "s#/root/w/base/#/root/w/out5/#;s#'r16','--save','/root/w/out/#'r19,r19x','--save','/root/w/out6/#" rb.py > rb19.py
timeout 900 /root/w/v/bin/python rb19.py > bl19.log 2>&1; echo bl $? >> done19.txt
wait
