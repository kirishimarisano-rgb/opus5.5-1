import sys,numpy as np
from PIL import Image, ImageFilter
for f in sys.argv[1:]:
    im=Image.open(f).convert("RGB"); a=np.asarray(im).astype(np.float32)/255; h,w,_=a.shape
    hot=np.clip((a.min(2,keepdims=True)-.86)/.14,0,1)*a; g=np.zeros_like(a); sm=Image.fromarray((hot*255).astype("uint8")).resize((w//4,h//4),Image.BOX)
    for r,k in((w/900,.16),(w/220,.13),(w/70,.10)): g+=np.asarray(sm.filter(ImageFilter.GaussianBlur(r)).resize((w,h),Image.BICUBIC)).astype(np.float32)/255*k
    a=1-(1-a)*(1-np.clip(g*np.array([1.,.93,.84]),0,1))
    y,x=np.mgrid[0:h,0:w]; d=((x/w-.5)**2*1.1+(y/h-.5)**2)*2; a*=(1-.30*np.clip(d,0,1)**1.3)[...,None]
    l=a.mean(2,keepdims=True); a=l+(a-l)*1.10; a+=np.random.default_rng(1).normal(0,.0085,(h,w,1))*(1-.6*l)
    Image.fromarray((np.clip(a,0,1)*255+.5).astype("uint8")).save(f.replace(".png","_f.png"))
