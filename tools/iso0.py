import struct,sys,glob
class Disc:
    def __init__(s,p): s.f=open(p,'rb')
    def sec(s,l): s.f.seek(l*2352+24); return s.f.read(2048)
    def read(s,l,n):
        k=(n+2047)//2048; s.f.seek(l*2352); d=s.f.read(k*2352)
        return b''.join(d[i*2352+24:i*2352+2072] for i in range(k))[:n]
    def walk(s,l=None,n=None,p=''):
        if l is None:
            pv=s.sec(16); l,n=struct.unpack('<I',pv[158:162])[0],struct.unpack('<I',pv[166:170])[0]
        d=s.read(l,n);i=0
        while i<n:
            L=d[i]
            if not L: i=(i//2048+1)*2048; continue
            e=d[i:i+L]; nm=e[33:33+e[32]]
            el,en=struct.unpack('<I',e[2:6])[0],struct.unpack('<I',e[10:14])[0]
            i+=L
            if nm in(b'\0',b'\1'): continue
            nm=nm.decode('latin1').split(';')[0]
            if e[25]&2: yield from s.walk(el,en,p+nm+'/')
            else: yield p+nm,el,en
def src(): return glob.glob('SD Gundam*(Japan).bin')[0]
if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf8')
    d=Disc(src())
    for x in d.walk(): print(*x)
    print(d.sec(16)[:200])
