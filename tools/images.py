"""images.py : 그림 글자 한글화. work/im(원본 해제본) → work/new/*.BIN , 측정 기록 work/fit.txt
배경 화소는 STP=1(또는 0=투명), 글자 화소는 STP=0 이라 정확히 나눌 수 있다."""
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np,struct,tim,bpe
from PIL import Image,ImageDraw,ImageFont
from collections import Counter
from scipy.ndimage import distance_transform_edt,binary_dilation
C=lambda r,g,b,s=0:r|g<<5|b<<10|s<<15
WHITE=C(31,31,31);SH=C(6,6,6);BLACK=0x8000
LOG=[]
def raw(n): return open('work/im/%s.raw'%n,'rb').read()
def load(n):
    b=raw(n);t=tim.parse(b,0);m=t['img'];c=t['clut']
    if t['bpp']==8: d=np.frombuffer(b,'u1',m['w']*2*m['h'],m['off']).reshape(m['h'],-1)
    else:
        d=np.frombuffer(b,'u1',m['w']*2*m['h'],m['off']).reshape(m['h'],-1);d=np.stack([d&15,d>>4],-1).reshape(m['h'],-1)
    p=np.frombuffer(b,'<u2',c['w']*c['h'],c['off']);return p[d].astype(np.int64)
def save(n,v):
    """화소값(16비트) 그림을 원래 TIM 에 되넣음. 팔레트는 쓰인 색으로 새로 짬"""
    b=bytearray(raw(n));t=tim.parse(bytes(b),0);m=t['img'];c=t['clut'];N=c['w']*c['h'];old=np.frombuffer(bytes(b),'<u2',N,c['off']).tolist()
    u=[int(x) for x in np.unique(v)];keep=[None]*N;pos={}
    for i,x in enumerate(old):
        if x in u and x not in pos: keep[i]=x;pos[x]=i
    free=[i for i in range(N) if keep[i] is None]
    for x in u:
        if x not in pos: i=free.pop(0);pos[x]=i;old[i]=x
    d=np.vectorize(pos.__getitem__)(v).astype('u1')
    if t['bpp']==4: d=d[:,::2]|d[:,1::2]<<4
    struct.pack_into('<%dH'%N,b,c['off'],*old);b[m['off']:m['off']+d.size]=d.tobytes();return bytes(b)
F={9:('Galmuri9.ttf',10),11:('Galmuri11.ttf',12),'11b':('Galmuri11-Bold.ttf',12),'11c':('Galmuri11-Condensed.ttf',12),7:('Galmuri7.ttf',8),14:('Galmuri14.ttf',15)}
def mask(t,f=9,track=0):
    """갈무리 원래 크기 그대로 1비트로 그린 글자판(잉크에 맞춰 자름 없이 em 높이)"""
    n,s=F[f];ft=ImageFont.truetype('tools/'+n,s);x=0;I=Image.new('1',(int(ft.getlength(t))+len(t)*abs(track)+8,s+6));d=ImageDraw.Draw(I);d.fontmode='1'
    if not track: d.text((1,2),t,font=ft,fill=1);w=int(round(ft.getlength(t)))
    else:
        for ch in t: d.text((1+x,2),ch,font=ft,fill=1);x+=int(round(ft.getlength(ch)))+track
        w=x
    a=np.asarray(I)
    return a,w
def ink(a):
    y,x=np.where(a);return x.min(),y.min(),x.max()+1,y.max()+1
