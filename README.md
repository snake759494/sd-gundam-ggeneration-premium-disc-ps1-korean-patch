# SD건담 G제네레이션 / 프리미엄 디스크 (PS1) 비공식 한글패치

PS1 일본판 『SDガンダム GGENERATION』 본편과 프리미엄 디스크의 비공식 한국어 패치입니다. 모든 글을 직접 번역했습니다.

| 게임 | 패치 | 설명 |
| --- | --- | --- |
| **SD건담 G제네레이션** (본편, SLPS-01560 Rev 1) | [v1.0 다운로드](../../releases/tag/v1.0) | 이 문서 |
| **SD건담 G제네레이션 프리미엄 디스크** (SLPS-01561) | [v1.0 다운로드](../../releases/tag/v1.0) | [docs/PREMIUM_DISC.md](docs/PREMIUM_DISC.md) |

[기술 설명](docs/TECHNICAL_MAIN.md) · [재빌드](docs/BUILD_MAIN.md) · [글꼴](docs/FONT_CREDITS.md) · [변경 기록](CHANGELOG.md) · [권리 안내](RIGHTS.md)

두 게임의 패치는 릴리즈 v1.0 하나에 함께 있습니다. 본편은 `SDGundam_GGeneration_PS1_KO_v1.0.xdelta` (약 55MB), 프리미엄 디스크는 `SDGundam_GGeneration_PremiumDisc_PS1_KO_v1.0.xdelta` (약 75MB)이며 모두 무압축입니다. 게임 원본과 완성 이미지는 제공하지 않습니다.

![타이틀](docs/images/main/01_title.png)

## 게임 소개

『SD건담 G제네레이션』은 1998년 반다이가 PS1으로 낸 턴제 시뮬레이션 게임입니다. SD 크기의 모빌슈트를 생산·개발·설계해 부대를 꾸리고, 일년전쟁부터 「역습의 샤아」까지 우주세기 건담의 싸움을 따라갑니다.

- **SITUATION MODE** — 원작의 전투를 스테이지로 진행
- **TRAINING MATCH MODE** — 부대끼리 겨루는 대전
- **PROFILE MODE** — 만난 기체와 인물을 모으는 도감

## 적용할 원본

| 항목 | 값 |
| --- | --- |
| 원본 | 일본판 Rev 1 (SLPS-01560), Track 1 |
| 원본 BIN 크기 | 607,596,864 바이트 |
| 원본 BIN MD5 | `2a1c7831d67d0e46c8a9d86755ce10c4` |
| 원본 BIN SHA-1 | `7bae399e5d2b466756fff8e059d66f31a683b67c` |
| 원본 BIN SHA-256 | `eb027b9fe307df1104e796b9a2a2753233f09259b7aa6b638598d3b7f75abdf3` |
| xdelta 크기 | 57,995,204 바이트 |
| xdelta SHA-256 | `13f6fb1e22852cd7a409247838bb9fa08d8911e9b0487a4186728c91cbac7aaf` |
| 결과 BIN 크기 | 607,596,864 바이트 (원본과 같음) |
| 결과 BIN MD5 | `39c242e429b6775ed6a686946e6d9e08` |
| 결과 BIN SHA-256 | `60ecb92959937f7261d77a51b05c4ac4155f99e21d655e369c1ba7aab1d5779e` |
| Track 2 (음악, 패치하지 않음) MD5 | `b0a2cabf160b2a0afc3197929d4fe378` |

## 적용 방법
1. 위 해시와 일치하는 **원본 `.bin` 2개와 `.cue`** 를 준비합니다. CHD·PBP·ECM 등으로 변환한 이미지나 Rev 1이 아닌 초판에는 적용할 수 없습니다.
   ```powershell
   Get-FileHash -Algorithm MD5 -LiteralPath '.\SD Gundam - GGeneration (Japan) (Rev 1) (Track 1).bin'
   ```
2. xdeltaUI 같은 도구로 **Track 1** 에 xdelta를 적용합니다. (Patch = xdelta, Source File = 원본 Track 1 BIN, Output File = 새 파일명)
   ```
   xdelta3 -d -s "SD Gundam - GGeneration (Japan) (Rev 1) (Track 1).bin" SDGundam_GGeneration_PS1_KO_v1.0.xdelta "SD Gundam - GGeneration (Rev 1) (Korean) (Track 1).bin"
   ```
