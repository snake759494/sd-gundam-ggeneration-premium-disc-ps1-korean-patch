"""build1.py : 본편 빌드.  python tools/build1.py [출력bin]"""
import sys,os,json,glob,struct,re,shutil
sys.path.insert(0,os.path.dirname(__file__));os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
import g1,engine1,para1,fix1
from extract_g1 import pkd,tbl
from kofont import ks2350,glyph,pack
from ko import encode,EncErr,KMAP
from insref import insert,Pool
from isow import write,setrec
from iso import Disc
SRCBIN='../SD Gundam - GGeneration (Japan) (Rev 1) (Track 1).bin'
WARN=[];OB=json.load(open('work/ovlbase.json'))
FIX=[(re.compile(a),b) for a,b in [('라라(?!아|라)','라라아'),('패프티머스|팝티머스|파프테마스','파프티머스'),('맛슈','마슈'),('태그','타그'),('님버스','님바스'),('비챠','비차'),('델러즈','데라즈'),('하이 고그','하이고그'),('흰 늑대|하얀 늑대','백랑'),('콘페이 섬','콘페이토'),('엘란','에르란'),('미디아','미데아'),('넬 아가마','네엘 아가마'),('그리프스','그립스'),('곳튼','고톤'),('브루탁','브루타크'),('캇슈','카슈'),('라디쉬','라디시'),('템테이션','템프테이션'),('필립','필리프'),('퓨리스','푸리스'),('니노릿치','니노리치'),('시북','시부크'),('클랍','클라프'),('카일람','카이람'),('메로우드','멜로우드')]]
def src(n): return json.load(open('work/tr/src/%s.json'%n,encoding='utf8'))
def trmap():
    T={}
    for p in sorted(glob.glob('work/tr/ko/*.json')): T.update(json.load(open(p,encoding='utf8')))
    S=T['STAFF00'];T={k:fixs(v) for k,v in T.items()};T['STAFF00']='\n'.join(col(a,b) for a,b in zip(S.split('\n'),T['STAFF00'].split('\n')))
    for k,a,b in (('DP3_026','태양전지판이라 전력을 공급할\r\n수 있다. 참고로 네엘 아가마란','태양전지판이라 전력도 공급\r\n한다. 네엘 아가마란 이름은'),('DP5_176','활동을 목격당해, 에르란 중장과\r\n함께','활동을 목격당해, 에르란과\r\n함께'),('O_MEV_S4_005bc','명령대로 움직인다','명령에 따른다'),('O_MEV_S4_01ab0','왜 라라아를 끌어들였나!?','왜 라라아를 끌어들여!?')):
        assert a in T[k],k;T[k]=T[k].replace(a,b)
    return T
def col(a,b):      # 스태프롤: 표기 통일로 이름 길이가 바뀌어도 오른쪽 칸 자리는 그대로
    m=re.search('[ \u3000]{2,}(?=[^ \u3000])',b)
    if len(a)==len(b) or not m or not m.start(): return b
    return b[:m.start()]+m.group()[0]*max(1,len(m.group())+len(a)-len(b))+b[m.end():]
def fixs(v):
    if isinstance(v,str):
        for a,b in FIX: v=a.sub(b,v)
    return v
def enc(s,c):
    try: return encode(s)
    except EncErr as e: WARN.append('%s: %s'%(c,e))
class GG:
    def __init__(s): s.mod={};s.E=g1.ents()
    def get(s,n): return s.mod.get(n) or g1.get(n)
    def put(s,n,d): s.mod[n]=bytes(d)
    def place(s):
        """원래 자리에 들어가면 제자리, 넘치면 비운 자리로. → (디렉터리, [(섹터,바이트)])"""
        sec=lambda n:(n+2047)//2048
        E={n:[a,b] for n,a,b in s.E};free=[];W=[];big=[]
        for n,d in s.mod.items():
            a,b=E[n];o,k=sec(b),sec(len(d))
            if k<=o:
                W.append((a,d+bytes(k*2048-len(d))));E[n]=[a,len(d)]
                if k<o: free.append([a+k,o-k])
            else: big.append(n);free.append([a,o])
        for n in ('DATA/5/DEBUG',):
            pass
        free.sort();m=[]
        for a,k in free:
            if m and m[-1][0]+m[-1][1]==a: m[-1][1]+=k
            else: m.append([a,k])
        for n in sorted(big,key=lambda n:-len(s.mod[n])):
            d=s.mod[n];k=sec(len(d));c=[f for f in m if f[1]>=k]
            if not c: WARN.append('자리 없음 %s %d섹터 (원래 %d)'%(n,k,sec(E[n][1])));continue
            f=min(c,key=lambda f:f[1]);W.append((f[0],d+bytes(k*2048-len(d))));E[n]=[f[0],len(d)];f[0]+=k;f[1]-=k
        return [(n,a,b) for n,(a,b) in E.items()],W
def mkpkd(L):
    o=8+8*len(L);h=b'PKD\0'+struct.pack('<I',len(L));b=b''
    for d in L:
        d+=bytes(-len(d)%4);h+=struct.pack('<2I',o+len(b),len(d));b+=d
    return h+b
def mktbl(S):
    h=b'';b=b''
    for s in S: h+=struct.pack('<I',4*len(S)+len(b));b+=s+b'\0'
    return h+b
def ins_ds(g,T):
    m={i['jp']:enc(T[i['id']],i['id']) for i in src('ds') if i['id'] in T};n='DATA/MSG/SERIFDAT.PKD';d=g.get(n);L=[];x=0
    for o,s in pkd(d):
        S=[]
        for b in tbl(d[o:o+s]):
            r=m.get(b.decode('cp932'))
            if r is None: x+=bool(re.search('[ぁ-んァ-ヴ一-龠]',b.decode('cp932')));r=b.replace(b'\x81\x42',b'\x81\x44')
            S.append(r)
        L.append(mktbl(S))
    g.put(n,mkpkd(L));print('전투 대사 미번역',x)
