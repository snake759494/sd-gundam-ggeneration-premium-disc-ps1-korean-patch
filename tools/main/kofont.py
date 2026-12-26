"""kofont.py : 한글 16x15 1bpp 글리프 생성 (Krom 형식: 행당 2바이트 빅엔디언, MSB=왼쪽)"""
import numpy as np
from PIL import Image,ImageDraw,ImageFont
FONT='NanumSquareNeo-bRg.ttf'; SIZE=15; THR=110
def ks2350():
    out=[]
    for hi in range(0xb0,0xc9):
        for lo in range(0xa1,0xff):
            out.append(bytes([hi,lo]).decode('euc-kr'))
    return out
_f={}
def glyph(ch,font=FONT,size=SIZE,thr=THR,dx=0,dy=0):
    k=(font,size)
    if k not in _f: _f[k]=ImageFont.truetype(font,size)
    f=_f[k]
    im=Image.new('L',(32,32),0);d=ImageDraw.Draw(im)
    bb=d.textbbox((0,0),'가',font=f)  # 기준 상자
    ox=(16-(bb[2]-bb[0]))//2-bb[0]+dx; oy=(14-(bb[3]-bb[1]))//2-bb[1]+dy
    d.text((ox,oy),ch,font=f,fill=255)
    a=np.array(im)[:15,:16]>thr
    return a
def pack(a):
    out=bytearray()
    for r in range(15):
        w=0
        for c in range(16):
            if a[r,c]: w|=1<<(15-c)
        out+=w.to_bytes(2,'big')
    return bytes(out)
def sheet(chars,path,**kw):
    n=len(chars);cols=32;rows=(n+cols-1)//cols
    im=np.zeros((rows*16,cols*17),np.uint8)
    for i,ch in enumerate(chars):
        a=glyph(ch,**kw);r,c=divmod(i,cols);im[r*16:r*16+15,c*17:c*17+16]=a*255
    Image.fromarray(im).resize((cols*17*3,rows*16*3),Image.NEAREST).save(path)
if __name__=='__main__':
    import sys
    s='지온공국을명乗り한글패치테스트가나다라마바사아자차카타파하뷁똠방각하'
    for fn in ('NanumSquareNeo-aLt.ttf','NanumSquareNeo-bRg.ttf','SeoulHangangL.ttf'):
        for sz in (14,15,16):
            sheet([c for c in s if '가'<=c<='힣'],'work/fs_%s_%d.png'%(fn[:-4],sz),font=fn,size=sz)
