src=open('/root/w/scripts/rc4.py').read().replace("P=[np.load('/root/w/rc/%s.npz'%n) for n in('cover','trim','Rear_Cover_Trim_Finger')]","P=[np.load('/root/w/r16/mods/r20/%s.npz'%n) for n in('Rear_Cover','Rear_Cover_Trim_Window')]+[np.load('/root/w/rc/Rear_Cover_Trim_Finger.npz')]").replace('range(10,190,5)','range(10,190,10)')
exec(src)
