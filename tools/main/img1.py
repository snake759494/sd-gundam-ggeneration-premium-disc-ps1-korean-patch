"""img1.py : 본편 그림 글자 한글화. 원본 글자의 위치·높이·행별 색을 재서 같은 자리에 그린다."""
import sys,os,json
import numpy as np
from PIL import Image,ImageDraw
sys.path.insert(0,os.path.dirname(__file__))
import tim,images as I
from images import font,fitmask,grow,inkbox,GAL,GALB,size_for
I.NEO.update({k:os.path.join(I.ROOT,'..','NanumSquareNeo-%s.ttf'%k) for k in('aLt','bRg','cBd','dEb','eHv')})
SH=os.path.join(I.ROOT,'..','SeoulHangangEB.ttf');G9=os.path.join(os.path.dirname(GAL),'Galmuri9.ttf')
def mode(v): return int(np.bincount(np.asarray(v).ravel()).argmax())
def fills(r,skip):
    """행마다 가장 많은 글자색(빈 행은 이웃 행)"""
    f=[mode(q) if len(q) else -1 for q in([v for v in row if v not in skip] for row in r)]
    ok=[i for i,v in enumerate(f) if v>=0]
    return [f[min(ok,key=lambda k:abs(k-i))] for i in range(len(f))]
def outcol(r):
    p=np.pad(r,1);z=p==0;e=(z[:-2,1:-1]|z[2:,1:-1]|z[1:-1,:-2]|z[1:-1,2:])&(r!=0)
    return mode(r[e])
def T(a,x,y,w,h,text,fp='bRg',size=15,box='cell',th=104,spread=.12,H=None,out=None,shear=0):
    """투명 바탕 위 테두리 글자. box='cell'이면 칸 가운데, 'ink'면 원본 글자 상자에"""
    r=a[y:y+h,x:x+w];out=out or outcol(r);f=fills(r,(0,out));b=inkbox(r)
    x0,y0,x1,y1=(0,0,w,h) if box=='cell' else b
    m=np.zeros((h,w),bool);m[y0+1:y1-1,x0+1:x1-1]=fitmask(text,fp,x1-x0-2,y1-y0-2,H,'c',spread,size)>th
    if shear:
        im=Image.fromarray((m*255).astype(np.uint8)).transform((w,h),Image.AFFINE,(1,shear,-shear*h/2,0,1,0),Image.NEAREST);m=np.array(im)>127
    r[:]=0;r[grow(m)&~m]=out
    for j in range(h): r[j][m[j]]=f[j]
def over(a,x0,x1,y0,y1,bar,ref,text,E=14,fp=SH,cols=range(1,6),size=None,bold=True):
    """기울어진 띠에 걸친 큰 글자: 띠 무늬(45도)는 ref 행에서 되살리고 띠 위쪽은 투명으로"""
    r=a[y0:y1,x0:x1];f=fills(np.where(np.isin(r,list(cols)),r,0),(0,))
    for y in range(y0,y1):
        for x in range(x0,x1):
            a[y,x]=0 if y<bar else a[ref,max(0,x-(ref-y))]
        if y==bar and a[y,x1+1 if x1+1<a.shape[1] else x0-2]==15: a[y,x0:x1]=15
    m=np.zeros((y1-y0,x1-x0),bool);m[1:-1,1:-2]=fitmask(text,fp,x1-x0-3,y1-y0-2,None,'c',.16,size)>112
    if bold: m[:,1:]|=m[:,:-1].copy()                 # 원본 명조의 굵은 세로획에 맞춤
    r[grow(m)&~m]=E
    for j in range(y1-y0): r[j][m[j]]=f[j]
def band(a,x0,x1,y0,y1,cx,text,ink,fp=G9,size=10,out=None,align='c',th=112,shadow=None):
    """행마다 한 색인 띠 위의 글자. cx: 글자 없는 기준 열. ink: 색 또는 행별 목록"""
    r=a[y0:y1,x0:x1]
    r[:]=a[y0:y1,cx][:,None]
    m=np.zeros(r.shape,bool);k=1 if out else 0
    m[k:m.shape[0]-k,k:m.shape[1]-k]=fitmask(text,fp,x1-x0-2*k,y1-y0-2*k,None,align,.16,size)>th
    if out: r[grow(m)&~m]=out
    for j in range(y1-y0): r[j][m[j]]=ink if isinstance(ink,int) else ink[j]
