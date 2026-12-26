"""mov.py [이름…] : 영상 한글화. 화면에 박힌 글자는 그 획만 지우고(주변 색으로 메움) 같은 자리에 한글을 그리며,
   음성은 작은 자막으로 넣는다. 원래 섹터 수 그대로 다시 압축 → work/new/<이름>.str (2352바이트 섹터)
   사건 E(f0,f1,box=,key=,ref=,items=[T(...)]) : 나타남·사라짐의 진하기는 기준 프레임과 견주어 자동으로 잰다."""
import sys,os,struct;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont
from scipy.ndimage import binary_dilation
import movsub2 as M,mfast as X,isow
from iso0 import Disc,src
PF={'g7':('work/galmuri/Galmuri7.ttf',8),'g9':('work/galmuri/Galmuri9.ttf',10),'g11':('work/galmuri/Galmuri11.ttf',12),'g11b':('work/galmuri/Galmuri11-Bold.ttf',12),'g11c':('work/galmuri/Galmuri11-Condensed.ttf',12),'g14':('work/galmuri/Galmuri14.ttf',15)}
AF={'hv':'../NanumSquareNeo-eHv.ttf','eb':'../NanumSquareNeo-dEb.ttf','bd':'../NanumSquareNeo-cBd.ttf','rg':'../NanumSquareNeo-bRg.ttf','my':'../SeoulHangangEB.ttf','mb':'../SeoulHangangB.ttf'}
def T(t,x,y,font='g11',size=0,col=(255,255,255),an='m',ol=1,oc=(0,0,0),v=0,skew=0,tr=0,box=None,grad=None,op=1.,oa=1.,keys=None,clip=None,sh=0):
    """x,y: 가운데(an='l' 이면 왼쪽), y 는 세로 가운데. v: 세로쓰기 글자 간격. box: (x0,y0,x1,y1)에 늘려 맞춤(원본이 늘어나는 글자일 때만)
       keys: [(프레임,x,y,크기배율)] 움직이는 글자. grad: [(위치0~1,색)] 세로 색 변화"""
    return dict(t=t,x=x,y=y,font=font,size=size,col=col,an=an,ol=ol,oc=oc,v=v,skew=skew,tr=tr,box=box,grad=grad,op=op,oa=oa,keys=keys,clip=clip,sh=sh)
def E(f0,f1,box=None,key='w',ref=None,items=(),dil=2,a=None,self_=0,occl=0,allow=None,thr=None,erase=1,fill=None,amin=.08,snap=0):
    return dict(f0=f0,f1=f1,box=box,key=key,ref=ref,items=[items] if isinstance(items,dict) else list(items),dil=dil,a=a,self=self_,occl=occl,allow=allow,thr=thr,erase=erase,fill=fill,amin=amin,snap=snap)
