"""movasr.py k n : 영상 음성 받아쓰기(로컬) → work/mov/asr_<이름>.json"""
import sys,os,json;sys.path.insert(0,'tools')
import numpy as np, xadec
from iso0 import Disc,src
from scipy.signal import resample_poly
P=src();W={n.split('/')[-1][:-4]:(l,s//2048) for n,l,s in Disc(P).walk() if n.endswith('.STR')}
def audio(lba,n):
    f=open(P,'rb');f.seek(lba*2352);st=[0,0,0,0];L=[];R=[]
    for i in range(n):
        s=f.read(2352)
        if s[18]&0x20 and s[18]&4:
            l,r=xadec.decode_sector(s[24:24+2304],st);L+=l;R+=r;ci=s[19]
    a=(np.array(L[:len(R)],float)+np.array(R,float))/2/32768
    return resample_poly(a,160,189 if ci&4 else 378).astype(np.float32)
if __name__=='__main__':
    from faster_whisper import WhisperModel
    model=WhisperModel('Systran/faster-whisper-large-v3',device='cpu',compute_type='int8',cpu_threads=5,local_files_only=True)
    for nm in sorted(W)[int(sys.argv[1])::int(sys.argv[2])]:
        o='work/mov/asr_%s.json'%nm
        if os.path.exists(o): continue
        a=audio(*W[nm]);r=[]
        for vad in(False,):
            segs,_=model.transcribe(a,language='en' if 'CM_06' in nm and 0 else 'ja',vad_filter=vad,beam_size=5,condition_on_previous_text=False)
            r.append([(round(s.start,2),round(s.end,2),s.text,round(s.avg_logprob,2),round(s.no_speech_prob,2)) for s in segs])
        json.dump(r,open(o,'w',encoding='utf8'),ensure_ascii=False,indent=0);print(nm,len(a)/16000,float(np.abs(a).max()),flush=True)