def ins_prof(g,T):
    n='DATA/MSG/PROF_DAT.PKD';d=g.get(n);L=[];x=0
    for k,(o,s) in enumerate(pkd(d)):
        e=bytearray(d[o:o+s])
        if k&1:
            S=[]
            for i,b in enumerate(tbl(bytes(e))):
                t=T.get('DP%d_%03d'%(k,i));x+=bool(b) and t is None
                if b and t is None: print(k,i,b.decode('cp932')[:40])
                S.append(enc(t,'DP%d_%03d'%(k,i)) if t is not None else b)
            L.append(mktbl(S))
        else:
            for r in range(len(e)//0x44):
                for f,c in((4,'M'),(0x24,'N')):
                    t=T.get('NM%d_%03d%s'%(k,r,c))
                    if t is None: continue
                    b=enc(t,'NM%d_%03d%s'%(k,r,c))
                    if b is None or len(b)>32: WARN.append('이름 길이 NM%d_%03d%s %s'%(k,r,c,t));continue
                    e[r*0x44+f:r*0x44+f+32]=b+bytes(32-len(b))
            L.append(bytes(e))
    g.put(n,mkpkd(L));print('도감 미번역',x)
def ins_text(g,T):
    for i in src('text'):
        if i['id'] not in T: WARN.append('미번역 '+i['id']);continue
        t=T[i['id']].replace('\r\n','\n').replace('\n','\r\n' if '\r\n' in i['jp'] else '\n')
        n='DATA/S_TEXT/%s.BIN'%i['id'];o=g1.get(n);z=len(o)-len(o.rstrip(b'\0'));g.put(n,enc(t,i['id'])+bytes(max(z,1)))
def newstr(L,T):
    r={}
    for i in L:
        if i['id'] in T:
            b=enc(T[i['id']],i['id'])
            if b is not None: r[int(i['id'].rsplit('_',1)[1],16)]=b
    return r
def main(out):
    T=trmap();print('번역',len(T))
    F=b''.join(pack(glyph(c,font='../NanumSquareNeo-bRg.ttf',size=14)) for c in ks2350())
    pool=Pool(engine1.POOL,engine1.NEND);g=GG()
    ins_ds(g,T);ins_prof(g,T);ins_text(g,T)
    codes=fix1.para(g,WARN)
    import img1;img1.build(g,WARN,fix1.glyphkeys(codes))
    exe=open('work/d1/SLPS_015.60','rb').read()
    exe=fix1.exe(exe,codes,WARN)
    ovl={};B=OB['MEV'];M=src('mev')
    lim=max(os.path.getsize(p) for p in glob.glob('work/d1/OVL/O_MEV_*.BIN'))
    for i in range(1,10):
        n='O_MEV_S%d'%i;d=open('work/d1/OVL/%s.BIN'%n,'rb').read();L=[x for x in M if x['id'].startswith(n+'_')]
        x=[y['id'] for y in L if y['id'] not in T and re.search('[ぁ-んァ-ヴ一-龠]',y['jp'])]
        if x: print(n,'미번역',len(x))
        ext=bytearray()
        def place(b):
            if len(d)+len(ext)+len(b)+4>min(lim,(len(d)+2047)//2048*2048): return pool.alloc(b)
            a=B+len(d)+len(ext);ext.extend(b);ext.extend(bytes(len(ext)&1));return a
        nd,mv=insert(fix1.mev(n,d),B,newstr(L,T),place);nd+=bytes(ext);nd+=bytes(-len(nd)%4);ovl[n]=nd
    for n in('O_MAP','O_SETUP','O_RESULT'):
        ovl[n]=fix1.ovl(n,open('work/d1/OVL/%s.BIN'%n,'rb').read(),codes,pool,WARN)
    E,W=g.place()
    exe=engine1.patch(exe,E,F,pool)
    print('풀',len(pool.blob),'/',engine1.NEND-engine1.POOL)
    if not os.path.exists(out): shutil.copy(SRCBIN,out)
    dk=Disc(SRCBIN);fs={a:(l,s,x,p) for a,l,s,x,p in dk.walk()};f=open(out,'r+b')
    G=fs['/GG_DATA.BIN'][0]
    if os.environ.get('CLEAN'): write(f,G,open('work/d1/GG_DATA.BIN','rb').read())
    for a,d in W: write(f,G+a,d)
    write(f,fs['/SLPS_015.60'][0],exe)
    for n,d in ovl.items():
        l,s,x,p=fs['/OVL/%s.BIN'%n]
        if (len(d)+2047)//2048>(s+2047)//2048: WARN.append('오버레이 섹터 초과 %s %d>%d'%(n,len(d),s));continue
        write(f,l,d);setrec(f,x,p,l,len(d))
    for q in sorted(glob.glob('work/new/*.str')):      # 자막을 넣은 영상(같은 섹터 수)
        k=[a for a in fs if a.endswith('/'+os.path.basename(q)[:-4]+'.STR')];l,s,x,p=fs[k[0]];b=open(q,'rb').read()
        assert len(b)==(s+2047)//2048*2352,q;f.seek(l*2352);f.write(b)
    f.close()
    for w in WARN[:60]: print('경고',w)
    print('경고 수',len(WARN),'→',out)
if __name__=='__main__': main(sys.argv[1] if len(sys.argv)>1 else 'work/t1.bin')
