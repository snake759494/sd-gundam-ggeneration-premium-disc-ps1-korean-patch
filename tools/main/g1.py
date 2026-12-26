"""g1.py : 본편 GG_DATA 디렉터리·파일 읽기 (EXE 0x800102dc, 12바이트 항목: 섹터, 바이트수, 이름포인터)"""
import struct,os
EXE='work/d1/SLPS_015.60';O=0x8000F800;DIR=0xadc
_c={}
def ents():
    if 'e' not in _c:
        d=open(EXE,'rb').read();E=[];o=DIR
        while True:
            s,z,n=struct.unpack_from('<3I',d,o)
            if s==0xffffffff: break
            E.append((d[n-O:d.index(b'\0',n-O)].decode(),s,z));o+=12
        _c['e']=E
    return _c['e']
def get(n):
    if 'm' not in _c: _c['m']={a:(s,z) for a,s,z in ents()};_c['f']=open('work/d1/GG_DATA.BIN','rb')
    s,z=_c['m'][n];_c['f'].seek(s*2048);return _c['f'].read(z)
