import sys,glob
from PIL import Image
o=sys.argv[1]; fs=sys.argv[2:]; n=2 if len(fs)<5 else 3; w=900 if n==2 else 700; h=w*3//4
im=Image.new("RGB",(n*w,((len(fs)+n-1)//n)*h))
for k,f in enumerate(fs): im.paste(Image.open(f).resize((w,h)),((k%n)*w,(k//n)*h))
im.save(o,quality=88)