def pitch(a,x,y,w,h,text,p,fp=GALB,size=12):
    """좁은 칸: 글자 간격을 p픽셀로 고정"""
    r=a[y:y+h,x:x+w];out=outcol(r);f=fills(r,(0,out));F=font(fp,size);b=F.getbbox('한');im=Image.new('L',(w,h),0);D=ImageDraw.Draw(im)
    for i,c in enumerate(text): D.text((1+i*p-F.getbbox(c)[0],(h-b[3]+b[1])//2-b[1]),c,fill=255,font=F)
    m=np.array(im)>112;r[:]=0;r[grow(m)&~m]=out
    for j in range(h): r[j][m[j]]=f[j]
def cursor(a):
    for y,row in[(32,[(224,32,'분리')]),(48,[(224,32,'수리')]),(64,[(224,32,'변형')]),(80,[(224,32,'회수')]),
      (96,[(0,32,'이동'),(32,32,'공격'),(64,32,'출격'),(96,32,'상승'),(128,32,'하강'),(160,32,'부상'),(192,31,'잠수'),(224,32,'살포')]),
      (112,[(0,32,'탈출'),(32,32,'접속'),(64,32,'폭발'),(96,39,'후면'),(135,41,'전면'),(176,38,'더미')]),
      (128,[(0,32,'확정'),(32,39,'발사')]),(144,[(102,34,'돌입')]),(208,[(168,32,'발사'),(200,32,'보급')]),(224,[(168,32,'강하'),(200,31,'출항')])]:
        for x,w,t in row: T(a,x,y,w,16,t)
    T(a,214,112,42,16,'교란막',GALB,12,spread=.16)
    T(a,96,208,30,14,'전투',box='ink',size=14)
    for x,c in zip((4,28,52,76,100,124),'반격방어회피'): T(a,x,224,16,16,c,box='cell',size=15)
def cell(a,x,y,n,ch,H,fp='dEb'):
    r=a[y:y+n,x:x+n];big=n>30
    f=font(fp,size_for(fp,H));ref=f.getbbox('한');b=f.getbbox(ch)
    im=Image.new('L',(n,n),0);ImageDraw.Draw(im).text(((n-b[2]+b[0])//2-b[0],(n-ref[3]+ref[1])//2-ref[1]),ch,fill=255,font=f)
    m=np.array(im)>110;E=outcol(r)
    if big: o=r.copy();fl=[11]*18+[3]*10+[2]*6+[1]*6;r[:]=0;r[grow(m)&~m]=E
    else: fl=None;o=r.copy();r[:]=0
    if big:
        for j in range(n): r[j][m[j]]=fl[j]
    else:                                   # 원본: 위에서 아래로 1→7 단계, 테두리는 A·9·8
        c=[1,1,1,1,1,1,2,2,3,3,3,4,4,4,5,5,5,5,6,6,6,6,6,6];e=[10]*5+[9]*7+[8]*4+[7]*3+[8]*5
        q=grow(m)&~m
        for j in range(n): r[j][q[j]]=e[j];r[j][m[j]]=c[j]
def mapfont(a):
    for i,c in enumerate('전멸목적달성'): cell(a,i*40,0,40,c,34)
    for i,c in enumerate('종전협정점령'): cell(a,i*40,40,40,c,34)
    for i,c in enumerate('본거지'): cell(a,i*40,80,40,c,34)
    keep=a[126:145,214:224].copy()
    for x,y,s in[(120,80,'강하출항낙'),(120,104,'귀함격납'),(0,128,'승설치잠수부입구조'),(0,152,'회복중포획발사상승충')]:
        for i,c in enumerate(s): cell(a,x+i*24,y,24,c,20)
    r=a[152:176,232:256];cell(a,232,152,24,'돌',20)
def newwin(a):
    T(a,48,104,60,15,'원호사격',GALB,12);T(a,108,104,30,15,'있음',GALB,12);T(a,138,104,30,15,'없음',GALB,12)
    # 反撃不能: 텍스처 오른쪽 끝과 다음 줄 왼쪽 끝에 나뉘어 있음
    s=np.concatenate([a[104:119,246:256],a[120:135,0:44]],1);n=np.zeros_like(s)
    m=np.zeros(s.shape,bool);m[1:-1,1:-1]=fitmask('반격불능',GALB,s.shape[1]-2,13,None,'c',.3,12)>112
    n[grow(m)&~m]=10;n[m]=5
    a[104:119,240:256]=0;a[104:119,246:256]=n[:,:10]
    a[120:136,0:44]=0;a[120:135,0:44]=n[:,10:]
    T(a,176,176,63,15,'종전협정',size=14);T(a,48,192,63,15,'검색설정',size=14)
    T(a,52,208,60,15,'장착가능',size=14);T(a,112,208,46,15,'우주용',size=14)
    T(a,161,208,32,15,'공중',size=14);T(a,193,208,32,15,'지상',size=14);T(a,225,208,31,15,'수중',size=14)
    T(a,1,240,62,15,'강화가능',size=14);T(a,114,240,60,15,'작전목적',size=14)
def effect(a):
    for x,t in[(0,'회피'),(32,'방어'),(64,'공격'),(96,'반격'),(128,'직격')]: T(a,x,96,32 if x<128 else 31,15,t,size=14)
    T(a,160,96,57,15,'원호사격',size=13);T(a,217,96,39,15,'교란막',GALB,12)
def hensei(a):
    T(a,22,1,26,13,'개발',box='cell',size=13)
    T(a,20,17,28,14,'구입',size=13);T(a,20,33,28,14,'매각',size=13)
    for y,t,w in[(48,'렌탈',48),(64,'서포트',48),(80,'해체',32),(96,'생산',32),(128,'편성',32),(144,'대기',32),(160,'이동',32),(176,'변형',32),(192,'강화',32),(224,'정리',32)]: T(a,0,y,w,16,t)
    T(a,0,240,48,16,'발진중지',GALB,12)
    pitch(a,33,152,22,16,'자군',10,G9,10);T(a,79,152,50,16,'발진등록',GALB,12)
    T(a,161,224,24,16,'전환',GALB,12)
    plan(a)
def plan(a):
    a[59:75,240:243]=a[59:75,248][:,None];band(a,163,240,59,75,248,'생산LIST삭제',15,GAL,12,out=14)
    for x in(64,128,176,224):      # 開発案A~D: 案A 글자는 그대로 두고 '개발안'을 좁은 칸에
        w=24;r=a[87:102,x:x+w];f=[13]+[12]*2+[11]*3+[10]*3+[9]*3+[8]*3
        for j in range(15): r[j]=f[j]
        m=np.zeros(r.shape,bool);m[1:-1,1:]=fitmask('개발',GAL,w-1,13,None,'c',.05,12)>112
        r[grow(m)&~m]=14;r[m]=15
def meet1(a):
    plan(a);band(a,1,32,8,22,0,'설계안',15,G9,10,out=14)
    pitch(a,0,32,22,16,'자군',10,G9,10)
    for y,t,w in[(48,'전체확보',48),(64,'전체등록',48),(80,'해체',32),(96,'전체해체',48),(112,'확보',32),(128,'등록',32),(144,'설계',32),(160,'해제',32),(176,'변형',32)]:
        T(a,0,y,w,16,t,*((GALB,12) if len(t)>2 else ('bRg',15)))
    T(a,209,176,47,16,'전체해제',GALB,12)
KANA='あいうえおかきくけこさしすせそたちつてとなにぬねのはひふへほまみむめもやゆよらりるれろわをんがぎぐげござじずぜぞだぢづでどばびぶべぼぱぴぷぺぽぁぃぅぇぉゃゅょっアイウエオカキクケコサシスセソタチツテトナニヌネノハヒフヘホマミムメモヤユヨラリルレロワヲンガギグゲゴザジズゼゾダヂヅデドバビブベボパピプペポァィゥェォャュョッヴ'
def meet2(a,key):
    assert len(KANA)==161,len(KANA)
    for i,c in enumerate(KANA):
        y,x=divmod(i,16);k=key.get(c);r=a[y*16:y*16+16,x*16:x*16+16];r[:]=0
        if not k: continue
        m=np.zeros((16,16),bool);m[1:-1,1:-1]=fitmask(k,'cBd',14,14,13)>112
        r[grow(m)&~m]=2;r[m]=1
def strip(a,x,y,x1,t):
    """왼쪽이 비스듬한 작은 띠의 글자(行별 한 색)"""
    v=[1,1,1,2,2,3,3,4,4,5,5]
    for j in range(11):
        k=np.where(a[y+j,x:x+16]==15)[0][-1]+1;a[y+j,x+k:x+x1]=v[j]
    m=fitmask(t,G9,35,11,None,'c',.2,10)>112;r=a[y:y+11,x+12:x+47]
    r[m]=14
def honkyo(a):
    over(a,40,86,80,102,90,103,'포획')
    for y,t in[(181,'만능형'),(197,'우주형'),(213,'지상형'),(229,'수중형')]: strip(a,0,y-1,48,t)
def honhen(a):
    over(a,48,93,66,88,76,88,'편성')
    over(a,48,89,98,120,108,120,'자군')
    over(a,24,75,226,248,236,248,'생산')
    # MS開発: 開가 두 조각에 걸쳐 있음 → 이어 붙여 그린 뒤 다시 나눔
    s=np.concatenate([a[64:92,184:256],a[96:124,184:256]],1)
    over(s,65,110,2,24,12,24,'개발')
    a[64:92,184:256]=s[:,:72];a[96:124,184:256]=s[:,72:]
    r=a[16:25,240:256];r[:]=1                         # 強化 작은 표
    m=np.zeros((9,16),bool);m[1:8,1:15]=fitmask('강화',I.GAL7,14,7,None,'c',0,8)>112
    for j,v in enumerate([1,2,3,4,4,4,3,2,1]): r[j][m[j]]=v
def opmenu(a):
    for box,t,bar,ref in[((187,237,28,51),'설정',38,51),((139,185,65,87),'편성',74,87),((81,127,212,234),'개발',221,234)]:
        over(a,*box,bar,ref,t)
    for x,y,t in[(0,172,'만능형'),(160,172,'우주형'),(208,172,'지상형'),(0,188,'수중형')]: strip(a,x,y,48,t)
def meet0(a):
    for box,t,bar,ref in[((38,87,32,54),'확보',42,54),((157,203,32,54),'정산',42,54),((194,240,72,94),'등록',82,94),((83,128,112,134),'설계',122,134)]:
        over(a,*box,bar,ref,t,bold=t!='설계')
def stage(a): over(a,40,138,40,62,50,62,'대전 설정')
def prof(a):
    def big(x0,x1,y,t,cx):
        r=a[y:y+26,x0:x1];base=a[y:y+26,cx].copy();base[:8]=0;base[21:]=0;r[:]=base[:,None]
        m=fitmask(t,SH,x1-x0-1,26,24,'c',.2);m=np.pad(m,((0,0),(0,1)));m[:,1:]=np.maximum(m[:,1:],m[:,:-1].copy())
        for j in range(26):
            b=8<=j<=20;top=10 if j in(8,20) else 11 if b else [5,7,8,8,8,8,8,8][j] if j<8 else [8,8,8,7,5][j-21]
            for i in range(x1-x0):
                v=m[j,i]
                if v>150: r[j,i]=top
                elif v>40: r[j,i]=5 if b else max(1,top-3)
    big(1,63,0,'전함',150);big(76,137,0,'특수',150);big(1,59,96,'극비',60)
    for i,c in enumerate('아카사타나하마야라와'):
        X=64+40*(i%4);Y=144+16*(i//4);r=a[Y+1:Y+12,X:X+40]
        v=[1,2,2,3,4,4,5,5,6,7,7]
        m=np.zeros((13,40),bool);m[0:13,14:30]=fitmask(c,GAL,16,13,None,'c',0,12)>112
        for j in range(11):
            xs=np.where(r[j]==9)[0];b=[k for k in xs if 6<k<20];e=xs[-1];s=max(k for k in b)+1 if b else 16
            r[j,s:e]=v[j]
            for k in range(s,e):
                if m[j+1,k]: r[j,k]=10
                elif m[j,k-1]: r[j,k]=12
def ttl(a):
    r=a[65:75,24:54]
    for j in range(10): r[j]=a[65+j,110]
    m=fitmask('전투',GALB,30,10,None,'c',.2,12)>112
    for j,v in enumerate([5,5,4,3,2,1,2,3,4,5]): r[j][m[j]]=v
def bwn(a):
    v=[2,2,1,2,4,2,2,1,2,2,2,2,2]
    for y0,y1,x1,t,w in((82,94,229,'빔 코팅',58),(112,126,211,'빔 교란막',66)):
        r=a[y0:y1,140:x1];r[:]=0;hh=y1-y0;W=x1-140
        m=np.zeros((hh,W),bool);m[1:-1,3:-5]=fitmask(t,GALB,W-8,hh-2,None,'c',.35,12)>112
        im=Image.fromarray((m*255).astype(np.uint8)).transform((W,hh),Image.AFFINE,(1,.25,-1.5,0,1,0),Image.NEAREST);m=np.array(im)>127
        r[grow(m)&~m]=7
        for j in range(hh): r[j][m[j]]=v[j%13]
SLOC=['사이드 5 - 루움 우주역 -','사이드 7 우주역','루나 II 우주역','뉴욕','중앙아시아 지역','오데사 지역','동남아시아 지역','오데사 지역','캘리포니아 베이스 지역','북아일랜드 지역','자브로 지역','사이드 6 우주역','솔로몬 우주역','사이드 5 - 텍사스 존 -','사이드 6 우주역','콘페이토 우주역','아 바오아 쿠 우주역','토린턴 지역','킴벌라이트 지역','달','콘페이토 우주역','아일랜드 이즈','그립스 1 우주역','달','자브로 지역','북미','북미 히코리 지역','뉴 홍콩','달 궤도 우주역','달','킬리만자로','다카르','그립스 2 우주역','제단의 문','샹그릴라','문 문','다카르','더블린 지역','사이드 3 우주역','5th 루나','루나 II 우주역','액시즈']
def aa(shape,text,fp,size,cx,top,h):
    f=font(fp,size);b=f.getbbox(text);r=f.getbbox('한');W=b[2]-b[0]
    im=Image.new('L',(shape[1],shape[0]),0);ImageDraw.Draw(im).text((int(round(cx-W/2))-b[0],top+(h-(r[3]-r[1]))//2-r[1]),text,fill=255,font=f)
    return np.array(im).astype(int),W
LV=[0,7,1,2,3,4,5,6,8]                       # 어두움→밝음 번호
def slogo(a,n):
    xs=np.where((a!=0).any(0))[0];ys=np.where((a!=0).any(1))[0];g=np.where(np.diff(xs)>9)[0]
    ue=xs[g[0]]+1 if len(g) else 95
    left=a[:,xs[0]:ue].copy();t=SLOC[n-1];f=font(SH,12);b=f.getbbox(t);W=b[2]-b[0]
    tot=left.shape[1]+18+W;x=(256-tot)//2;a[:]=0;a[:,x:x+left.shape[1]]=left
    im=Image.new('L',(256,32),0);r=f.getbbox('한');cy=(ys[0]+ys[-1]+1)//2
    ImageDraw.Draw(im).text((x+left.shape[1]+18-b[0],cy-(r[3]-r[1])//2-r[1]),t,fill=255,font=f)
    m=np.array(im).astype(int);g=grow(m>60)&(a==0);a[g]=7
    k=m>20;a[k]=np.array(LV)[np.clip((m*8+127)//255,1,8)][k]
def mlogo(a,n,title):
    ys=np.where(((a!=0)&(a!=7)).any(1))[0];cut=ys[np.where(np.diff(ys)>3)[0][0]] if (np.diff(ys)>3).any() else 24
    y2=ys[ys>cut][0];y1=ys[0];a[:]=0
    for t,size,top,h in((('제%d화'%n if n<42 else '최종화'),15,y1,13),(title,19,y2,18)):
        m,W=aa(a.shape,t,'dEb',size,128,top,h)
        if W>250: m,W=aa(a.shape,t,'dEb',16,128,top,h)
        s=np.roll(np.roll(m>110,3,0),7,1);a[s&(a==0)]=7      # 원본의 번진 그림자
        a[grow(m>90)]=7
        k=m>20;a[k]=np.array(LV)[np.clip((m*8+127)//255,1,8)][k]
def e16(g,n,nth,fn):
    d=bytearray(g.get(n));o,t=tim.find(bytes(d))[nth];im=t['img'];z=im['w']*im['h']
    v=np.frombuffer(bytes(d),'<u2',z,im['off']).reshape(im['h'],-1).copy();q=v.astype(int)
    rgb=np.stack([q&31,q>>5&31,q>>10&31],-1)*255.0/31;o=rgb.copy();new=fn(rgb);ch=np.abs(new-o).sum(-1)>3
    c=np.clip(np.round(new*31/255),0,31).astype(int);w=c[...,0]|c[...,1]<<5|c[...,2]<<10|0x8000
    stp=mode(v>>15);w=w if stp else np.maximum(w&0x7fff,1);v[ch]=w[ch]
    d[im['off']:im['off']+z*2]=v.astype('<u2').tobytes();g.put(n,bytes(d))
def inpaint(rgb,box,mask,rad=4):
    import cv2
    x0,y0,x1,y1=box;r=rgb[y0:y1,x0:x1];r[:]=cv2.inpaint(np.clip(r,0,255).astype(np.uint8),mask.astype(np.uint8),rad,cv2.INPAINT_TELEA)
def text16(rgb,cx,cy,t,fp,size,col,sh=(1,1),slant=0,dark=(12,14,20),a=1.0,outline=False):
    f=font(fp,size);b=f.getbbox(t);W=b[2]-b[0]+16;H=b[3]-b[1]+4;S=4;F=font(fp,size*S);B=F.getbbox(t)
    im=Image.new('L',(W*S,H*S),0);ImageDraw.Draw(im).text(((W*S-B[2]+B[0])//2-B[0],2*S-B[1]),t,fill=255,font=F)
    if slant: im=im.transform(im.size,Image.AFFINE,(1,slant,-slant*H*S/2,0,1,0),Image.BICUBIC)
    m=np.array(im.resize((W,H),Image.LANCZOS))/255.0*a;x=int(cx-W/2);y=int(cy-H/2)
    if outline: I.paint(rgb,grow((m>.25)).astype(float)*.85,x,y,dark)
    elif sh: I.paint(rgb,np.minimum(1,m*.9),x+sh[0],y+sh[1],dark)
    I.paint(rgb,m,x,y,col)
def emblem(x0,y0,x1,y1,t,size=12):
    def f(rgb):
        import cv2
        r=rgb[y0:y1,x0:x1];l=r@np.array([.3,.59,.11]);sa=r.max(-1)-r.min(-1);bg=cv2.medianBlur(np.clip(l,0,255).astype(np.uint8),15).astype(float)
        m=((sa<75)&(l>95)&(r[...,2]>r[...,0]-12)|(np.abs(l-bg)>30)&(sa<75)).astype(np.uint8);m=cv2.dilate(m,np.ones((3,3),np.uint8));m[1:,1:]|=m[:-1,:-1].copy()
        col=np.median(r[(l>np.percentile(l,96))&(sa<75)],0) if ((l>np.percentile(l,96))&(sa<75)).any() else (180,200,200)
        inpaint(rgb,(x0,y0,x1,y1),m,2)
        text16(rgb,(x0+x1)/2,(y0+y1)/2,'- %s -'%t,'cBd',size,col,slant=.2)
        return rgb
    return f
def title(rgb):
    import cv2
    x0,y0,x1,y1=186,201,312,212;r=rgb[y0:y1,x0:x1];lo=r.min(-1);sat=r.max(-1)-lo
    m=((lo>95)&(sat<40)).astype(np.uint8);m[:,:0]=0;m=cv2.dilate(m,np.ones((3,3),np.uint8))
    inpaint(rgb,(x0,y0,x1,y1),m,3)
    text16(rgb,251,207,'소쓰에이전시·선라이즈',GAL,12,(205,205,205),outline=True)
    text16(rgb,75,17,'SD건담 G제네레이션',GAL,12,(235,235,235),outline=True)
    return rgb
def gp(rgb):
    r=rgb[147:164,172:310];l=r.min(-1);import cv2
    m=cv2.dilate((l>70).astype(np.uint8),np.ones((3,3),np.uint8));inpaint(rgb,(172,147,310,164),m,3)
    text16(rgb,240,155,'기동전사 건담 0083','cBd',12,(255,255,255),sh=None);return rgb
def logo29(rgb): text16(rgb,75,80,'SD건담 G제네레이션',GAL,12,(215,220,225),outline=True);return rgb
def keikoku(rgb):
    o=rgb.copy();red=o[:78];g=[red[j].max(0) for j in range(78)]
    rgb[8:80]=0
    f=font('eHv',74);t='경고';b=f.getbbox(t);im=Image.new('L',(256,72),0);w=b[2]-b[0]
    ImageDraw.Draw(im).text((131-w//2-b[0],36-(b[3]-b[1])//2-b[1]),t,fill=255,font=f);m=np.array(im)/255.0
    for j in range(72): rgb[8+j]=np.outer(m[j],g[min(77,8+j)] if g[min(77,8+j)].sum()>60 else g[14 if j<20 else 74])
    btn=[(151,132,167,150),(102,150,119,168)];K=[o[y0:y1,x0:x1].copy() for x0,y0,x1,y1 in btn]
    rgb[98:]=0
    def seg(parts,cy):
        F=font('dEb',13);W=sum(F.getlength(s) if isinstance(s,str) else 19 for s,_ in parts);x=128-W/2
        for s,c in parts:
            if isinstance(s,str):
                w=F.getlength(s);im=Image.new('L',(256,20),0);r=F.getbbox('한');ImageDraw.Draw(im).text((x,10-(r[3]-r[1])/2-r[1]),s,fill=255,font=F)
                I.paint(rgb,np.array(im)/255.0,0,cy-10,c);x+=w
            else:
                q=K[s];h=q.shape[0];rgb[cy-h//2:cy-h//2+h,int(x)+1:int(x)+1+q.shape[1]]=q;x+=19
    W=(255,255,255);R=(248,40,16);Y=(248,232,64)
    seg([('이 모드를 실행하고 게임을 종료하면',W)],108);seg([('CONTINUE 데이터',R),('가 사라집니다.',W)],121)
    seg([('실행을 중지하려면 ',Y),(0,0),(' 버튼을,',Y)],142);seg([('실행하려면 ',Y),(1,0),(' 버튼을 눌러 주세요.',Y)],160)
    return rgb,np.abs(o-rgb).sum(-1)>0
def ed4(g,n,o,fn):
    d=bytearray(g.get(n));t=dict(tim.find(bytes(d)))[o];a=I.load(d,t);fn(a);I.store(d,t,a);g.put(n,bytes(d))
def build(g,W,key=None):
    A='DATA/1/'
    for fn,lst in((cursor,[(A+'MAPSYS/CURSOR.TIM',0),(A+'MTIMPK/MAPTIM.PKD',0x3d18)]),(mapfont,[(A+'MAPSYS/MAP_FONT.TIM',0),(A+'MTIMPK/MAPTIM.PKD',0xbf18)]),
        (newwin,[(A+'STATUS/NEWWIN.TIM',0),(A+'MTIMPK/MAPTIM.PKD',0x1c198)]),(effect,[(A+'MTIMPK/MAPTIM.PKD',0x242d8),(A+'MAPWPN_E/KANI00.TIM',0)]),
        (hensei,[('DATA/5/HONHEN/HENSEI1.TIM',0)]),(meet1,[('DATA/5/MEETING/MEET01.TIM',0)]),(lambda a:meet2(a,key or {}),[('DATA/5/MEETING/MEET02.TIM',0)]),
        (honkyo,[('DATA/5/HONHEN/HONKYO0.TIM',0)]),(honhen,[('DATA/5/HONHEN/HON_HEN.TIM',0)]),(opmenu,[('DATA/5/HONHEN/OPMENU.TIM',0)]),(meet0,[('DATA/5/MEETING/MEET00.TIM',0)]),
        (stage,[('DATA/5/STAGE/STAGE.PKD',0x20)]),(prof,[('DATA/4/PROF/PROF_TIM.PKD',0x12e40)]),(ttl,[(A+'TITLE/TTL_TIM.PKD',0x8078)]),(bwn,[(A+'BTLWIN/BWN_TIM.PKD',0x20)])):
        for n,o in lst: ed4(g,n,o,fn)
    ti=[' '.join(x.split()) for x in json.load(open(os.path.join(I.ROOT,'work/tr/ko/text_x.json'),encoding='utf8'))['S_TITLE'].splitlines() if x.strip()]
    if len(ti)!=42: W.append('제목 수 %d'%len(ti))
    for i in range(1,43):
        ed4(g,A+'SLOGO/SLOGO_%02d.TIM'%i,0,lambda a:slogo(a,i));ed4(g,A+'MLOGO/MLOGO_%02d.TIM'%i,0,lambda a:mlogo(a,i,ti[i-1]))
    I.edit8(g,'DATA/5/STAGE/KEIKOKU.TIM',0,keikoku)
    e16(g,A+'TITLE/TTL_TIM2.PKD',0,title);e16(g,A+'EYECUT/EC_GP.TIM',0,gp)
    for n,f in((28,emblem(110,124,210,142,'푸른 부대')),(29,logo29),(31,emblem(98,124,226,142,'검은 삼연성')),(32,emblem(94,152,230,171,'진홍의 번개')),(33,emblem(80,196,246,214,'솔로몬의 흰 늑대'))):
        e16(g,A+'EMBLEM/EMBLEM%02d.TIM'%n,0,f)
