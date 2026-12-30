import random, math, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
import numpy as np
D=os.path.dirname(os.path.abspath(__file__))+"/tex/"; os.makedirs(D,exist_ok=True)
ZH="/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"; IN="/usr/share/fonts/opentype/inter/Inter-%s.otf"
def F(s,p=None): return ImageFont.truetype(IN%p if p else ZH, int(s))
def zh(d,xy,t,s,fill,w=0,anchor="lm"): d.text(xy,t,font=F(s),fill=fill,stroke_width=w,stroke_fill=fill,anchor=anchor)
def en(d,xy,t,s,fill,p="Medium",anchor="lm"): d.text(xy,t,font=F(s,p),fill=fill,anchor=anchor)
def barcode(d,x,y,w,h,seed):
    r=random.Random(seed); cx=x
    while cx<x+w-4:
        b=r.choice([2,2,3,5]); d.rectangle([cx,y,cx+b-1,y+h],fill=(25,25,30)); cx+=b+r.choice([2,3,4,5])
P=16; L,W,T=105*P,55*P,21*P          # px
def motif(w,h,c1,c2,c3):
    """own artwork: layered moon-phase discs over a soft gradient"""
    im=Image.new("RGB",(w,h)); a=np.zeros((h,w,3),float)
    gx=np.linspace(0,1,w)[None,:,None]; gy=np.linspace(0,1,h)[:,None,None]
    t=np.clip(gx*.65+gy*.35,0,1); a=np.array(c1)*(1-t)+np.array(c2)*t
    im=Image.fromarray(a.astype("uint8")).convert("RGBA")
    for i in range(6):
        ov=Image.new("RGBA",(w,h),(0,0,0,0)); dd=ImageDraw.Draw(ov)
        r=h*(.62-.07*i); cx=w*(.12+.17*i); cy=h*(.72-.09*i)
        dd.ellipse([cx-r,cy-r,cx+r,cy+r],fill=tuple(c3)+(38+6*i,)); im=Image.alpha_composite(im,ov)
    return im.convert("RGB")
def face(dose,c1,c2,c3,ink,back=False):
    im=Image.new("RGB",(L,W),(250,250,248)); d=ImageDraw.Draw(im)
    if not back:
        mw=int(L*.36); m=motif(mw,W,c1,c2,c3); mask=Image.new("L",(mw,W),0); md=ImageDraw.Draw(mask)
        md.rectangle([0,0,mw-150,W],fill=255); md.ellipse([mw-420,-W*.35,mw,W*1.35],fill=255); im.paste(m,(0,0),mask)
        en(d,(80,W-150),dose,190,(255,255,255),"Bold"); en(d,(88+d.textlength(dose,font=F(190,"Bold")),W-122),"mg",96,(255,255,255),"SemiBold")
        x=int(L*.41)
        zh(d,(x,W*.33),"補佳樂",268,ink,7)
        zh(d,(x+6,W*.575),"戊酸雌二醇 膜衣錠",82,(70,72,84),1)
        en(d,(x+6,W*.70),"Estradiol Valerate Tablets",62,(110,112,124))
        d.rounded_rectangle([x+4,W*.80,x+300,W*.80+96],48,fill=ink); zh(d,(x+152,W*.80+47),"28 錠裝",58,(255,255,255),1,"mm")
        zh(d,(x+340,W*.80+47),"醫師處方藥品",52,(120,122,132))
    else:
        d.rectangle([0,0,L,120],fill=tuple(c1)); zh(d,(70,60),"補佳樂 "+dose+" mg",74,(255,255,255),2)
        for i,t in enumerate(["成分:每錠含戊酸雌二醇 "+dose+" 毫克","用法用量:請依醫師指示使用","貯存:30°C 以下,避光防潮","請放置於兒童無法取得之處","※ 本盒為 3D 場景示意包裝"]): zh(d,(70,220+i*104),t,54,(80,82,92))
        d.rectangle([L-620,W-420,L-60,W-60],fill=(255,255,255)); barcode(d,L-590,W-400,500,260,int(dose)); en(d,(L-340,W-95),"0 000000 00%s00%s"%(dose,dose),48,(40,40,45),anchor="mm")
    return im
def side(dose,c1,c2,ink):
    im=Image.new("RGB",(L,T),(250,250,248)); d=ImageDraw.Draw(im); d.rectangle([0,0,300,T],fill=tuple(c1))
    en(d,(150,T/2-22),dose,190,(255,255,255),"Bold","mm"); en(d,(150,T-58),"mg",60,(255,255,255),"SemiBold","mm")
    zh(d,(360,T/2-8),"補佳樂",190,ink,5); zh(d,(1010,T*.36),"戊酸雌二醇 膜衣錠",64,(80,82,92),1); en(d,(1010,T*.66),"Estradiol Valerate · 28",50,(120,122,132))
    d.rectangle([0,T-14,L,T],fill=tuple(c2)); return im
def end(dose,c1,c2,ink,seed):
    im=Image.new("RGB",(W,T),(250,250,248)); d=ImageDraw.Draw(im); d.rectangle([0,0,W,26],fill=tuple(c1))
    zh(d,(50,T*.40),"補佳樂",120,ink,3); en(d,(430,T*.41),dose+" mg",78,ink,"Bold")
    r=random.Random(seed); en(d,(54,T*.72),"LOT K%05d"%r.randrange(99999),44,(60,60,66)); en(d,(400,T*.72),"EXP 2029.0%d"%r.randrange(1,9),44,(60,60,66))
    d.line([(20,T-34),(W-20,T-34)],fill=(214,214,212),width=5); d.pieslice([W/2-70,T-70,W/2+70,T+60],180,360,outline=(205,205,204),width=5)
    return im
