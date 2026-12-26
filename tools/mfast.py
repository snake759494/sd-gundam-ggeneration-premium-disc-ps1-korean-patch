"""mfast.py : MDEC 비트열 풀기·다시 양자화·쓰기 (numba, mdec.py 와 같은 결과를 훨씬 빠르게)"""
import struct,numpy as np,numba as nb
import mdec as MD,mdecimg as MI
jit=nb.njit(cache=True,nogil=True)
VL=np.zeros(65536,np.uint8);VR=np.zeros(65536,np.uint8);VV=np.zeros(65536,np.uint8)   # 길이, run, level(0=EOB, 255=ESC)
def _fill(c,r,l):
    n=len(c);a=int(c,2)<<(16-n);b=a+(1<<(16-n));assert not VL[a:b].any();VL[a:b]=n;VR[a:b]=r;VV[a:b]=l
for c,r,l in MD.AC_VLC: _fill(c,r,l)
_fill(MD.EOB,0,0);_fill(MD.ESCAPE,0,255)
VL,VR,VV=(x.astype(np.int64) for x in(VL,VR,VV))
EL=np.zeros((64,42),np.int64);EC=np.zeros((64,42),np.int64)
for (r,l),c in MD.ENC.items(): EL[r,l]=len(c)+1;EC[r,l]=int(c,2)<<1
DL=np.zeros((2,512),np.int64);DN=np.zeros((2,512),np.int64)
for t,T in enumerate((MD.V3C,MD.V3L)):
    for c,n in T.items(): a=int(c,2)<<(9-len(c));DL[t,a:a+(1<<(9-len(c)))]=len(c);DN[t,a:a+(1<<(9-len(c)))]=n
Q=np.array([MD.QTBL[z] for z in MD.ZIGZAG],np.float64)
@jit
def pk(w,p,n):
    i=p>>4
    v=(int(w[i])<<32)|(int(w[i+1])<<16)|int(w[i+2])
    return (v>>(48-(p&15)-n))&((1<<n)-1)
@jit
def _dec(w,nbit,N,v3,VL,VR,VV,DL,DN,o):
    p=0;pr=np.zeros(3,np.int64)
    for b in range(N):
        if p>=nbit: return b
        if v3:
            k=b%6;c=min(k,2);t=1 if c==2 else 0;x=pk(w,p,9);p+=DL[t,x];n=DN[t,x];d=0
            if n:
                d=pk(w,p,n);p+=n
                if not d>>(n-1): d-=(1<<n)-1
            pr[c]+=d*4;o[b,0]=max(-512,min(511,pr[c]))
        else:
            d=pk(w,p,10);p+=10;o[b,0]=d-1024 if d>=512 else d
        i=0
        while True:
            if p>=nbit: return b
            x=pk(w,p,16);n=VL[x]
            if n==0: return -1-b
            p+=n;l=int(VV[x])
            if l==0: break
            if l==255: r=pk(w,p,6);l=pk(w,p+6,10);p+=16;l=l-1024 if l>=512 else l
            else:
                r=int(VR[x])
                if pk(w,p,1): l=-l
                p+=1
            i+=r+1
            if i<64: o[b,i]=l
    return N
def decode(bs,N=1800):
    q,ver=struct.unpack('<HH',bs[4:8]);w=np.frombuffer(bs[8:]+bytes((len(bs)&1)+8),'<u2').astype(np.int64);o=np.zeros((N,64),np.int32)
    r=_dec(w,(len(bs)-8)*8,N,ver==3,VL,VR,VV,DL,DN,o);assert r==N,(r,ver);return q,o
