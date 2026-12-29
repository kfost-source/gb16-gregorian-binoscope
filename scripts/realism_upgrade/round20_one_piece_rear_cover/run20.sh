cd /root/w/r16; rm -f done20.txt
(GBW=/root/w/r16 GB_ARGS="in=/root/w/out6/GB16_Binocular_Telescope.FCStd out=/root/w/out7/GB16_Binocular_Telescope.FCStd mods=r20" timeout 900 xvfb-run -a /root/w/mamba/envs/fc/bin/freecad apply_fc_gui.py > fc20.log 2>&1; echo fc $? >> done20.txt; cp apply_fc.log fc20a.log) &
sed "s#/root/w/base/#/root/w/out6/#;s#'r16','--save','/root/w/out/#'r20','--save','/root/w/out7/#" rb.py > rb20.py
timeout 900 /root/w/v/bin/python rb20.py > bl20.log 2>&1; echo bl $? >> done20.txt
wait