def atlas(dose,c1,c2,c3,ink,name):
    A=Image.new("RGB",(L,2*W+3*T),(250,250,248))
    A.paste(face(dose,c1,c2,c3,ink),(0,0)); A.paste(face(dose,c1,c2,c3,ink,True),(0,W)); A.paste(side(dose,c1,c2,ink),(0,2*W)); A.paste(side(dose,c1,c2,ink),(0,2*W+T))
    A.paste(end(dose,c1,c2,ink,1),(0,2*W+2*T)); A.paste(end(dose,c1,c2,ink,1).crop((0,0,L-W,T)),(W,2*W+2*T))
    A.save(D+name+".png"); print(name,A.size)
atlas("2",(92,170,214),(126,120,206),(255,255,255),(44,62,122),"box2")
atlas("1",(240,142,160),(246,178,140),(255,255,255),(150,46,84),"box1")
# carton print (front)
def carton(name,label,dose,col):
    r=random.Random(name); w,h=1200,900; im=Image.new("RGB",(w,h),(176,132,86)); n=np.asarray(im).astype(float)
    g=np.random.default_rng(3); n+=g.normal(0,4,(h,w,1)); n+=(np.sin(np.arange(w)/3.4)*2.2)[None,:,None]
    n+=np.asarray(Image.fromarray((g.random((9,12))*255).astype("uint8")).resize((w,h),3)).astype(float)[...,None]*.07-9
    im=Image.fromarray(np.clip(n,0,255).astype("uint8")); d=ImageDraw.Draw(im)
    if label:
        ink=(66,42,28); zh(d,(90,190),"補佳樂",210,ink,6); zh(d,(96,360),"戊酸雌二醇膜衣錠 %s mg"%dose,62,ink,1); zh(d,(96,450),"28 錠 × 200 盒",62,ink,1)
        for i,t in enumerate(["↑ 向上","小心輕放","怕濕"]):
            x=96+i*215; d.rounded_rectangle([x,560,x+190,640],12,outline=ink,width=6); zh(d,(x+95,600),t,44,ink,1,"mm")
        d.rectangle([760,440,1130,800],fill=(246,245,240)); d.rectangle([760,440,1130,500],fill=col); en(d,(945,470),"RX-%s%03d"%(dose,r.randrange(999)),40,(255,255,255),"Bold","mm"); barcode(d,790,520,310,150,name); en(d,(945,700),"K%05d / 2029.08"%r.randrange(99999),32,(40,40,40),anchor="mm"); zh(d,(945,755),"30°C 以下",38,(40,40,40),0,"mm")
    d.rectangle([0,h//2-3 if not label else h-3,w,h//2+3 if not label else h],fill=(120,86,54))
    im.save(D+name+".png")
carton("carton2",1,"2",(70,140,190)); carton("carton1",1,"1",(214,96,120)); carton("cartonp",0,"0",(0,0,0))
# location tags, aisle sign
for i in range(12):
    im=Image.new("RGB",(560,200),(255,214,40) if i%3 else (248,248,244)); d=ImageDraw.Draw(im); en(d,(30,72),"B%d-0%d-%d"%(3,1+i//4,1+i%4),92,(20,20,22),"Bold"); barcode(d,34,132,300,48,i); zh(d,(370,156),"補佳樂 %d"%(2-(i%2)),40,(20,20,22),1); im.save(D+"tag%d.png"%i)
im=Image.new("RGB",(900,560),(24,78,132)); d=ImageDraw.Draw(im); d.rounded_rectangle([18,18,882,542],26,outline=(255,255,255),width=8); en(d,(60,235),"B3",300,(255,255,255),"Bold"); zh(d,(500,200),"荷爾蒙",110,(255,255,255),3); zh(d,(500,340),"製劑區",110,(255,255,255),3); zh(d,(450,480),"輕拿輕放 · 先進先出",52,(190,215,240),0,"mm"); im.save(D+"sign.png")
# rack post (alpha slots)
im=Image.new("RGBA",(80,1000),(255,255,255,255)); d=ImageDraw.Draw(im)
for y in range(20,1000,50): d.rounded_rectangle([28,y,52,y+28],12,fill=(0,0,0,0))
im.save(D+"post.png")
# worn floor-line mask
g=np.random.default_rng(8); n=sum(np.asarray(Image.fromarray((g.random((k*8,k))*255).astype("uint8")).resize((256,2048),3)).astype(float)/255*a for k,a in((4,.35),(16,.35),(64,.3)))
Image.fromarray(np.clip((.70-n)*900+40,0,255).astype("uint8")).save(D+"wear.png")
# contact sheet
s=Image.new("RGB",(1700,1500),(120,120,120)); s.paste(Image.open(D+"box2.png").resize((840,1386)),(5,5)); s.paste(Image.open(D+"box1.png").resize((840,1386)),(855,5)); s.save(D+"_sheet.png")

# package leaflet
im=Image.new("RGB",(740,1000),(244,243,238)); d=ImageDraw.Draw(im); f=lambda s: ImageFont.truetype("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",s)
d.text((40,30),"補佳樂 使用說明",font=f(46),fill=(44,62,122),stroke_width=1,stroke_fill=(44,62,122)); y=110; r=random.Random(2)
for h in ["成分","適應症","用法用量","注意事項","保存方式"]:
    d.text((40,y),h,font=f(28),fill=(30,30,40)); y+=42
    for _ in range(r.randint(3,5)): d.rectangle([40,y,40+r.randint(420,650),y+6],fill=(150,150,156)); y+=22
    y+=18
im.save(D+"leaf.png")