def V(s0,s1,t,y=226): return E(int(round(s0*15)),int(round(s1*15)),items=[T(t,160,y,'g11')],a=1)
S4=4
def glyphs(it,W,H,f):
    """글자판(0~1)과 외곽선판"""
    x,y=it['x'],it['y'];z=1.
    if it['keys']:
        K=it['keys'];fs=[k[0] for k in K];x,y,z=(float(np.interp(f,fs,[k[i] for k in K])) for i in(1,2,3))
    t=it['t'];pf=it['font'] in PF
    if pf and z==1 and not it['box'] and not it['skew']:
        n,s=PF[it['font']];ft=ImageFont.truetype(n,s);k=1
    else:
        n,s=PF[it['font']] if pf else (AF[it['font']],it['size']);k=S4;ft=ImageFont.truetype(n,max(4,int(round(s*z*S4))))
    adv=[ft.getlength(c) for c in t];tr=it['tr']*k
    if it['v']:
        step=it['v']*k*z;w=int(max(ft.size*1.6,8));h=int(step*len(t)+ft.size);I=Image.new('L',(w,h));d=ImageDraw.Draw(I);d.fontmode='1' if pf and k==1 else 'L'
        for i,c in enumerate(t):
            if c in ',.，．…': d.text((w/2+(ft.size*.0 if c=='…' else ft.size*.1),ft.size/2+step*i-(ft.size*.25 if c in ',.' else 0)),'⋮' if c=='…' and 0 else c,font=ft,fill=255,anchor='mm')
            else: d.text((w/2,ft.size/2+step*i),c,font=ft,fill=255,anchor='mm')
    else:
        w=int(sum(adv)+abs(tr)*len(t)+ft.size);h=int(ft.size*1.8);I=Image.new('L',(w,h));d=ImageDraw.Draw(I);d.fontmode='1' if pf and k==1 else 'L'
        if tr:
            p=ft.size*.3
            for c,q in zip(t,adv): d.text((p,ft.size*.3),c,font=ft,fill=255);p+=q+tr
        else: d.text((int(ft.size*.3),int(ft.size*.3)),t,font=ft,fill=255)
    a=np.asarray(I)
    if it['skew']:
        hh=a.shape[0];o=np.zeros((hh,a.shape[1]+int(hh*it['skew'])+2),np.uint8)
        for r in range(hh): q=int((hh-1-r)*it['skew']);o[r,q:q+a.shape[1]]=a[r]
        a=o
    ys,xs=np.where(a>0);y0=ys.min();y1=ys.max()+1;a=a[y0:y1,xs.min():xs.max()+1]
    if it['box']:
        b=it['box'];bw,bh=int(round(b[2]-b[0])),int(round(b[3]-b[1]));g=np.asarray(Image.fromarray(a).resize((max(1,bw),max(1,bh)),Image.LANCZOS));px,py=int(b[0]),int(b[1])
    else:
        if k>1:
            ph=-a.shape[0]%k;pw=-a.shape[1]%k;a=np.pad(a,((0,ph),(0,pw)));g=np.asarray(Image.fromarray(a).resize((a.shape[1]//k,a.shape[0]//k),Image.BOX))
        else: g=a
        px=int(round(x)) if it['an']=='l' else int(round(x))-g.shape[1] if it['an']=='r' else int(round(x-g.shape[1]/2+.01));py=int(round(y-g.shape[0]/2+.01))
    F=np.zeros((H+80,W+800),np.float32)
    P=F[:];gy,gx=py+40,px+400
    if not(gx<0 or gy<0 or gy>=F.shape[0] or gx>=F.shape[1]):
        sub=P[gy:gy+g.shape[0],gx:gx+g.shape[1]];sub[:]=g[:sub.shape[0],:sub.shape[1]]/255.
    col=np.zeros((H+80,W+800,3),np.float32);col[:]=it['col']
    if it['grad']:
        q=(np.arange(H+80)-gy)/max(1,g.shape[0]-1);col[:]=np.stack([np.interp(q,[p for p,_ in it['grad']],[c[i] for _,c in it['grad']]) for i in range(3)],-1)[:,None]
    O=F.copy()
    for _ in range(it['ol']): O=np.maximum.reduce([O]+[np.roll(O,s,(0,1)) for s in((0,1),(0,-1),(1,0),(-1,0),(1,1),(1,-1),(-1,1),(-1,-1))])
    if it['sh']: O=np.maximum(O,np.roll(F,(it['sh'],it['sh']),(0,1)))
    if not it['ol'] and not it['sh']: O[:]=0
    c=(slice(40,40+H),slice(400,400+W));F,O,col=F[c],O[c],col[c]
    if it['clip']:
        a,b,cc,dd=it['clip'](f) if callable(it['clip']) else it['clip'];m=np.zeros((H,W),np.float32);m[max(0,b):dd,max(0,a):cc]=1;F=F*m;O=O*m
    return F,O,col
def keymask(I,k,thr):
    I=I.astype(int);mx=I.max(2);mn=I.min(2)
    if k=='w': return mn>(thr or 130)
    if k=='d': return mx<(thr or 90)
    if k=='b': return mx>(thr or 55)
    if k=='g2':
        g=(mx-mn<34)&(mx>(thr or 62))&(mx<200);return g&~binary_dilation(mn>175,np.ones((3,3)),iterations=2)
    if k=='g': return (mx-mn<34)&(mx>(thr or 62))&(mx<215)
    return (np.abs(I-np.array(k)).max(2)<(thr or 70))
def process(name,ev,p=None,only=None):
    J={k.split('/')[-1][:-4]:(l,s//2048) for k,l,s in Disc(src()).walk() if k.endswith('.STR')};l,ns=J[name]
    with open(src(),'rb') as f: FR=list(M.frame_sectors(f,l,ns));f.seek(l*2352);raw=np.frombuffer(f.read(ns*2352),'u1').reshape(ns,2352).copy()
    h=FR[0][1];w0,h0=h['w'],h['h'];W=(w0+15)//16*16;H=(h0+15)//16*16;mb=W*H//256;mh=H//16
    dc={}
    def dec(i):
        if i not in dc:
            q,o=X.decode(FR[i][2],mb*6);dc[i]=(q,o,X.image(o,q,W,H))
            if len(dc)>60:
                for z in list(dc)[:20]:
                    if z!=i: del dc[z]
        return dc[i]
    refs={}
    for e in ev:
        if e['ref'] is not None and e['ref'] not in refs: refs[e['ref']]=dec(e['ref'])[2].copy()
    def mask(e,I):
        m=np.zeros((H,W),bool);x0,y0,x1,y1=e['box'];m[y0:y1,x0:x1]=keymask(I[y0:y1,x0:x1],e['key'],e['thr']);c=m.copy()
        m=binary_dilation(m,np.ones((3,3)),iterations=e['dil']) if e['dil'] else m;b=np.zeros_like(m);b[max(0,y0-2):y1+2,max(0,x0-2):x1+2]=1;return c&b,m&b
    TM={}
    for i,e in enumerate(ev):
        if e['ref'] is not None and e['box'] and not e['self']: TM[i]=mask(e,refs[e['ref']])
    cache={};st=dict(n=0,over=0,dq=[]);al={};out={}
    for fi,(secs,info,buf) in enumerate(FR):
        if only and fi not in only: continue
        A=[(i,e) for i,e in enumerate(ev) if e['f0']<=fi<e['f1']]
        if not A: continue
        q,o,I0=dec(fi);img=I0.astype(np.float32);U=np.zeros((H,W),bool);G={}
        for i,e in A:
            if not e['box'] or not e['erase']: continue
            c,m=TM[i] if i in TM else mask(e,I0)
            if e['occl']: vis=np.abs(I0.astype(int)-refs[e['ref']]).max(2)<e['occl'];vis=~binary_dilation(~vis,np.ones((3,3)));m=m&vis;G[i]=(c&vis,m,vis)
            else: G[i]=(c,m,None)
            U|=G[i][1]
        bg=cv2.inpaint(I0,U.astype(np.uint8)*255,3,cv2.INPAINT_TELEA) if U.any() else I0;T_=np.zeros((H,W),bool);D=[]
        for i,e in A:
            a=1.
            if e['a'] is not None: a=e['a'] if isinstance(e['a'],(int,float)) else float(np.interp(fi,[k for k,_ in e['a']],[k for _,k in e['a']]))
            elif i in G and i in TM and not e['occl']:
                c=G[i][0];R=refs[e['ref']]
                if ('b',i) not in cache: cache['b',i]=cv2.inpaint(R,TM[i][1].astype(np.uint8)*255,3,cv2.INPAINT_TELEA)
                d0=(R.astype(float)-cache['b',i])[c];d1=(I0.astype(float)-bg)[c];a=float((d0*d1).sum()/max(1,(d0*d0).sum()));al.setdefault(i,[]).append((fi,round(a,2)));a=(0. if a<.22 else min(1.,a/.55)) if e['snap'] else a;a=0 if a<e['amin'] else 1. if a>.9 else a
            if a<=0 and e['items']: continue
            if i in G:
                m=G[i][1];soft=cv2.GaussianBlur(m.astype(np.float32),(3,3),0)[...,None] if e['dil'] else m[...,None].astype(np.float32)
                img=img*(1-m[...,None])+(np.array(e['fill'],np.float32) if e['fill'] else bg)*m[...,None];T_|=m
            D.append((i,e,a))
        for i,e,a in D:
            al2=np.ones((H,W),np.float32)
            if i in G and G[i][2] is not None: al2=G[i][2].astype(np.float32)
            if e['allow']: al2=al2*e['allow'](I0).astype(np.float32)
            for j,it in enumerate(e['items']):
                kk=(i,j) if not(it['keys'] or callable(it['clip'])) else (i,j,fi)
                if kk not in cache: cache[kk]=glyphs(it,W,H,fi)
                F,O,col=cache[kk]
                if len(kk)==3: del cache[kk]
                F=(F*al2*a*it['op'])[...,None];O=(O*al2*a*it['oa']*it['op'])[...,None]
                img=img*(1-O)+np.array(it['oc'],np.float32)*O;img=img*(1-F)+col*F;T_|=(O[...,0]>0)|(F[...,0]>0)
        if not T_.any(): continue
        comp=np.clip(img,0,255).astype(np.uint8);out[fi]=comp[:h0,:w0]
        if only: continue
        ts=[(y,x) for y in range(mh) for x in range(W//16) if T_[y*16:y*16+16,x*16:x*16+16].any()]
        Fq=X.coefs(comp,ts);idx=np.array([(x*mh+y)*6+k for y,x in ts for k in range(6)],np.int64);bud=len(secs)*M.PAY;good=None
        for td,tc in((0,64),(1,40),(2,24)):
            for q2 in range(q,min(63,q*3+6 if td<2 else 63)+1):
                n,oo=X.make(o,q,q2,Fq,idx,td,tc)
                if n<=bud*8-160: good=(q2,oo);break
            if good: break
        if not good: st['over']+=1;print(name,fi,'넘침');continue
        b=X.encode(good[1],good[0]);assert len(b)<=bud,(name,fi,len(b),bud);st['n']+=1;st['dq'].append(good[0]-q)
        for k,si in enumerate(secs):
            s=raw[si];c=b[k*M.PAY:(k+1)*M.PAY];c=c+bytes(M.PAY-len(c));s[24+32:24+32+M.PAY]=np.frombuffer(c,'u1');s[24+12:24+16]=np.frombuffer(struct.pack('<I',len(b)),'u1');s[24+0x14:24+0x1c]=np.frombuffer(b[:8],'u1')
        raw[secs]=isow.fix(raw[secs])
    if not only: os.makedirs('work/new',exist_ok=True);open('work/new/%s.str'%name,'wb').write(raw.tobytes());print(name,'바꾼 프레임',st['n'],'넘침',st['over'],'양자화 증가 평균 %.1f 최대 %d'%(np.mean(st['dq'] or [0]),max(st['dq'] or [0])),flush=True)
    return out,al
def run(n):
    import movtext;out,al=process(n,movtext.EV[n])
    with open('work/mov/al_%s.txt'%n,'w',encoding='utf8') as f:
        for i,v in al.items():
            e=movtext.EV[n][i];f.write('%s %s-%s\n  %s\n'%(e['items'][0]['t'] if e['items'] else '-',e['f0'],e['f1'],' '.join('%d:%.2f'%x for x in v)))
if __name__=='__main__':
    import movtext;from concurrent.futures import ProcessPoolExecutor
    N=sys.argv[1:] or list(movtext.EV)
    with ProcessPoolExecutor(4) as P: list(P.map(run,N))
