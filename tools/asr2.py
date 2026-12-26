"""asr2.py 이름:언어[:시작-끝] … : 문장·단어 시각까지 다시 받아쓰기"""
import sys;sys.path.insert(0,'tools');import movasr as M
from faster_whisper import WhisperModel
m=WhisperModel('mobiuslabsgmbh/faster-whisper-large-v3-turbo',device='cpu',compute_type='int8',cpu_threads=5,local_files_only=True)
for a in sys.argv[1:]:
    n,l,*r=a.split(':');A=M.audio(*M.W[n]);o=0
    if r: s,e=map(float,r[0].split('-'));A=A[int(s*16000):int(e*16000)];o=s
    g,_=m.transcribe(A,language=l,beam_size=5,condition_on_previous_text=False,temperature=0.0,word_timestamps=True)
    print('##',a)
    for s in g: print('%.1f-%.1f %.2f %s | %s'%(s.start+o,s.end+o,s.avg_logprob,s.text,' '.join('%.1f%s'%(w.start+o,w.word) for w in s.words)),flush=True)
