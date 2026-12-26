"""fix1.py : 본편 고정 문자열(EXE·오버레이), 8x16 글꼴, PARA 이름표"""
import json,struct,re,os
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import tim,para1
from ko import encode,KMAP
from extract_g1 import pkd
M=json.load(open('work/codes12.json',encoding='utf8'))
SYM={}
for i,c in enumerate(M):
    if i<=20 or 32<=i<=72 or c in 'Ξαβγν' or c in 'ⅠⅡⅢ■': SYM.setdefault(c,i)
SLOT=[i for i in range(1,511) if i not in SYM.values()]
Z={' ':'　','.':'．',',':'、','·':'・','-':'－',"'":'′','~':'～','+':'＋','%':'％','?':'？','*':'＊','/':'／','(':'（',')':'）','[':'［',']':'］',':':'：','=':'＝'}
RANK={'伍長':'하사','軍曹':'중사','曹長':'상사','少尉':'소위','中尉':'중위','大尉':'대위','少佐':'소령','中佐':'중령','大佐':'대령','少将':'소장','中将':'중장','大将':'대장','将軍':'장군','摂政':'섭정','総帥':'총수','公王':'공왕'}
KEYS='가간강건게겐고골곤공구군그근글기김나난네넨노논누니닉다단대데덴도돈두듀드디딘라란람랄래랜러레렌로론루룬류르리린릴마만말매머메멜모몬무미민밀바반발배버베벤벨보본부브블비빌빈사산살상샤서석선성세센셀소손수슈스승시신실아안알암애앤야에엔엘영예오올완용우운원월유윤으은을이인일임자잔장재저전정제젠조존종주준중즈지진천철체카칸칼케켄코콘쿠크키킨타탄터테텐토톤트티틴파팔페펜포폰프플피핀필하한할해햄허헨현형호혼홀화환황휘휴희'
def syllables():
    s=json.load(open('work/syl_para.json'));s=set(s)|set(''.join(RANK.values())+'노멀강화인간뉴타입턴에전멸본거지점령작전달성적군승리')
    k=[];free=len(SLOT)-len(s)
    for c in '김박영현준윤철최훈후희흐': 
        if c not in s and free>0: s.add(c);free-=1
    return sorted(s)
def conv(t,codes):
    r=[]
    for c in t:
        if c in codes: r.append(codes[c]);continue
        c=Z.get(c,c)
        if c in SYM: r.append(SYM[c]);continue
        c=chr(ord(c)+0xfee0) if '!'<=c<='~' else c
        if c not in SYM and c.upper() in SYM: c=c.upper()
        r.append(SYM[c])
    return r
def cond(ch,_f={}):
    f=_f.setdefault(0,ImageFont.truetype('work/galmuri/Galmuri11-Condensed.ttf',12))
    im=Image.new('L',(8,16),0);ImageDraw.Draw(im).text((0,1),ch,fill=255,font=f);return np.array(im)>127
def fonts(g,codes):
    for n,style in(('DATA/1/FONT/F816.TIM',0),('DATA/1/FONT/FONT_816.TIM',1)):
        e=bytearray(g.get(n));o=tim.parse(bytes(e),0)['img']['off'];p=np.frombuffer(bytes(e[o:o+32768]),np.uint8)
        a=np.stack([p&15,p>>4],-1).reshape(256,256).copy()
        def cell(c): r,q=divmod(c,32);return a[r*16:r*16+16,q*8:q*8+8]
        for c in SLOT: cell(c)[:]=0
        for ch,c in list(codes.items())+[(',',SYM['、'])]:
            m=cond(ch);x=cell(c);x[:]=0
            if style:
                s=np.zeros_like(m);s[1:,:]|=m[:-1];s[:,1:]|=m[:,:-1];s[1:,1:]|=m[:-1,:-1];x[s]=2;x[m]=1
            else: x[m]=15
        e[o:o+32768]=(a[:,0::2]|(a[:,1::2]<<4)).astype(np.uint8).tobytes();g.put(n,bytes(e))
