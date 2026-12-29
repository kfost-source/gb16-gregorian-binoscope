cd /root/w/r16
(GBW=/root/w/r16 GB_ARGS="in=/root/w/out2/GB16_Binocular_Telescope.FCStd out=/root/w/out3/GB16_Binocular_Telescope.FCStd mods=r18" timeout 900 xvfb-run -a /root/w/mamba/envs/fc/bin/freecad apply_fc_gui.py > fc18.log 2>&1; echo fc $? >> done18.txt) &
sed "s#/root/w/base/#/root/w/out2/#;s#'r16','--save','/root/w/out/#'r18','--save','/root/w/out3/#" rb.py > rb18.py
timeout 900 /root/w/v/bin/python rb18.py > bl18.log 2>&1; echo bl $? >> done18.txt
wait
