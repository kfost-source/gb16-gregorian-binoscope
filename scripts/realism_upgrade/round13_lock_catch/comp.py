from PIL import Image,ImageDraw,ImageFont
F=lambda s:ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf",s)
W=Image.new("RGB",(3200,2400+0)); d=ImageDraw.Draw(W)
for i,(n,t) in enumerate((("1_open","Open: knob out, white line up. The motors can run."),("2_locked","Locked: pushed in, a quarter turn to the right until it clicks."),("1_open_inside","Open, block and arm hidden: the guide screw sits at the end of the slot, so the pin cannot come out."),("2_locked_inside","Locked: the screw sits in the crosswise part of the slot, so the pin cannot slide back."))):
    x,y=(i%2)*1600,(i//2)*1200; W.paste(Image.open("pv2/%s.jpg"%n),(x,y)); f=F(31); w=d.textlength(t,font=f); d.rectangle([x,y+1130,x+1600,y+1200],fill=(245,245,242)); d.text((x+800-w/2,y+1143),t,font=f,fill=(20,20,20))
W.save("lock_catch.png")
