"""q.py 포트 이름 [칸수] 명령… : p.py 와 같되 화면을 350×240 으로 맞추고, '-' 로 시작하는 명령은 찍지 않음. 'N*(명령)' 은 N번 되풀이"""
import sys,os,re;sys.path.insert(0,'tools')
from emu import Emu
from PIL import Image
def norm(p):
    i=Image.open(p).convert('RGB').copy()
    return i if i.size==(350,240) else i.resize((350,240),Image.BOX if i.width>=700 else Image.NEAREST)
def go(port,name,cmds,cols=5):
    e=Emu(port);I=[];last=None;C=[]
    for a in cmds:
        m=re.match(r'(\d+)\*(.+)$',a);C+=[m.group(2)]*int(m.group(1)) if m else [a]
    for a in C:
        z=a[0]=='-';q=a.lstrip('-').split(':')
        if q[0]=='run': e.run(int(q[1]))
        elif q[0]in('load','save'): e(cmd=q[0],path=os.path.abspath('work/s/%s.st'%q[1]));continue
        elif q[0]=='w': e(cmd='write',addr=q[1],hex=q[2]);continue
        else: e.tap(q[0],4,int(q[1]) if len(q)>1 else 30)
        if z: continue
        p='work/s/_%d.png'%port;e.shot(p);i=norm(p);b=i.tobytes()
        if b!=last: I.append(i);last=b
    c=min(cols,len(I)) or 1
    S=Image.new('RGB',(354*c,244*((len(I)+c-1)//c)),(90,0,0))
    for k,i in enumerate(I): S.paste(i,(k%c*354,k//c*244))
    S.save('work/s/%s.png'%name);print(name,len(I))
if __name__=='__main__':
    a=sys.argv[3:];c=int(a.pop(0)) if a[0].isdigit() else 5
    go(int(sys.argv[1]),sys.argv[2],a,c)
