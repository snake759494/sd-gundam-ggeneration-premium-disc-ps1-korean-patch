"""GG_DATA.BIN 디렉터리 (EXE 0x80028f28, 8바이트 항목: packed(섹터20|크기섹터12), 이름포인터)"""
import struct
EXE='work/d1/SLPS_022.00'; O=0x8000F800
def load(exe=None):
    d=open(exe or EXE,'rb').read()
    n=8300
    ents=[]
    for i in range(n):
        p,np=struct.unpack_from('<II',d,0x80028f28-O+i*8)
        nm=d[np-O:d.index(b'\0',np-O)].decode()
        ents.append((nm,p&0xfffff,p>>20))
    return ents
if __name__=='__main__':
    e=load()
    for nm,s,c in e: print(s,c,nm)
    print(len(e))
