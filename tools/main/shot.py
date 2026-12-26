"""shot.py 포트 이름 명령… : 끝 장면 한 장만 work/shots/이름.png (320×240 표시 크기, 2배)"""
import sys,os;sys.path.insert(0,'tools')
from q import go,norm
os.makedirs('work/shots',exist_ok=True)
P=int(sys.argv[1]);go(P,'_sh%d'%P,[a if a.startswith(('load','save','w')) or '*' in a else '-'+a if not a.startswith('-') else a for a in sys.argv[3:]]+['run:1'])
i=norm('work/s/_%d.png'%P);i=i.crop((15,0,335,240));i.resize((640,480),0).save('work/shots/%s.png'%sys.argv[2])
