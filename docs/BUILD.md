# 직접 빌드하기

## 준비물
- 원본 디스크 이미지(README의 해시와 일치). 원본이 있는 폴더에 이 저장소의 `tools` 를 두고, 모든 명령은 그 폴더에서 실행합니다.
- Python 3.12 이상, `pip install pillow numpy scipy opencv-python numba capstone`
- 글꼴: `FONT_CREDITS.md` 참고 / xdelta3

## 순서
1. 원본의 `MENU/*.BIN`, `DEMO/TITLE00.BIN` 을 `work/ex` 에 꺼내고, `bpe.py` 의 `Pack` 으로 항목을 풀어 `work/im/<묶음>_<번호>.raw` 로 저장
2. `images.py` — 메뉴·타이틀 그림 글자
3. `mov.py` — 영상 화면 글자와 자막 (`movtext.py` 의 자료 사용)
4. `thumbs.py` — 영상 썸네일
5. `build.py x` — 한글판 BIN/CUE와 xdelta 작성, 왕복 검사

## 번역문
- `text/ko/movies.txt` — 영상별 `시작초<탭>끝초<탭>종류<탭>글`
- `text/ko/teamdata.txt` — 팀 데이터 메뉴와 메모리 카드 안내

읽기용으로 뽑은 것이고, 빌드에는 `movtext.py` 와 `images.py` 안의 글이 쓰입니다.

## 검수 도구
- `host.py`, `boot.py`, `emu.py`, `p.py` — 에뮬레이터 코어를 화면 없이 띄워 조작. 코어 위치는 환경변수 `CORE` 로 지정
- `playall.py` — 영상 22편을 게임 안에서 나눠 재생하며 화면 저장
- `edge.py` — 글자가 나타나고 사라지는 구간을 원본 프레임과 대조
- `movasr.py`, `asr2.py` — 음성 받아쓰기(자막 시각 재기)

도구는 제작 과정에서 쓴 그대로라 다른 환경에서는 손질이 필요할 수 있습니다.
