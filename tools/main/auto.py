"""auto.py 포트 상태 이름 턴수 [초한도] : start→PASS 로 턴을 넘기며 대화창·새 화면만 모음 → work/s/이름.png, 끝 상태 저장 이름.st"""
import sys,os,time,numpy as np;sys.path.insert(0,'tools')
from emu import Emu
from q import norm
from PIL import Image
P=int(sys.argv[1]);e=Emu(P);nm=sys.argv[3];N=int(sys.argv[4]);LIM=float(sys.argv[5]) if len(sys.argv)>5 else 55
if sys.argv[2]!='-': e(cmd='load',path=os.path.abspath('work/s/%s.st'%sys.argv[2]));e.run(30)
wn=st=0;I=[];K=[];t0=time.time()
def pic():
    p='work/s/_%d.png'%P;e.shot(p);return norm(p)
def keep(i):
    a=np.asarray(i.resize((44,30),Image.BOX)).astype(int)
    if a.mean()<4: return
    if any(np.abs(a-b).mean()<7 for b in K[-25:]): return
    K.append(a);I.append(i)
def box(i):     # 대화창(위 y6~72 / 아래 y166~230)의 청록 이름줄
    a=np.asarray(i).astype(int)
    return any(((a[y0:y1,100:300,2]>85)&(a[y0:y1,100:300,1]>70)&(a[y0:y1,100:300,0]<75)).sum()>250 for y0,y1 in((8,30),(166,190)))
def win(i):
    a=np.asarray(i).astype(int);return ((a[...,1]>110)&(a[...,0]<70)&(a[...,2]<70)).sum()>120
def bars(i):
    a=np.asarray(i);return a[2:36,20:330].max()<14 and a[204:236,20:330].max()<14 and a[60:180].mean()>12
if os.environ.get('SETUP'):      # 스테이지 시작 직후: 본거지 메뉴에서 나와 전투 연출 끄기
    for b,w in(('b',60),('b',60),('b',60),('up',40),('a',900)): e.tap(b,4,w)
    e.tap('start',4,40)
    for b in('down',)*4: e.tap(b,4,14)
    e.tap('a',4,30);keep(pic());e.tap('b',4,40)
    K.clear()
for t in range(N):
    for b,w in(('start',40),('a',40),('a',60)): e.tap(b,4,w)
    keep(pic());q=0
    while time.time()-t0<LIM:
        i=pic();
        if box(i):
            e.run(60);i=pic();e.tap('a',4,24);q=0
            if not I or np.abs(np.asarray(i).astype(int)-np.asarray(I[-1]).astype(int))[8:].mean()>2.5: I.append(i)
        elif bars(i): keep(i);e.tap('start',4,60);q=0
        elif win(i):
            keep(i);q=0;wn+=1
            st+=1
            for b in (['a'],['b'],['down','a'],['a'])[wn%4] if st<7 else (['b'],['down'],['down'],['a'],['a'])[st%5]: e.tap(b,4,24 if st<7 else 50)
        else: st=0
        if win(i): pass
        elif not box(i) and not bars(i): keep(i);e.tap('b',4,56);q+=1
        if q>22: break
    if time.time()-t0>=LIM: break
e(cmd='save',path=os.path.abspath('work/s/%s.st'%nm))
c=8;w,h=262,180;S=Image.new('RGB',(w*c,h*((len(I)+c-1)//c)))
for k,i in enumerate(I): S.paste(i.resize((w,h),Image.LANCZOS),(k%c*w,k//c*h))
S.save('work/s/%s.png'%nm);print(nm,len(I),'턴',t+1,round(time.time()-t0))