def image(o,q,w=320,h=240):
    z=o*Q*q/8.;z[:,0]=o[:,0]*Q[0];F=np.zeros((len(o),8,8));F[:,MI.ZR,MI.ZC]=z;px=MI.idct_batch(F).reshape(w//16,h//16,6,8,8)
    Y=np.zeros((h,w));C=np.zeros((2,h//2,w//2));T=px.transpose(1,0,2,3,4)
    for k in(0,1): C[k]=T[:,:,k].transpose(0,2,1,3).reshape(h//2,w//2)
    for k in range(4): Y.reshape(h//16,2,8,w//16,2,8)[:,k//2,:,:,k%2]=T[:,:,2+k].transpose(0,2,1,3)
    R,B=(np.repeat(np.repeat(c,2,0),2,1) for c in C)
    return np.clip(np.dstack([Y+1.402*R,Y-.3437*B-.7143*R,Y+1.772*B])+128.,0,255).astype(np.uint8)
def coefs(img,mb):
    """바뀐 매크로블록들의 DCT 계수 (n*6,64) 지그재그 순"""
    a=np.stack([img[y*16:y*16+16,x*16:x*16+16] for y,x in mb]).astype(float);r,g,b=a[...,0],a[...,1],a[...,2]
    Y=.299*r+.587*g+.114*b-128;D=lambda c:(c[:,::2,::2]+c[:,::2,1::2]+c[:,1::2,::2]+c[:,1::2,1::2])/4
    cb=D(-.1687*r-.3313*g+.5*b);cr=D(.5*r-.4187*g-.0813*b)
    return MI.dct_batch(np.stack([cr,cb,Y[:,:8,:8],Y[:,:8,8:],Y[:,8:,:8],Y[:,8:,8:]],1))[:,:,MI.ZR,MI.ZC].reshape(-1,64)
@jit
def _make(o,q,q2,F,idx,dead,cut,Q,EL,out):
    """새 양자화 단계로 바꾼 블록과 비트 수"""
    n=74
    for b in range(len(o)):
        out[b,0]=o[b,0]
        for i in range(1,64):
            v=o[b,i];a=int(abs(v)*q/q2+.45) if q!=q2 else abs(v);out[b,i]=a if v>0 else -a
    for k in range(len(idx)):
        b=idx[k];out[b,0]=max(-512,min(511,int(np.rint(F[k,0]/Q[0]))))
        for i in range(1,64):
            v=int(np.rint(F[k,i]*8./(Q[i]*q2)))
            out[b,i]=0 if abs(v)<=dead or i>=cut else max(-512,min(511,v))
    for b in range(len(o)):
        n+=12;r=0
        for i in range(1,64):
            v=abs(out[b,i])
            if v==0: r+=1;continue
            e=EL[r,v] if v<42 else 0;n+=e if e else 22;r=0
    return n
def make(o,q,q2,F,idx,td,tc):
    out=np.empty_like(o);return _make(o,q,q2,F,idx,td,tc,Q,EL,out),out
@jit
def _enc(o,EL,EC,buf):
    acc=0;n=0;p=0;codes=0
    for b in range(len(o)+1):
        r=0
        for i in range(65):
            if b==len(o): c=0x1ff;l=10
            elif i==0: c=o[b,0]&0x3ff;l=10
            elif i==64: c=2;l=2;codes+=2
            else:
                v=o[b,i]
                if v==0: r+=1;continue
                a=abs(v);l=EL[r,a] if a<42 else 0
                if l: c=EC[r,a]|(1 if v<0 else 0)
                else: l=22;c=(1<<16)|(r<<10)|(v&0x3ff)
                r=0;codes+=1
            acc=(acc<<l)|c;n+=l
            while n>=16: n-=16;buf[p]=(acc>>n)&0xffff;p+=1;acc&=(1<<n)-1
            if b==len(o): break
    if n: buf[p]=(acc<<(16-n))&0xffff;p+=1
    return p,codes
def encode(o,q):
    buf=np.zeros(len(o)*100,np.uint16);p,codes=_enc(o.astype(np.int64),EL,EC,buf);b=buf[:p].astype('<u2').tobytes()
    if len(b)%4: b+=bytes(4-len(b)%4)
    return struct.pack('<HHHH',((codes+1)//2+31)//32*32,0x3800,q,2)+b
