"""playall.py 상태 : 22편을 에뮬 세 대에서 나눠 재생하며 화면을 찍음 → work/s/pl0~2.png (줄=영상 하나, 9장)"""
import sys,threading;sys.path.insert(0,'tools')
from emu import Emu
from PIL import Image
from concurrent.futures import ProcessPoolExecutor
def job(a):
    j,L,st=a;port=46911+j;e=Emu(port);import os
    S=Image.new('RGB',(9*213,len(L)*160));bad=[]
    for r,k in enumerate(L):
        e(cmd='load',path=os.path.abspath('work/s/%s.st'%st));e.run(10)
        for _ in range(k): e.tap('down',4,14)
        e.run(30);n={0:2700,1:6430}.get(k,960);e.tap('a',4,90)
        for c in range(9):
            if c<8: e.run((n-60)//8)
            else: e.run(300)
            e.shot('work/s/_%d.png'%port);i=Image.open('work/s/_%d.png'%port).convert('RGB');S.paste(i.resize((213,160)),(c*213,r*160))
    S.save('work/s/pl%d.png'%j);return j
if __name__=='__main__':
    with ProcessPoolExecutor(3) as P: print(list(P.map(job,[(0,[0,2,3,4,5,6,7,8],sys.argv[1]),(1,[1,9,10,11,12],sys.argv[1]),(2,list(range(13,22)),sys.argv[1])])))