3. 원본 `.cue` 를 복사해 이름을 바꾸고, Track 1의 `FILE "..."` 줄을 새 BIN 파일명으로 고칩니다. Track 2는 원본 파일을 그대로 씁니다.
4. 만들어진 `.cue` 를 DuckStation 등 PS1 에뮬레이터에서 실행합니다.

원본에서 만든 **상태저장(세이브 스테이트)** 은 불러오지 마세요. 옛 실행 파일이 들어 있어 글자가 깨집니다.

## 한글화 범위
- 이벤트 대사 2,333개, 전투 대사 5,519개, 스테이지 해설과 엔딩
- PROFILE MODE 도감(기체·인물·함선 설명과 이름)
- 유닛·무기·인물·계급·옵션 파츠 이름, 작전실·미팅룸·맵·정산·메모리 카드 화면
- 스테이지 제목, 메뉴 단추 같은 그림 글자. 원래 자리와 크기에 맞춰 다시 그림
- 캐릭터 이름 입력 자판을 한글로 변경
- 이벤트 영상 8편의 음성 자막 81개
- 타이틀 로고는 가리지 않고 작은 한글을 덧붙임
- 모든 글을 직접 번역 (기계 번역 사용하지 않음)
- 글꼴: 작은 글자는 갈무리(늘리거나 줄이지 않음), 그 밖은 나눔스퀘어 네오·서울한강체

### 그대로 둔 것
- 원래 영문인 메뉴와 글자, 음성과 음악은 원본 그대로입니다.
- 메모리 카드에 저장되는 제목은 PS1 본체가 읽는 데이터라 일본어로 남아 있습니다.

## 확인 범위와 알려진 한계
- 원본 → xdelta → 결과가 바이트 단위로 같은 것을 확인했습니다.
- 에뮬레이터(mednafen PSX 코어, 헤드리스)에서 전원을 켠 뒤 타이틀·작전실·미팅룸·맵 메뉴를 열어 보고, **전 42화의 시작 이벤트**와 초반(화에 따라 첫 턴 도중~몇 턴), 이벤트 영상, 엔딩과 스태프롤을 화면으로 확인했습니다. 화 이동과 도감 해금에는 메모리 치트를 썼습니다.
- 42화를 정식으로 처음부터 끝까지 클리어한 것은 아닙니다. 후반 턴이나 클리어 때 나오는 이벤트 대사, 전투 대사의 상당수는 **글자 수·제어 코드·글꼴 검사**로만 확인했습니다.
- 메모리 카드 저장·불러오기를 확인했고, 프리미엄 디스크 한글판에서 저장한 특별 팀 데이터 1종을 불러와 부대와 이름이 제대로 나오는 것을 확인했습니다. 2인 대전은 진행해 보지 않았습니다.
- 이벤트 영상 자막은 귀로 들은 내용을 옮긴 것이라 일부 대사는 원문과 다를 수 있고, 알아들을 수 없는 외침에는 자막을 넣지 않았습니다.
- 일반 플레이로는 열 수 없는 개발자용 전투 시험 화면의 글자는 깨져 보입니다.
- **실기에서는 확인하지 않았습니다.**

문제를 발견하면 Issues에 상황과 화면을 함께 알려 주세요.

## 스크린샷
| | |
| --- | --- |
| ![이벤트 영상 자막](docs/images/main/02_movie.png)<br>이벤트 영상 자막 | ![스테이지 제목](docs/images/main/03_stage.png)<br>스테이지 제목 |
| ![이벤트 대사](docs/images/main/03b_event.png)<br>이벤트 대사 | ![전투 대사](docs/images/main/08_battle.png)<br>전투 대사 |
| ![전투 창](docs/images/main/07_vs.png)<br>전투 창 | ![작전실](docs/images/main/04_ops.png)<br>작전실 |
| ![생산 LIST](docs/images/main/05_make.png)<br>생산 LIST | ![옵션 파츠 구입](docs/images/main/06_option.png)<br>옵션 파츠 구입 |
| ![캐릭터 등록 (한글 이름 자판)](docs/images/main/09_name.png)<br>캐릭터 등록 (한글 이름 자판) | ![PROFILE MODE 도감](docs/images/main/10_profile.png)<br>PROFILE MODE 도감 |

## 재빌드
번역문(`text/ko/main`)과 제작 도구(`tools/main`)를 공개합니다. 방법은 [docs/BUILD_MAIN.md](docs/BUILD_MAIN.md)를 보세요. 게임 원본·글꼴 파일은 넣지 않았습니다.