ST={0:96,1:76,2:96,3:76,4:76,5:44,6:44,7:44,8:44,9:44,10:44,11:44,12:44,13:44}
def para(g,W):
    codes={c:SLOT[i] for i,c in enumerate(syllables())}
    fonts(g,codes)
    T=json.load(open('work/tr/ko_para.json',encoding='utf8'));n='DATA/PARA/PARA.PKD';d=bytearray(g.get(n));E=pkd(bytes(d))
    for k,rs in ST.items():
        o,s=E[k]
        for r in range(s//rs):
            a=o+r*rs;H=struct.unpack_from('<%dH'%(rs//2),d,a);z=0
            while 0<H[z]<512 and z<15: z+=1
            if not z: continue
            full=z
            while 0<H[full]<512: full+=1
            J=''.join(M[c] for c in H[:full]);t=T.get(J)
            if t is None: t=T.get(''.join(M[c] for c in H[:z]))
            if t is None:
                j=''.join(M[c] for c in H[:z])
                if not re.fullmatch('Ｎ[０-９]+',j): W.append('PARA 번역 없음 %d %d %s'%(k,r,j))
                continue
            # 게임은 '［' 뒤를 화면에 안 보여 준다 → 구분 표시는 반드시 대괄호로
            if '［' in J and '[' not in t: t=re.sub(r'\(([^()]*)\)$',r'[\1]',t)
            if '［' not in J: t=re.sub(r'\[1\]$','',t)
            cs=conv(t,codes)
            if len(cs)>15: W.append('PARA 길이 '+t);cs=cs[:15]
            struct.pack_into('<15H',d,a,*(cs+[0]*(15-len(cs))))
    o,s=E[14]
    for r in range(s//100):
        a=o+r*100;H=struct.unpack_from('<50H',d,a);out=[]
        for f,w in((0,12),(12,12),(24,22)):
            h=H[f:f+w]
            if w==12 and all(h) or not any(h): pass
            j=''.join(M[c] if c else '' for c in h)
            t={'なし':'없음','コア・ブロック・システム':'코어블록 시스템','脱出機能':'탈출 기능'}.get(j) or para1.AB.get(j)
            if t is None:
                if re.search('[ぁ-んァ-ヴ一-龠]',j): W.append('능력 번역 없음 '+j)
                out+=list(h);continue
            cs=conv(t,codes)
            if len(cs)>w: W.append('능력 길이 %d %s'%(w,t));cs=cs[:w]
            out+=cs+[0]*(w-len(cs))
        struct.pack_into('<46H',d,a,*out)
    g.put(n,bytes(d));return codes
SJ={'　スロット１　':'　 슬롯1  ','スロット１－Ａ':'슬롯 1-A','　スロット２　':'　 슬롯2  ','スロット２－Ａ':'슬롯 2-A','　いいですか？　':' 괜찮습니까?','　上書きしても　':'  덮어써도  ','フォーマットして':' 포맷해서','ＬＯＡＤしますが':'LOAD해도','よろしいですか？':'괜찮습니까?','ＳＡＶＥしますが':'SAVE해도',
'　　データではありません　':'  데이터가 아닙니다','　　このモードが可能な　　':' 이 모드에 쓸 수 있는','※※※使用不可です※※※　':'※※※사용 불가 ※※※','※※※このデータは※※※　':'※※※이 데이터는※※※','　　　壊れています　　　　':'   손상되었습니다','　　　　異常です　　　　　':'    이상합니다','　　　　データが　　　　　':'    데이터가','　　　　足りません　　　　':'    모자랍니다','　　　空きブロックが　　　':'    빈 블록이','　　　見つかりません　　　':'   찾을 수 없습니다','　　　　ファイルが　　　　':'    파일을','　　　　存在します　　　　':'   존재합니다','　　　既にファイルが　　　':'   이미 파일이','　　　されていません　　　':'  되어 있지 않습니다','　　　フォーマット　　　　':'     포맷','通信エラーが発生しました　':'통신 에러가 발생했습니다','不良カード、もしくは　　　':'  불량 카드이거나','　　差さっていません　　　':'  꽂혀 있지 않습니다','　　メモリーカードが　　　':'   메모리 카드가','メモリーカードを抜かないで下さい':'메모리 카드를 빼지 마십시오',
'　　全話クリア　　　':'ＡＬＬ　ＣＬＥＡＲ　','第？？話までクリア　':'Ｓ？？　ＣＬＥＡＲ　','マルチタップが差されていません！':'멀티탭이 연결되지 않았습니다!','　マルチタップとコントローラを　':' 멀티탭과 컨트롤러를','　接続して下さい。　　　　　　　':' 연결해 주십시오.','　コントローラ１の（×）ボタン　':' 컨트롤러1의 (×)버튼으로','　でタイトルに戻ります。　　　　':' 타이틀로 돌아갑니다.','　　完成度　%s％':'  완성도 %s%',
'セーブデータ作成':'세이브 작성','＜振動＞テスト':'<진동>테스트','パッド・テスト':'패드 테스트','ＶＯＩＣＥ再生':'VOICE재생','ＭＯＶＩＥ再生':'MOVIE재생','ＳＥチェック':'SE 체크','ＢＧＭテスト':'BGM테스트','キャラクタ顔表示':'캐릭터얼굴표시','戦闘ユニット表示':'전투 유닛 표시','マップ兵器：演出':'맵 병기:연출','マップ兵器：デモ':'맵 병기:데모','エンディング画面':'엔딩 화면','プロフィール画面':'프로필 화면','清算／勝敗画面':'정산/승패','ミーティング画面':'미팅 화면','本拠地内画面':'본거지화면','編成画面':'편성화면','ステージ画面':'스테이지','戦闘画面':'전투화면','マップ画面':'맵 화면','はい　':'예  ','いいえ':'아니오'}
TI={'Ｇジェネレーション':'ＧＧＥＮＥＲＡＴＩＯＮ'[:9],'サバイバル':'ＳＵＲＶＩ','ミッショナブル':'ＭＩＳＳＩＯＮ','図鑑：':'ＤＡＴ','第？？話':'Ｓ？？　','第？？面':'Ｍ？？　','ターン':'Ｔ　　'}
def sj(b,L,W,tag):
    for jp,ko in L.items():
        j=jp.encode('cp932');k=encode(ko)
        if len(k)>len(j): W.append('%s 길이 %s'%(tag,ko));k=k[:len(j)]
        k+=b'\x81\x40'*((len(j)-len(k))//2)+bytes((len(j)-len(k))%2)
        n=0;p=0
        while (p:=b.find(j+b'\0',p))>=0:
            if b[p-1]==0 or tag!='O_SETUP' and b[p-1]<0x81: b[p:p+len(j)]=k;n+=1
            p+=len(j)
        if not n: W.append('%s 원문 없음 %s'%(tag,jp))
def u16(b,o,jp,ko,codes,W,n=None):
    n=n or len(jp);H=struct.unpack_from('<%dH'%len(jp),b,o)
    if ''.join(M[c] if c<512 else '?' for c in H)!=jp: W.append('코드 원문 불일치 %x %s'%(o,jp));return
    cs=conv(ko,codes);assert len(cs)<=n,ko
    struct.pack_into('<%dH'%n,b,o,*(cs+[0]*(n-len(cs))))
def exe(e,codes,W):
    b=bytearray(e);sj(b,SJ,W,'EXE')
    a=0x2cd38
    while a<0x2cf58:
        s=bytes(b[a:a+64]).decode('cp932')
        for j,k in TI.items(): s=s.replace(j,k)
        b[a:a+64]=s.encode('cp932');a+=68
    u16(b,0x2ac3e,'ノーマル','노멀',codes,W);u16(b,0x2ac4a,'強化人間','강화인간',codes,W);u16(b,0x2ac54,'ニュータイプ','뉴타입',codes,W)
    o=0x2ac60
    for j,k in RANK.items():
        u16(b,o,j[0],k[0],codes,W);u16(b,o+4,j[1],k[1],codes,W);o+=6
    for ch,c in codes.items(): b[0x2a7d4+2*c:0x2a7d6+2*c]=KMAP[ch]
    b[0x2a7d4+2*16:0x2a7d6+2*16]='，'.encode('cp932')
    return bytes(b)
def mev(n,d):
    b=bytearray(d)
    if n=='O_MEV_S2':
        j='レビル将軍　申し上げます。$k'.encode('cp932');o=d.index(j);assert d[o+len(j)]==0
        k=encode('레빌 장군, 아룁니다.$k');b[o:o+len(j)]=k+bytes(len(j)-len(k))
    return bytes(b)
def keymap(b,codes):
    ks=[c for c in KEYS if c in codes];o=0x2e6b0;i=0;P=[]
    for o in range(0x2e6b0,0x2e808,2):
        c=struct.unpack_from('<H',b,o)[0]
        if c: P.append(o)
    if len(ks)<len(P): ks=sorted(ks+[c for c in sorted(codes) if c not in ks][:len(P)-len(ks)])
    elif len(ks)>len(P): ks=[ks[i*len(ks)//len(P)] for i in range(len(P))]
    return P,ks
def glyphkeys(codes):
    """원래 가나 → 새 음절 (MEET02 자판 그림용)"""
    b=open('work/d1/OVL/O_SETUP.BIN','rb').read();C=json.load(open('work/codes12.json',encoding='utf8'))
    return {C[struct.unpack_from('<H',b,o)[0]]:c for o,c in zip(*keymap(b,codes))}
def ovl(n,d,codes,pool,W):
    b=bytearray(d)
    if n=='O_MAP': sj(b,{'捕獲数　オーバー':'포획 수 초과','終戦協定しますが':'종전 협정합니다','よろしいですか？':'괜찮습니까?'},W,n)
    if n=='O_RESULT':
        for o,j,k in((0x30e8,'ターンに','턴에'),(0x30f0,'を全滅',' 전멸'),(0x30fe,'の本拠地を占領',' 본거지 점령'),(0x310c,'作戦達成','작전달성'),(0x311c,'敵軍１敵軍２敵軍３','적군1적군2적군3'),(0x3130,'勝利','승리')): u16(b,o,j,k,codes,W)
    if n=='O_SETUP':
        P,ks=keymap(b,codes)
        for o,c in zip(P,ks): struct.pack_into('<H',b,o,codes[c])
        print('이름 자판',len(P),''.join(ks))
    return bytes(b)
