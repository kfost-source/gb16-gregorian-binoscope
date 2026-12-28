from math import *
g=9.81
print('--- masses'); mt=100.3; ma=12+8   # tube kg, arm kg incl drive
# 1 tube latch / lug
W=mt*g; side=W/2; Td=480e3 # Nmm dropping tube against the stop, all on one side
F=Td/60; A=18*40; print('lug flank pressure, drop %.0f N -> %.1f MPa (7075 bearing allowable ~250)'%(F,F/A))
up=F*(tan(radians(8.2))-.10); print('wedge-up from drop N',round(up))
P_=2500; lob_shear=pi*11**2/4; print('latch preload 2500 N; lobe root shear area ~ 11x7.8 = 86 mm2; 17-4PH shear yield ~ 590 MPa -> %.0f kN; bend of 11 mm shaft over 20 mm span'%(86*590/1000), 'stress MPa',round((P_+up)*6/(pi*11**3/32)))
print('handling: whole tube %.0f N hung on one unopened latch: bearing on lobe %.0f MPa'%(W,W/(14*4.5*.67)))
Tq=P_*(.1*5.5+.1*10+.05*10)/1000; print('lever torque Nm',round(Tq,1),'hand force at 100 mm N',round(Tq/.1))
# lug bolts 4 M8 12.9 r~31
print('lug M8 shear from drop N each',round(Td/31.5/4),'vs shear yield M8 12.9 (36.6mm2*.58*1080)=%.0f'%(36.6*.58*1080),'SF',round(36.6*.58*1080/(Td/31.5/4),2),' + 60 mm spigot')
print('spindle M6 10.9 r37: N each',round(Td/37/6),'SF',round(20.1*.58*900/(Td/37/6),2))
Fd=Td/80; print('stop dog M4 12.9 + key: key shear area 3 mm deep x 20: bearing',round(Fd/(3*20)),'MPa; dog force N',Fd)
q=400e3/80; print('service lock: 400 Nm -> %.0f N on 12 mm pin, double/single shear %.0f MPa'%(q,q/(pi*36)))
# 2 bearings
print('--- bearings: 6012 C0 23 kN; pair 21 mm apart; tube side load N',round(side),'overhang lug->pair 39 mm: outer reaction',round(side*(39+21)/21))
# 3 arm foot
wa=(mt/2+ma)*g; Mx=(mt/2*330+ma*200)*g; print('--- arm foot: down N',round(wa),'moment Nm (y-z)',round(Mx/1000))
Mdyn=Mx+480e3; b=130; print('drop case moment Nm',round(Mdyn/1000),'flank couple N',round(Mdyn/b),'pressure MPa on 16x33',round(Mdyn/b/(16*33),1))
# overturn about foot lower edge: lift at one end resisted by dovetail wedge(self-lock)+latch at y +75 ; weight helps
lift=Mdyn/ (150) - wa/2; print('lift at the rear flank in drop N',round(lift),'latch capacity: shaft 14/17.6 mm, lobe 12.4x14=174 mm2 shear ->kN',round(174*590/1000),'; preload 5000 N')
print('beam end bending from side load etc: solid 40 mm ends')
Tq=5000*(.1*8+.1*14+.04*14)/1000;print('arm lever torque Nm',round(Tq,1),'hand N at 0.14 m',round(Tq/.14))
# 4 legs
tot=259+100; R=tot*g/3*1.6; L=1250-(520-330)-0; Lm=(1250-330-(520-330)); print('--- leg: worst foot reaction N',round(R),'lever arm to socket mm',Lm)
M=R*Lm; print('socket moment Nm',round(M/1000),'couple over 85 mm N',round(M/85),'pressure MPa on 80x25',round(M/85/2000,1))
Tq=4000*(.1*7+.1*16)/1000;print('leg lever Nm',round(Tq,1),'N at .12',round(Tq/.12))
# cage
mc=22; print('--- cage: at alt 0 moment',mc*g*.45,'Nm couple over 0.51 m',round(mc*g*.45/.51),'N on 2 levers of 2000 N -> SF',round(4000/(mc*g*.45/.51),1))
