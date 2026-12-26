# 본편 직접 빌드하기

## 준비물
- 원본 디스크 이미지(README의 해시와 일치). 원본 폴더 아래 `main` 폴더를 만들고 `tools/main` 의 내용을 `main/tools` 에 둡니다. 모든 명령은 `main` 에서 실행합니다.
- Python 3.12 이상, `pip install pillow numpy scipy opencv-python numba capstone`
- 글꼴: `FONT_CREDITS.md` 참고 / xdelta3

## 순서
1. `iso.py` 로 `SLPS_015.60`, `GG_DATA.BIN`, `OVL/*.BIN`, `MOVIE/*.STR` 을 `work/d1` 에 꺼냅니다.
2. `extract_g1.py`, `text1.py`, `names1.py` — 글 추출
3. 번역문을 `work/tr/ko/*.json` (`{"id": "글"}`) 으로 준비합니다. 이 저장소의 `text/ko/main` 은 읽기용이며 `[id]` 가 그대로 적혀 있습니다.
4. `movtr1.py` — 이벤트 영상 자막 → `work/new`
5. `build1.py 출력.bin` — 글꼴·프로그램·글·그림·영상을 모두 넣은 BIN 작성

## 검수 도구
- `host.py`, `emu.py`, `q.py` — 에뮬레이터 코어를 화면 없이 띄워 조작. 코어 위치는 환경변수 `CORE`
- `stg.py`, `auto.py` — 스테이지 시작 이벤트 넘기기, 턴 자동 진행
- `namechk.py` — 이름 표기 통일 검사

일본어 원문이 들어가는 중간 자료는 넣지 않았고, 도구는 제작 과정에서 쓴 그대로라 다른 환경에서는 손질이 필요할 수 있습니다.
