"""stg.py 포트 스테이지… : 개발 메뉴로 스테이지에 들어가 해설·시작 이벤트를 끝까지 넘기며 찍음 → work/s/g/NN.png, 상태 저장 work/s/g/NN.st"""
import sys,os,numpy as np;sys.path.insert(0,'tools')
from emu import Emu
from PIL import Image,ImageDraw
P=int(sys.argv[1]);e=Emu(P);os.makedirs('work/s/g',exist_ok=True)
MAX=int(os.environ.get('MAX','70'))
def pic():
    p='work/s/_%d.png'%P;e.shot(p);i=Image.open(p).convert('RGB').copy()
    if i.width>400: i=i.resize((350,240))
    return i.resize((350,240)) if i.size!=(350,240) else i
def W(a,h): e(cmd='write',addr=a,hex=h)
def go(n,base):
    e(cmd='load',path=os.path.abspath('work/s/%s.st'%base));e.run(5)
    I=[];e.tap('a',4,200)
    for k in range(3): W('800b838c','%02x'%n);e.tap('a',4,1) if k==0 else e.run(1)
    W('800b838c','%02x'%n);e.run(170);I.append(pic())
    e.run(500);I.append(pic())
    top=lambda i:np.asarray(i)[8:30,90:260].max()
    for k in range(90):
        e.run(90)
        if top(pic())>100: break
    e.run(150);I.append(pic())
    e.tap('down',4,30);e.tap('down',4,30);e.tap('a',4,200)
    for k in range(12):
        if top(pic())>100: break
        e.run(60)
    if n>1: e.run(120)
    I.append(pic());last=None;same=0
    if n>1:
        for b in['down']*3: e.tap(b,4,25)
        I.append(pic());e.tap('a',4,120);I.append(pic())
    for k in range(MAX):
        e.tap('a',4,100);i=pic();b=np.asarray(i).astype(int)
        same=same+1 if last is not None and np.abs(b-last).mean()<.9 else 0;last=b
        if same>=5: break
        if not same: I.append(i)
    e(cmd='save',path=os.path.abspath('work/s/g/%02d.st'%n))
    c=8;w,h=262,180;S=Image.new('RGB',(w*c,h*((len(I)+c-1)//c)))
    for k,i in enumerate(I): S.paste(i.resize((w,h),Image.LANCZOS),(k%c*w,k//c*h))
    S.save('work/s/g/%02d.png'%n);print(n,len(I),'끝' if same>=3 else '한도',flush=True)
for n in sys.argv[3:]: go(int(n),sys.argv[2])
