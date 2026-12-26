"""extract_g1.py : 본편 번역 대상 추출 → work/tr/src/*.json , 제로 번역과 원문이 같은 것은 work/tr/ko/reuse.json"""
import sys,os,json,glob,struct,re
sys.path.insert(0,os.path.dirname(__file__))
import g1
from refstr import lui_pairs,strings_at
OVLB=json.load(open('work/ovlbase.json')) if os.path.exists('work/ovlbase.json') else {}
def dec(b): return b.decode('cp932')
def pkd(d):
    n=struct.unpack_from('<I',d,4)[0];return [struct.unpack_from('<2I',d,8+8*i) for i in range(n)]
def tbl(e):
    f=struct.unpack_from('<I',e)[0];o=struct.unpack_from('<%dI'%(f//4),e);return [e[x:e.index(b'\0',x)] for x in o]
JP=re.compile('[ぁ-んァ-ヴ一-龠]')
def refs(p,base):
    d=open(p,'rb').read();P=lui_pairs(d,base,base,base+len(d));W=struct.unpack('<%dI'%(len(d)//4),d[:len(d)//4*4])
    return d,strings_at(d,base,[v for _,_,v in P]+[w for w in W if base<=w<base+len(d)])
def save(n,L): json.dump(L,open('work/tr/src/%s.json'%n,'w',encoding='utf8'),ensure_ascii=False,indent=1);print(n,len(L),sum(len(i['jp']) for i in L))
def main():
    U={}
    d=g1.get('DATA/MSG/SERIFDAT.PKD')
    for o,s in pkd(d):
        for b in tbl(d[o:o+s]): U.setdefault(dec(b),'DS%05d'%len(U))
    save('ds',[dict(id=v,jp=k) for k,v in U.items()])
    d=g1.get('DATA/MSG/PROF_DAT.PKD');E=pkd(d);dp=[];nm=[]
    for k in range(8):
        e=d[E[k][0]:sum(E[k])]
        if k&1: dp+=[dict(id='DP%d_%03d'%(k,i),jp=dec(b)) for i,b in enumerate(tbl(e)) if b]
        else:
            for r in range(len(e)//0x44):
                for f,t in((4,'M'),(0x24,'N')):
                    b=e[r*0x44+f:r*0x44+f+32].split(b'\0')[0]
                    if b:
                        try: nm.append(dict(id='NM%d_%03d%s'%(k,r,t),jp=dec(b)))
                        except UnicodeDecodeError: print('이름 해독 불가',k,r,t,b.hex())
    save('dp',dp);save('names',nm)
    L=[]
    for n,_,_ in g1.ents():
        if n.startswith('DATA/S_TEXT/'): L.append(dict(id=n.split('/')[-1][:-4],jp=dec(g1.get(n).rstrip(b'\0'))))
    save('text',L)
    m=[]
    for i in range(1,10):
        n='O_MEV_S%d'%i;d,S=refs('work/d1/OVL/%s.BIN'%n,OVLB['MEV'])
        R=re.compile(rb'(?:[\x81-\x84\x88-\x9f\xe0-\xea][\x40-\x7e\x80-\xfc]|\$[a-z](?:\(\d+\))?){3,}\x00')
        miss=[(hex(x.start()),x.group().decode('cp932','replace')) for x in R.finditer(d) if not any(a<=x.start()<a+len(b)+1 for a,b in S.items())]
        if miss: print(n,'참조 없음',len(miss),miss[:12])
        m+=[dict(id='%s_%05x'%(n,o),jp=dec(b)) for o,b in sorted(S.items())]
    save('mev',m)
if __name__=='__main__': main()