def shear(a,k=4):
    """기울임: k줄마다 1화소씩 (화소를 늘이거나 줄이지 않음)"""
    h,w=a.shape;o=np.zeros((h,w+h//k+1),bool)
    for y in range(h): s=(h-1-y)//k;o[y,s:s+w]=a[y]
    return o
def draw(v,a,x,y,fill=WHITE,sh=SH,shadow=((1,0),(0,1),(1,1))):
    """잉크 왼쪽 위가 (x,y). fill 은 색 또는 줄별 색 목록"""
    x0,y0,x1,y1=ink(a);g=a[y0:y1,x0:x1];h,w=g.shape;H,W=v.shape
    assert x>=0 and y>=0 and x+w+1<=W and y+h+1<=H,('넘침',x,y,w,h,W,H)
    for dx,dy in shadow: v[y+dy:y+dy+h,x+dx:x+dx+w][g]=sh
    for r in range(h):
        c=fill if isinstance(fill,(int,np.integer)) else fill[min(r,len(fill)-1)]
        v[y+r,x:x+w][g[r]]=c
    return x,y,x+w,y+h
def textmask(v,border=2):
    m=(v!=0)&(v<0x8000);m[:border]=0;m[-border-1:]=0;m[:,:border]=0;m[:,-border-1:]=0;return m
def rows(m,gap=1):
    """글줄 나누기 → [(위,아래,왼,오른)] """
    r=m.sum(1)>0;o=[];y=0
    while y<len(r):
        if not r[y]: y+=1;continue
        z=y
        while z<len(r) and r[z]: z+=1
        x=np.where(m[y:z].any(0))[0];o.append((y,z,int(x[0]),int(x[-1])+1));y=z
    return o
def cut(m,r):
    """붙어 버린 글줄을 화소가 가장 적은 줄에서 가름"""
    h=r[1]-r[0]
    if h<=15: return [r]
    n=round(h/11.5);c=m.sum(1);e=[r[0]]
    for j in range(1,n):
        y=r[0]+h*j/n;e.append(min(range(int(y)-2,int(y)+4),key=lambda q:c[q]))
    e.append(r[1]);o=[]
    for a,b in zip(e,e[1:]): x=np.where(m[a:b].any(0))[0];o.append((a,b,int(x[0]),int(x[-1])+1))
    return o
def fillbg(vs,ok,transparent=False):
    """여러 장에서 배경 화소만 모아 빈 판을 만들고, 못 얻은 자리는 가장 가까운 배경으로"""
    H,W=vs[0].shape;o=np.zeros((H,W),np.int64);k=np.zeros((H,W),bool)
    for y in range(H):
        for x in range(W):
            c=Counter(int(v[y,x]) for v,q in zip(vs,ok) if q[y,x])
            if c: o[y,x]=c.most_common(1)[0][0];k[y,x]=1
    return o,k
TOP={f:ink(mask('뺅를',f)[0])[1] for f in F}
# ─────────────── 번역
MV={4:['플레이스테이션 전용 소프트','기동전사 건담 -역습의 샤아-','올겨울 발매 예정','예정가: 6,800엔(세금 별도)','아무로와 샤아의 싸움에','종지부가 찍힌다.'],
5:['극장판 최신작 2편의 예고편','R사일런트 버전.','●신기동전기 건담 W','>ENDLESS WALTZ 특별편','●기동전사 건담','>제08MS소대 밀러즈 리포트'],
6:['고품질 CG 무비와','건담의 콕핏 시점으로 그린','게임 영상을 엮은 CM 작품.'],
7:['초미려 CG 무비 영상은','한마디로 필견.','더욱 진화해 한층 다채로워진','콕핏 뷰에 주목.'],
8:['풀 폴리곤으로 그려 낸 박력의','전투 장면과 새로 단장한','애니메이션 무비가 엮어 내는','명장면이 가득.'],
9:['전편 CG 무비로 그려진','미국 영화풍의 장대한 작품.','영어 내레이션이 분위기를','한껏 끌어올린다.'],
10:['풀 폴리곤 모빌슈트가 펼치는','하이 스피드 배틀은','Z건담의 세계를 멋지게 재현.','카미유와 샤아,','각자의 시점으로 그린 작품.'],
11:['CG 영상의 SD건담이 등장.','게임에 등장하는 200기 이상의','모빌슈트 중에서도','인기 기종이 총출동.'],
12:['모션 파츠 시스템으로 그린','모빌슈트끼리의 박력 넘치는','배틀 신이 줄줄이 등장.','내레이션도 내용과 딱 맞는다.'],
13:['세련된 모빌슈트의 움직임에','더해, 보는 재미가 있는 배틀을','연출하는 화려한 필살기가','물 흐르듯 등장.'],
14:['건담 프라모델 CM.','건담 W의 인기 기체 5종 등장.'],15:['건담 프라모델 CM.','윙 건담 0의 변형 패턴을','완벽 재현.'],
16:['건담 프라모델 CM.','G유닛이 등장.'],17:['건담 프라모델 CM.','OVA에 등장한 윙 건담 제로','커스텀이 화려하게 등장.'],
18:['건담 프라모델 CM.','최신 TV 시리즈의','대표적인 모빌슈트','프라모델이 등장.']}
ST=['역습의 샤아 예고편','건담 더 무비 예고편','기동전사 건담 CM 타입A','기동전사 건담 CM 타입B','기동전사 건담 Ver.2.0 CM 타입A','기동전사 건담 Ver.2.0 CM 타입B','기동전사 건담 P.O.Y.W. CM 타입A','기동전사 건담 P.O.Y.W. CM 타입B',
'GUNDAM0079 CM 타입A','GUNDAM0079 CM 타입B','기동전사 Z건담 CM 카미유 편','기동전사 Z건담 CM 샤아 편','SD건담 GCENTURY CM','건담 더 배틀마스터 CM 타입A','건담 더 배틀마스터 CM 타입B','건담 더 배틀마스터2 CM 타입A','건담 더 배틀마스터2 CM 타입B',
'신기동전기 건담 W 발진 편','신기동전기 건담 W 제로 편','신기동전기 건담 W G-UNIT 편','신기동전기 건담 W EndlessWaltz','기동신세기 건담 X']
B='BATTLE MATCH MODE용.';R='렌탈 캐릭터를 사용하세요.';S='SITUATION MODE용.'
SV={6:['메모리 카드를 슬롯 1에','꽂아 주십시오.'],7:['초기화되지 않은','메모리 카드입니다.','초기화하시겠습니까?','초기화','취소'],8:['초기화 중'],
9:['~추가   블록 필요~','데이터를 지우시겠습니까?','지우기','선택으로 돌아가기'],10:['지울 데이터를 고르십시오.'],11:['고른 데이터를 지웁니까?','지우기','선택으로 돌아가기'],
12:['이 데이터를 복사합니까?','결정','취소'],13:['특별 팀 데이터 모음입니다.','선택한 팀 데이터를','메모리 카드에 저장한 뒤','본편에서 데이터를 불러와','사용해 주십시오.','저장하려면 메모리 카드에','빈 블록 3개가 필요합니다.'],
14:['팀 데이터는','1개만 저장할 수 있습니다.','덮어쓰시겠습니까?','결정','취소'],15:['저장에','실패했습니다.','OK'],16:['메모리 카드','초기화에','실패했습니다.','OK'],17:['초기화되지 않은','메모리 카드입니다.'],
19:['또 하나의 V작전','연방군의 비장의 카드를 손에.','정예 부대를 만들어 내자.',S],20:['프롬 자브로','수많은 바리에이션을 낳은','모빌슈트 부대로 참전.',S],21:['떠돌이 지온','지온이 자랑하는 명기로 참전.','승리를 향해 역사에 도전하라!',S],
22:['건담 팀','역대 건담이 총집합.','높은 성능은 보증 수표.','한마디로, 연방의 모빌슈트는','괴물인가!',B,R],23:['숙명의 경연','개성 넘치는 진용이 매력적.','파괴력은 있지만 싸울 지형을','가리는 것이 흠이랄까.',B,R],
24:['뉴타입 부대','파일럿이 뉴타입이라면','무적의 부대. 지상에서도','싸울 수 있지만 역시 우주가','가장 잘 어울린다.',B,R],25:['창공의 기사','자유로운 하늘을 누비는','에이스를 위한 항공 부대.','공중, 지상 전용 팀.',B,R],
26:['돌격 전차 군단','수수한 부대지만 쓰기에 따라','큰 활약을 기대할 수 있다.','사막과 황무지를 주전장으로','삼자. 지상 전용 부대.',B,R],27:['해양의 패자','수중이라면 늘 주도권을 쥐고','싸울 수 있다. 수륙 양용의','강점을 살린 전법을 노리자.','수상, 수중용 부대.',B,R],
28:['결전 기동 우주 함대','우주 전용 함선의 공격력을','어떻게 살릴지가 관건인 부대.','함재 유닛도 잘 활용하자.',B,R],29:['궁극 최종 병기 부대','맵 병기의 묘미를 맛보는','부대. 적을 몰아넣어','일망타진을 노리자.','보급에는 신경을 쓸 것.',B,R],
30:['대함거포의 유혹','대형 유닛으로 마음껏 날뛰자.','유닛 수는 적지만','일대일 대결로 끌고 가면','이쪽이 유리하다.',B,R],31:['올마이티즈','지형을 안 가리는 집단이지만','결정력이 부족하다.','서포트 유닛을 활용해','기동력을 살리고 싶다.',B,R],
32:['질풍의 여단','가변 유닛만으로 구성된,','기동력이 장점인 부대.','적 유닛의 사정거리 밖에서','급접근하는 공격이 매력.',B,R]}
BAR={'SPSAVE_2_03':['선택','결정','타이틀로 돌아가기'],'SPSAVE_2_05':['선택','결정/취소','선택으로 돌아가기'],'SPSAVE_2_07':['선택','데이터 선택으로','타이틀로 돌아가기'],'SPSAVE_2_09':['선택','결정','취소'],'SPSAVE_2_11':['선택','데이터 지우기','취소'],'MOVIE_2_27':['선택','결정','타이틀로 돌아가기']}
nxt=lambda n:n[:-2]+'%02d'%(int(n[-2:])+1)
def rc(v): return tuple((v>>s)&31 for s in(0,5,10))
def movie1(out):
    vs={i:load('MOVIE_1_%02d'%i) for i in MV};ms={i:textmask(v) for i,v in vs.items()}
    bg,k=fillbg(list(vs.values()),[~m for m in ms.values()])
    if not k.all():
        ix=distance_transform_edt(~k,return_distances=False,return_indices=True);LOG.append('영상 설명판 추정 화소 %d'%(~k).sum());bg=bg[tuple(ix)]
    for i,T in MV.items():
        v=bg.copy();o=rows(ms[i]);n=len(T);tp=3 if n==6 else 4;p=10 if n==6 else 11      # 원본 줄 간격은 10화소. 여섯 줄이 아니면 한 화소 넓혀 획이 붙지 않게
        py=[tp+p*j+4.5 for j in range(n)]
        for t,y in zip(T,py):
            x=5;f=WHITE
            if t[0]=='R': t=t[1:];f=RED
            if t[0]=='>': t=t[1:];x=24
            if t[0]=='●': a,_=mask('●',9)
            a,w=mask(t);b=ink(a);assert x+b[2]-b[0]<=144,(i,t,x+b[2]-b[0])
            draw(v,a,x,int(round(y-4.5))+(b[1]-TOP[9]),f)       # 갈무리9 한글 잉크는 3~11줄
        out['MOVIE_1_%02d'%i]=save('MOVIE_1_%02d'%i,v);LOG.append('MOVIE_1_%02d 원본 줄 %s'%(i,[(a,b,c,d) for a,b,c,d in o]))
RED=C(31,3,3)
def strips(out):
    A=[np.frombuffer(raw('MOVIE_2_%02d'%(5+k)),'u1').reshape(16,148).astype(np.int64) for k in range(22)]
    tm=[(a>=112)&(a<=127) for a in A];bg,k=fillbg(A,[~m for m in tm])
    if not k.all(): bg=bg[tuple(distance_transform_edt(~k,return_distances=False,return_indices=True))];LOG.append('제목 띠 추정 화소 %d'%(~k).sum())
    for j,t in enumerate(ST):
        x0,y0,x1,y1=ink(tm[j]);v=bg.copy();a,w=mask(t,'11c',1 if t[:2]=='SD' else 0);b=ink(a);assert 12+b[2]-b[0]<=145,('넘침',t)
        q=draw(v,a,12,3+b[1]-TOP['11c'],127,112);LOG.append('띠 %02d 원본 %s → %s'%(j,(x0,y0,x1,y1),q))
        out['MOVIE_2_%02d'%(5+j)]=v.astype('u1').tobytes()
# 원본 제목 글자에서 잰 색(흰색 → 하늘색)
GRAD=[C(*q) for q in((28,29,31),(31,31,31),(31,31,31),(31,31,31),(31,31,31),(28,29,31),(25,28,31),(23,27,31),(20,25,31),(18,24,31),(13,22,31))]
def panels(out):
    bl={96:load('SPSAVE_1_18'),80:load('SPSAVE_2_01')}
    for i,T in SV.items():
        n='SPSAVE_1_%02d'%i;v0=load(n);bg=bl[v0.shape[0]];v=bg.copy();m=(v0!=bg)&(v0<0x8000);m[:2]=0;m[-3:]=0;m[:,:3]=0;m[:,-3:]=0;o=[q for r in rows(m) if r[1]-r[0]>4 for q in cut(m,r)];T=list(T)
        # 노란(○×) 줄 찾기
        yel=lambda r:(np.array([sum(1 for q in v0[r[0]:r[1]].ravel() if rc(int(q))[0]>20 and rc(int(q))[1]>20 and rc(int(q))[2]<6)])>12)[0]
        Y=[r for r in o if yel(r)];Wt=[r for r in o if not yel(r)]
        if i>=19:      # 제목: 원본 가운데에 맞춰 기울인 굵은 글자, 줄별 원래 색
            r=Wt.pop(0);z=v0[r[0]:r[1]];cx=(r[2]+r[3]-1)/2;a=shear(mask(T.pop(0),'11b')[0]);b=ink(a);h=b[3]-b[1];y=int(round((r[0]+r[1]-1)/2-h/2))
            col=GRAD;dk=C(7,13,19)
            draw(v,a,int(round(cx-(b[2]-b[0])/2)),y,col,dk)
            LOG.append('%s 제목 원본 %s 폭%d → 폭%d 높이%d 그림자%s'%(n,r,r[3]-r[2],b[2]-b[0],h,rc(dk)))
        K=T[len(T)-len(Y):] if Y else [];L=T[:len(T)-len(Y)]
        x=min(r[2] for r in Wt);ys=[(r[0]+r[1]-1)/2 for r in Wt]
        if len(L)!=len(ys): LOG.append('%s 줄 수 다름 %d→%d'%(n,len(ys),len(L)));p=(ys[-1]-ys[0])/max(1,len(ys)-1) if len(ys)>1 else 11;ys=[ys[0]+p*j for j in range(len(L))]
        if i>=19: x=max(x,5);ys=[Wt[0][0]+4.5+11*j for j in range(len(L))]
        for t,y in zip(L,ys):
            a,w=mask(t);b=ink(a);assert x+b[2]-b[0]<=141,(n,t,x+b[2]-b[0]);draw(v,a,x+(1 if t[0]=='~' else 0),int(np.floor(y-4+.5))+(b[1]-TOP[9]))
        for t,r in zip(K,Y):       # ○× 아이콘은 원본 화소 그대로, 글자만 바꿈
            zz=m[r[0]:r[1]].any(0);e=r[2]
            while e<143 and (zz[e] or zz[e+1] or zz[e+2]) and e<r[2]+13: e+=1
            q=m[r[0]:r[1],:e];v[r[0]:r[1],:e][q]=v0[r[0]:r[1],:e][q]
            tx=np.where(m[r[0]:r[1],e:].any(0))[0][0]+e;a=shear(mask(t,9 if t!='OK' else 11)[0]);b=ink(a);h=b[3]-b[1];c0=Counter(int(c) for c in v0[r[0]:r[1],e:].ravel() if rc(int(c))[0]>24 and rc(int(c))[2]<6 and c<0x8000).most_common(1)[0][0]
            iy=np.where(q.any(1))[0];iy=r[0]+(iy[0]+iy[-1])/2
            if t=='OK': v[r[0]:r[1],e:]=v0[r[0]:r[1],e:]
            else: draw(v,a,tx,int(round(iy-h/2+.5)),c0,SH)
        out[n]=save(n,v)
def bars(out):
    ks=list(BAR);L=[np.hstack([load(n),load(nxt(n))]) for n in ks];blank=load('SPSAVE_2_13')
    ic=lambda v:np.array([[ (rc(int(q))[0]>rc(int(q))[2]+2) and q<0x8000 for q in r] for r in v])
    tm=[(v<0x8000) for v in L]
    for m in tm: m[:3]=0;m[14:]=0;m[:,:3]=0;m[:,293:]=0
    bg,k=fillbg(L,[~m for m in tm]);bg[:,:256]=blank;k[:,:256]=1
    if not k.all(): bg=bg[tuple(distance_transform_edt(~k,return_distances=False,return_indices=True))];LOG.append('도움말 띠 추정 화소 %d'%(~k).sum())
    for y in(13,14,15):
        for x in range(256,296): bg[y,x]=Counter([int(v[y,x]) for v in L if not(rc(int(v[y,x]))[0]>rc(int(v[y,x]))[2]+1)] or [0x8000]).most_common(1)[0][0]
    for n,v0,T in zip(ks,L,BAR.values()):
        m=v0!=bg;v=bg.copy()
        I=[[11,23],[82,93],[181,191]];M=[]      # 아이콘 자리는 여섯 띠가 모두 같음
        for a,b in((26,78),(96,179),(196,292)):
            q=np.where(m[:,a:b].any(0))[0]+a;M.append([q[0],q[-1]])
        for z in I: v[:,z[0]:z[1]+1]=np.where(m[:,z[0]:z[1]+1],v0[:,z[0]:z[1]+1],v[:,z[0]:z[1]+1])
        LOG.append('%s 아이콘 %s 글자 %s'%(n,[(int(a),int(b)) for a,b in I],[(int(a),int(b)) for a,b in M]))
        for t,z in zip(T,M):
            y=np.where(m[:,z[0]:z[1]+1].any(1))[0];a=shear(mask(t,11)[0]);b=ink(a);x=z[0]
            if b[2]-b[0]>z[1]-z[0]+7: a=shear(mask(t,'11c')[0]);b=ink(a)
            w=b[2]-b[0]
            assert x+w<293,(n,t)
            r=draw(v,a,x,int(round((y[0]+y[-1])/2-(b[3]-b[1])/2)),GOLD,C(7,6,0));LOG.append('   %s 원본 y%d~%d → %s'%(t,y[0],y[-1],r))
        out[n]=save(n,v[:,:256]);out[nxt(n)]=save(nxt(n),v[:,256:])
GOLD=C(30,25,0)
def aatext(t,fn,size,W,H,cx,cy,track=0):
    I=Image.new('L',(W*4,H*4));ft=ImageFont.truetype(fn,size*4);d=ImageDraw.Draw(I);w=ft.getlength(t)+track*4*(len(t)-1);x=cx*4-w/2
    for ch in t: d.text((x,cy*4),ch,font=ft,fill=255,anchor='lm');x+=ft.getlength(ch)+track*4
    return np.asarray(I.resize((W,H),Image.BOX)).astype(float)/255
def smooth(v,u):
    """못 얻은 배경 화소를 둘레 색으로 매끄럽게 메움(투명 화소는 건드리지 않음)"""
    u=u&(v!=0);ch=[((v>>q)&31).astype(float) for q in(0,5,10)];ok=(v!=0).astype(float)
    for _ in range(400):
        for c in ch:
            a=n=0
            for d,x in((1,0),(-1,0),(1,1),(-1,1)): w=np.roll(ok,d,x);a=a+np.roll(c,d,x)*w;n=n+w
            c[u]=(a/np.maximum(n,1))[u]
    o=v.copy();q=[np.rint(c).astype(np.int64) for c in ch];o[u]=(q[0]|q[1]<<5|q[2]<<10|0x8000)[u];return o
def title(out):
    N=['TITLE00_%02d'%i for i in range(2,8)];V=[load(n) for n in N]
    # 글자 자리: 초록 상태(03·04, 06·07)의 초록 화소 + 그림자
    def tm(a):
        g=np.array([[rc(int(q))[1]>rc(int(q))[0]+4 and rc(int(q))[1]>rc(int(q))[2]+4 for q in r] for r in a]);return g
    gA=tm(V[1]);gB=tm(V[4]);wide=lambda g:binary_dilation(g,np.ones((3,3)),iterations=1)|np.roll(np.roll(binary_dilation(g,np.ones((3,3))),1,0),1,1)
    mA,mB=wide(gA),wide(gB);T=['건담 특별영상','특별 팀 데이터']
    for s in range(3):
        a,b=V[s],V[s+3]
        for v0,m,g,t,n,other,mo in((a,mA,gA,T[0],N[s],b,mB),(b,mB,gB,T[1],N[s+3],a,mA)):
            bg=v0.copy();lim=np.zeros_like(m);lim[:,:104]=1;m=m&lim;u=m&~mo;bg[u]=other[u];k=~(m&mo);ix=distance_transform_edt(~k,return_distances=False,return_indices=True);bg=bg[tuple(ix)]
            if s==2: bg=smooth(bg,~k)
            x0,y0,x1,y1=ink(g&lim);best=None
            for z in np.arange(10,18,.25):
                w=aatext(t,'NanumSquareNeo-dEb.ttf',z,200,40,100,20);i=ink(w>.4)
                if i[2]-i[0]<=x1-x0+1 and i[3]-i[1]<=y1-y0+1: best=(z,i)
            z,i=best;f=aatext(t,'NanumSquareNeo-dEb.ttf',z,200,40,100,20,(x1-x0-(i[2]-i[0]))/(len(t)-1));i=ink(f>.4);ox=int(round((x0+x1)/2-(i[0]+i[2])/2));oy=int(round((y0+y1)/2-(i[1]+i[3])/2))
            G=np.zeros((24,128));
            ys,xs=np.where(f>0.02);G[ys+oy,xs+ox]=f[ys,xs];sh=np.maximum.reduce([np.roll(np.roll(G,1,0),1,1),np.roll(G,1,1),np.roll(G,1,0)])
            full=WHITE if s==0 else C(12,31,12);edge=C(15,15,15) if s==0 else C(0,21,0)
            v=bg.copy();v[sh>.35]=C(3,3,3);v[G>.2]=edge;v[G>.45]=C(24,24,24) if s==0 else C(3,31,3);v[G>.7]=full
            out[n]=save(n,v);LOG.append('%s 원본 글자 %s → %s 크기 %.2f'%(n,(x0,y0,x1,y1),(i[0]+ox,i[1]+oy,i[2]+ox,i[3]+oy),z))
    # 로고: 원본은 그대로 두고 빈 곳에 작은 한글 표기
    n='TITLE00_08';v=load(n);old=set(np.unique(v).tolist());w=max((q for q in old if q<0x8000),key=lambda q:sum(rc(q)));dk=min((q for q in old if q and sum(rc(q))<12),key=lambda q:sum(rc(q)))
    O=[(i,j) for i in(-1,0,1) for j in(-1,0,1)]
    before=v.copy()
    for t,x,y in LOGO:
        a,_=mask(t,9);b=ink(a);assert (v[y:y+b[3]-b[1]+1,x-1:x+b[2]-b[0]+1]==0).all(),('로고 침범',t);draw(v,a,x,y,w,dk,O)
    out[n]=save(n,v)
    n='TITLE00_18';v=load(n);o=rows(v!=0);LOG.append('저작권 %s 색 %s'%(o,[(rc(int(c)),q) for c,q in Counter(v.ravel().tolist()).most_common(6)]))
    full=max((int(c) for c in np.unique(v)),key=lambda q:sum(rc(q)));dk=Counter(int(c) for c in v.ravel() if c and sum(rc(int(c)))<20).most_common(1)[0][0]
    v[1:17,14:]=0;a,_=mask('소츠 에이전시·선라이즈',9);draw(v,a,16,5,full,dk,O);out[n]=save(n,v)
LOGO=[('SD건담',6,72),('G제네레이션',101,67),('프리미엄 디스크',101,77)]
def preview(out):
    os.makedirs('work/im2',exist_ok=True)
    for n,b in out.items():
        t=None
        try:t=tim.parse(b,0)
        except Exception:pass
        if t: Image.fromarray(tim.to_rgb(b,t)).save('work/im2/%s.png'%n)
        else:
            P=np.frombuffer(raw('MOVIE_2_02'),'<u2');a=P[np.frombuffer(b,'u1').reshape(16,148)];Image.fromarray(np.stack([(a&31)<<3,(a>>5&31)<<3,(a>>10&31)<<3],-1).astype('u1')).save('work/im2/%s.png'%n)
def _part(f): LOG.clear();o={};globals()[f](o);return o,list(LOG)
def make():
    """다섯 묶음을 동시에. 코드가 그대로면 지난 결과를 씀"""
    import hashlib,pickle
    from concurrent.futures import ProcessPoolExecutor
    k=hashlib.md5(open(os.path.abspath(__file__),'rb').read()).hexdigest();p='work/images.pkl'
    if os.path.exists(p):
        q=pickle.load(open(p,'rb'))
        if q[0]==k: LOG[:]=q[2];return q[1]
    out={}
    with ProcessPoolExecutor(4) as X: R=list(X.map(_part,['movie1','strips','panels','bars','title']))
    for o,l in R: out.update(o);LOG.extend(l)
    pickle.dump((k,out,LOG),open(p,'wb'));return out
if __name__=='__main__':
    o=make();preview(o);open('work/fit.txt','w',encoding='utf8').write('\n'.join(LOG));print(len(o),'장')
