"""BPE(바이트 쌍) 압축 : 게임 함수 0x8001283c 와 같은 형식"""
import struct
def dec(d,o=0):
    z,n=struct.unpack_from('<II',d,o);p=o+10;out=bytearray();end=o+z
    while p-o<z:
        L=list(range(256));R=[0]*256;c=d[p];p+=1;i=0
        while 1:
            if c>=128: i+=c-127;c=0
            if i==256: break
            for _ in range(c+1):
                L[i]=d[p];p+=1
                if L[i]!=i: R[i]=d[p];p+=1
                i+=1
            if i==256: break
            c=d[p];p+=1
        m=d[p]|d[p+1]<<8;p+=2;st=[]
        while 1:
            if st: b=st.pop()
            else:
                if m==0: break
                m-=1;b=d[p];p+=1
            if L[b]==b: out.append(b)
            else: st.append(R[b]);st.append(L[b])
    assert len(out)==n,(len(out),n)
    return bytes(out)
def _block(s):
    """한 구간을 압축. s: bytes, 쓰이지 않은 바이트 값을 쌍 부호로 씀"""
    from collections import Counter
    s=list(s);used=set(s);free=[i for i in range(255,-1,-1) if i not in used];L=list(range(256));R=[0]*256
    while free:
        c=Counter()
        i=0;prev=None
        for a in zip(s,s[1:]):
            # 같은 글자 겹침은 한 번 건너뜀
            if a==prev and a[0]==a[1]: prev=None;continue
            c[a]+=1;prev=a
        if not c: break
        (a,b),k=c.most_common(1)[0]
        if k<4: break
        x=free.pop();L[x]=a;R[x]=b
        o=[];i=0;n=len(s)
        while i<n:
            if s[i]==a and i+1<n and s[i+1]==b: o.append(x);i+=2
            else: o.append(s[i]);i+=1
        s=o
    t=bytearray();i=0
    while i<256:
        if L[i]==i:
            j=i
            while j<256 and L[j]==j and j-i<128: j+=1
            # c>=128 : c-127 칸 건너뛰고 이어서 1칸(256이 아니면) 적음
            t.append(127+j-i);i=j
            if i==256: break
            t.append(L[i])
            if L[i]!=i: t.append(R[i])
            i+=1
        else:
            j=i
            while j<256 and j-i<128 and (L[j]!=j): j+=1
            t.append(j-i-1)
            for k in range(i,j): t+=bytes((L[k],R[k]))
            i=j
    assert len(s)<32768
    return bytes(t)+struct.pack('<H',len(s))+bytes(s)
def enc(b,flag=2):
    """구간 길이를 바꿔 가며 가장 작은 것"""
    best=None
    def split(q):
        o=b'';i=0
        while i<len(b):
            # 값 종류가 200 을 넘지 않을 만큼만 묶음
            j=min(len(b),i+q);
            seen=set();e=i
            while e<j:
                seen.add(b[e]);e+=1
                if len(seen)>180 and e-i>512: break
            o+=_block(b[i:e]);i=e
        return o
    for q in(2048,4096,8192,16384):
        o=split(q)
        if best is None or len(o)<len(best): best=o
    r=struct.pack('<IIH',10+len(best),len(b),flag)+best
    assert dec(r)==b
    return r
class Pack:
    def __init__(s,p):
        d=open(p,'rb').read();z,n=struct.unpack_from('<II',d);o=list(struct.unpack_from('<%dI'%n,d,8))+[z]
        s.e=[d[o[i]:o[i+1]] for i in range(n)]
    def build(s):
        h=8+4*len(s.e);o=[];b=b''
        for e in s.e: o.append(h+len(b));b+=e+bytes(-len(e)%4)
        return struct.pack('<II',h+len(b),len(s.e))+struct.pack('<%dI'%len(o),*o)+b
