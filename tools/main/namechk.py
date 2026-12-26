"""namechk.py : 이름표(원문→한글)에 나온 이름 조각이 대사 원문에 있으면 번역에도 같은 표기가 있는지 본다"""
import sys,json,re,glob,collections
def load(p): return json.load(open(p,encoding='utf8'))
P=load('work/tr/ko_para.json');T={}
def cl(s): return re.sub(r'[［\[（(].*$','',s).strip('　 ')
for j,k in P.items():
    if not isinstance(k,str): continue
    a=re.split(r'[＝=・　 ]+',cl(j));b=re.split(r'[ 　]+',cl(k))
    if len(a)==len(b):
        for x,y in zip(a,b):
            if re.fullmatch(r'[ァ-ヺー]{3,}',x) and re.fullmatch(r'[가-힣]+',y): T.setdefault(x,collections.Counter())[y]+=1
S={}
for f in('mev','ds','dp','text'):
    for x in load('work/tr/src/%s.json'%f): S[x['id']]=x['jp']
K={}
for p in sorted(glob.glob('work/tr/ko/*.json')): K.update({k:v for k,v in load(p).items() if isinstance(v,str)})
sys.path.insert(0,'tools');import build1;K={k:build1.fixs(v) for k,v in K.items()}
z=lambda s:re.sub(r'\$n|\s|　','',s)
R=collections.defaultdict(list)
for i,j in S.items():
    if i not in K: continue
    J,Q=z(j),z(K[i])
    for w in set(re.findall(r'[ァ-ヺー]{3,}',J)):
        if w in T and not any(y in Q for y in T[w]): R[w].append((i,j,K[i]))
for w,l in sorted(R.items(),key=lambda x:-len(x[1])): print(w,dict(T[w]),len(l),'|',l[0][0],l[0][1][:46],'→',l[0][2][:46])
