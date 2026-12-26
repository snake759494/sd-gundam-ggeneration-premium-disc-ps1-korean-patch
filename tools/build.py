"""build.py : 원본 이미지 + 그림(images.py·thumbs) + 영상(work/new/*.str) → 한글판 .bin/.cue, .xdelta
   python tools/build.py [x]   (x 를 붙이면 xdelta 도 만듦)"""
import sys,os,shutil,glob,subprocess,pickle,hashlib,time;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import bpe,isow,iso0,images
SRC='SD Gundam - GGeneration (Premium Disc) (Japan).bin';OUT=SRC.replace('(Japan)','(Korean)')
FILES={'MOVIE_1':'MENU','MOVIE_2':'MENU','SPSAVE_1':'MENU','SPSAVE_2':'MENU','TITLE00':'DEMO'}
def cenc(b):
    """압축 결과 보관(같은 그림은 다시 압축하지 않음)"""
    os.makedirs('work/cz',exist_ok=True);p='work/cz/'+hashlib.md5(b).hexdigest()
    if os.path.exists(p): return open(p,'rb').read()
    e=bpe.enc(b);open(p,'wb').write(e);return e
def main():
    t=time.time();im=images.make()
    for p in glob.glob('work/thumb/*.raw'): im[os.path.basename(p)[:-4]]=open(p,'rb').read()
    D=iso0.Disc(SRC);W={n:(l,z) for n,l,z in D.walk()}
    if not os.path.exists(OUT): shutil.copyfile(SRC,OUT)
    f=open(OUT,'r+b')
    for n,d in FILES.items():
        P=bpe.Pack('work/ex/%s/%s.BIN'%(d,n));k=0
        for q,b in im.items():
            if q.rsplit('_',1)[0]!=n: continue
            i=int(q.rsplit('_',1)[1]);assert bpe.dec(P.e[i])[:4]==b[:4] or n=='MOVIE_2';P.e[i]=cenc(b);k+=1
        b=P.build();l,z=W['%s/%s.BIN'%(d,n)];cap=(z+2047)//2048*2048
        print(n,'%d장'%k,z,'→',len(b),'한도',cap);assert len(b)<=cap,'한도 넘음'
        isow.write(f,l,b+bytes(cap-len(b)))
    for p in sorted(glob.glob('work/new/*.str')):       # 영상: 2352바이트 섹터 그대로, 원래 자리·원래 길이
        n=os.path.basename(p)[:-4];w=[q for q in W if q.endswith('/'+n+'.STR')][0];l,z=W[w];b=open(p,'rb').read();assert len(b)==(z+2047)//2048*2352,(n,len(b),z);f.seek(l*2352);f.write(b);print(w)
    f.close();open(OUT[:-3]+'cue','w').write('FILE "%s" BINARY\n  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\n'%OUT)
    if 'x' in sys.argv[1:]:
        x=OUT[:-3]+'xdelta';subprocess.check_call(['./xdelta.exe','-e','-0','-S','none','-f','-s',SRC,OUT,x]);subprocess.check_call(['./xdelta.exe','-d','-f','-s',SRC,x,'work/chk.bin'])
        h=lambda p:hashlib.md5(open(p,'rb').read()).hexdigest();a,b=h(OUT),h('work/chk.bin');os.remove('work/chk.bin');assert a==b;print('xdelta 왕복 일치',a,os.path.getsize(x))
    print('%.0f초'%(time.time()-t))
if __name__=='__main__': main()
