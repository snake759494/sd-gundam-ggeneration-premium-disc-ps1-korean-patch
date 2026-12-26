"""thumbs.py : 영상 고르기 화면의 작은 그림(MOVIE_1 #19~40)을 한글 영상 끝 화면에서 다시 만듦 → work/thumb/*.raw
   원본 영상의 같은 프레임과 견주어 달라진 화소만, 원래 팔레트 색으로 바꾼다."""
import sys,os;sys.path.insert(0,'tools')
import numpy as np,cv2,images as G,mvsheet as S,mov,movtext
from PIL import Image
from concurrent.futures import ProcessPoolExecutor
FR=dict(zip(['OPEN_D','GM_END']+['CM_%02d'%i for i in range(1,21)],[551,100,212,224,224,220,223,224,224,204,200,224,223,206,205,203,197,224,204,212,224,224]))
def rgb(v): return np.stack([(v>>s&31)*255//31 for s in(0,5,10)],-1).astype(np.float32)
def one(k):
    n=list(FR)[k];f=FR[n];v=G.load('MOVIE_1_%02d'%(19+k));T=rgb(v);h,w=v.shape
    ev=[e for e in movtext.EV[n] if e['box']];new=mov.process(n,ev,only={f})[0].get(f)
    if new is None: return n,T,None,0
    for i,x,hh,b in S.frames(n):
        if i==f: old=S.pic(hh,b);break
    H,W=old.shape[:2];new=new[:H,:W];g=lambda a:cv2.cvtColor(a.astype(np.float32)/255,cv2.COLOR_RGB2GRAY)
    M=np.array([[W/w,0,0],[0,H/h,0]],np.float32)
    ow=cv2.GaussianBlur(old,(0,0),1.1);_,M=cv2.findTransformECC(g(T),g(ow),M,cv2.MOTION_AFFINE,(3,200,1e-6),None,5)
    q=lambda a:cv2.warpAffine(cv2.GaussianBlur(a,(0,0),.6),M,(w,h),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
    a,b=q(old),q(new);m=np.abs(a-b).max(2)>12
    pal=np.unique(v);P=rgb(pal);u=v.copy();d=((b[m][:,None]-P[None])**2).sum(2);u[m]=pal[d.argmin(1)]
    os.makedirs('work/thumb',exist_ok=True);open('work/thumb/MOVIE_1_%02d.raw'%(19+k),'wb').write(G.save('MOVIE_1_%02d'%(19+k),u));return n,T,rgb(u),int(m.sum())
if __name__=='__main__':
    O=Image.new('RGB',(1640,1200))
    with ProcessPoolExecutor(4) as X:
        for k,(n,T,u,c) in enumerate(X.map(one,range(22))):
            print(n,c,end=' | ');x,y=k%5*328,k//5*240
            z=lambda a:Image.fromarray(a.astype(np.uint8)).resize((160,118),0)
            O.paste(z(T),(x,y))
            if u is not None: O.paste(z(u),(x+162,y))
    O.save('work/s/th.png')
