"""Battery size: two full nights plus 30 % for accessories. Loads from docs/Control_System.md section 6."""
H=12.0                      # h, a full night (long winter night)
P_track=31.0                # W at 24 V, tracking with every heater on
slew=(98-31)*0.5            # Wh per night: half an hour of slewing at the largest load
col=120*10/60               # Wh per night: ten minutes of lifting column (5 A at 24 V)
dc=H*P_track+slew+col
eta=0.87                    # adaptor at light load [EST]
ac=dc/eta
idle=15*H                   # inverter kept on, 15 W (upper maker figure for a 2 kWh unit)
inv=0.90                    # inverter efficiency at light load [EST]
night=ac/inv+idle
two=2*night; need=1.3*two
print("dc per night %.0f Wh, from the cells per night %.0f Wh, two nights %.0f Wh, +30%% %.0f Wh"%(dc,night,two,need))
for cap in(2048,): print(cap,"Wh: at 25 C margin %.0f%%, at 0 C (90 %% usable, EST) %.0f Wh = %.2f nights, reserve over two nights %.0f %%"%(100*(cap/need-1),cap*.9,cap*.9/night,100*(cap*.9/two-1)))
