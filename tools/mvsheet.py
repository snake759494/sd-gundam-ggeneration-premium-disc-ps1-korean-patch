"""mvsheet.py 이름 시작 끝 간격 [가로폭 줄수 bin] : 영상 프레임 모아 보기 → work/s/mv_이름.png"""
import sys;sys.path.insert(0,'tools')
from iso0 import Disc,src
import movsub2 as M,mfast as X,numpy as np
from PIL import Image,ImageDraw
def frames(n,p=None):
    J={k.split('/')[-1][:-4]:(l,s//2048) for k,l,s in Disc(src()).walk() if k.endswith('.STR')}
    with open(p or src(),'rb') as f:
        for i,(x,h,b) in enumerate(M.frame_sectors(f,*J[n])): yield i,x,h,b
def pic(h,b):
    w,v=h['w'],h['h'];W=(w+15)//16*16;V=(v+15)//16*16
    q,o=X.decode(b,W*V//256*6);return X.image(o,q,W,V)[:v,:w]
def sheet(n,a=0,z=9999,st=15,w=240,c=8,p=None,out=None):
    I=[]
    for i,x,h,b in frames(n,p):
        if i<a or i>=z or (i-a)%st: continue
        im=Image.fromarray(pic(h,b));im=im.resize((w,w*im.height//im.width));ImageDraw.Draw(im).text((2,2),str(i),fill=(255,255,0));I.append(im)
    H=I[0].height;S=Image.new('RGB',(w*c,H*((len(I)+c-1)//c)))
    for k,i in enumerate(I): S.paste(i,(k%c*w,k//c*H))
    S.save('work/s/%s.png'%(out or 'mv_'+n));print(n,len(I))
if __name__=='__main__': sheet(sys.argv[1],*map(int,sys.argv[2:7]),*sys.argv[7:])
