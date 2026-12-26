"""edge.py : 글자마다 원본에서 실제로 보이는 구간을 재어 사건 구간(f0~f1)과 견줌. 어긋난 것만 출력"""
import sys;sys.path.insert(0,'tools')
import numpy as np,cv2,mov,movtext,mvsheet as S
from scipy.ndimage import binary_dilation
from concurrent.futures import ProcessPoolExecutor
def one(n):
    ev=[e for e in movtext.EV[n] if e['box'] and e['f1']-e['f0']>2 and not any(i['keys'] or callable(i['clip']) for i in e['items'])];o=[]
    if not ev: return o
    need=set();R={}
    for k,e in enumerate(ev):
        r=e['ref'] if e['ref'] is not None else (e['f0']+e['f1'])//2;R[k]=r;need|={r}|set(range(e['f0']-6,e['f0']+4))|set(range(e['f1']-4,e['f1']+6))
    F={i:S.pic(h,b).astype(np.int16) for i,x,h,b in S.frames(n) if i in need}
    for k,e in enumerate(ev):
        I=F[R[k]];x0,y0,x1,y1=e['box'];x1=min(x1,I.shape[1]);y1=min(y1,I.shape[0]);c=mov.keymask(I[y0:y1,x0:x1],e['key'],e['thr']);rg=binary_dilation(c,iterations=3)&~binary_dilation(c,iterations=1)
        if c.sum()<8 or rg.sum()<8: continue
        def q(f):
            if f not in F: return None
            a=F[f][y0:y1,x0:x1].mean(2);b=I[y0:y1,x0:x1].mean(2);m=c|rg;a=a[m]-a[m].mean();b=b[m]-b[m].mean();return round(float((a*b).sum()/(np.sqrt((a*a).sum()*(b*b).sum())+1)),2)
        pre=[(f,q(f)) for f in range(e['f0']-3,e['f0']+2)];post=[(f,q(f)) for f in range(e['f1']-2,e['f1']+3)]
        t=e['items'][0]['t'] if e['items'] else '-';bad=[]
        if (pre[2][1] or 0)>.75: bad.append('앞에 더 있음 %s'%pre)
        if (post[2][1] or 0)>.75: bad.append('뒤에 더 있음 %s'%post)
        if e['a']==1 and (pre[3][1] or 0)<.4: bad.append('앞이 이름 %s'%pre)
        if e['a']==1 and (post[1][1] or 0)<.4: bad.append('뒤가 늦음 %s'%post)
        if bad: o.append('%s %s %d-%d %s'%(n,t,e['f0'],e['f1'],' / '.join(bad)))
    return o
if __name__=='__main__':
    with ProcessPoolExecutor(4) as P:
        for r in P.map(one,sys.argv[1:] or list(movtext.EV)): print('\n'.join(r)) if r else 0
