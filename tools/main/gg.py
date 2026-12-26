"""gg.py : GG_DATA 파일 읽기 헬퍼"""
import sys,os;sys.path.insert(0,os.path.dirname(__file__))
from ggfs import load
_E=None
def ents():
    global _E
    if _E is None: _E={n:(s,c) for n,s,c in load()}
    return _E
def get(name,src='work/d1/GG_DATA.BIN'):
    s,c=ents()[name];f=open(src,'rb');f.seek(s*2048);return f.read(c*2048)
if __name__=='__main__':
    d=get(sys.argv[1]);open(sys.argv[2],'wb').write(d)
