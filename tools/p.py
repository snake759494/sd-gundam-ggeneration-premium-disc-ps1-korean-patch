"""p.py 포트 이름 명령… : 명령마다 화면을 찍어 한 장으로 모음(같은 화면은 생략). 명령: 버튼[:대기] run:N load:상태 save:상태 w:주소:헥스 rep:N:버튼:대기"""
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from emu import Emu
from PIL import Image
_C={}
def go(port,name,cmds,cols=4,scale=1):
    e=_C.get(port) or _C.setdefault(port,Emu(port));I=[];last=None
    def snap():
        nonlocal last
        p='work/s/_%d.png'%port;e.shot(p)
        try:i=Image.open(p).convert('RGB').copy()
        except Exception: return
        if i.width>800: i=i.resize((i.width//2,i.height//2)) if i.height>300 else i.resize((i.width//2,i.height))
        b=i.tobytes()
        if b!=last: I.append(i);last=b
    for a in cmds:
        q=a.split(':')
        if q[0]=='run': e.run(int(q[1]))
        elif q[0]in('load','save'): e(cmd=q[0],path=os.path.abspath('work/s/%s.st'%q[1]));continue
        elif q[0]=='w': e(cmd='write',addr=q[1],hex=q[2]);continue
        elif q[0]=='talk':
            # 화면이 되풀이될 때까지 확인 단추: talk:최대:대기[:찍기간격]
            seen=[];n=0
            for _ in range(int(q[1])):
                e.tap('a',4,int(q[2]));n+=1
                if len(q)>3 and n%int(q[3]): continue
                snap()
                if len(seen)>5 and set(seen[-5:])=={last}: break
                seen.append(last)
            continue
        elif q[0]=='rep':
            for _ in range(int(q[1])): e.tap(q[2],4,int(q[3]));snap()
            continue
        else: e.tap(q[0],4,int(q[1]) if len(q)>1 else 30)
        snap()
    if I:
        w=max(i.width for i in I);h=max(i.height for i in I);c=min(cols,len(I));r=(len(I)+c-1)//c
        S=Image.new('RGB',(w*c,h*r))
        for k,i in enumerate(I): S.paste(i,(k%c*w,k//c*h))
        S.save('work/s/%s.png'%name)
    print(name,len(I))
if __name__=='__main__': go(int(sys.argv[1]),sys.argv[2],sys.argv[3:])
