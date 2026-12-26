# SD건담 G제네레이션 프리미엄 디스크 (PS1) 비공식 한글패치

PS1 일본판 **SDガンダム GGENERATION プレミアムディスク (SLPS-01561)** 비공식 한국어 패치입니다. 모든 글을 직접 번역했습니다. (v1.0, 2026-12-26)

**[패치 다운로드](../../releases/latest)** · [기술 설명](docs/TECHNICAL.md) · [재빌드](docs/BUILD.md) · [변경 기록](CHANGELOG.md) · [권리 안내](RIGHTS.md)

릴리즈에는 패치 파일 `SDGundam_GGeneration_PremiumDisc_PS1_KO_v1.0.xdelta` (약 75MB, 무압축) 하나만 있습니다. 게임 원본과 완성 이미지는 제공하지 않습니다.

![타이틀](docs/images/01_title.png)

## 게임 소개

『SD건담 G제네레이션 프리미엄 디스크』는 반다이의 PS1용 시뮬레이션 게임 『SD건담 G제네레이션』(1998)의 팬 디스크 성격의 작품입니다. 게임 본편이 아니라 두 가지 메뉴로 되어 있습니다.

- **건담 특별영상** — 「역습의 샤아」 게임 예고편, 극장판 「건담 더 무비」 예고편, 건담 게임·건프라 광고까지 영상 22편
- **특별 팀 데이터** — 본편에서 불러와 쓸 수 있는 특별 팀 14종을 메모리 카드에 저장

## 적용할 원본

| 항목 | 값 |
| --- | --- |
| 원본 BIN 크기 | 245,767,536 바이트 |
| 원본 BIN MD5 | `883d57341644479fe2d067347fec3abd` |
| 원본 BIN SHA-1 | `9e2ed8043b0c87391b059e51471b491eb3b3bb5e` |
| 원본 BIN SHA-256 | `7a666a266461d2ba548490695757ed372df0530382c7f1535f72c58391cf974a` |
| xdelta 크기 | 78,624,897 바이트 |
| xdelta SHA-256 | `71da2fac2315471c2ca1cf93564b806de6cf679069a98be04937ee67febb665d` |
| 결과 BIN 크기 | 245,767,536 바이트 (원본과 같음) |
| 결과 BIN MD5 | `7c380ca63e935144c374fc06b8355fef` |
| 결과 BIN SHA-256 | `31d0bdca909eff75ad89ec25d277c122352d61a873692b5926a3c748f4f031a9` |

## 적용 방법
1. 위 해시와 일치하는 **원본 `.bin`/`.cue`** 를 준비합니다. CHD·PBP·ECM 등으로 변환한 이미지에는 적용할 수 없습니다.
   ```powershell
   Get-FileHash -Algorithm MD5 -LiteralPath '.\SD Gundam - GGeneration (Premium Disc) (Japan).bin'
   ```
2. xdeltaUI 같은 도구로 xdelta를 적용합니다. (Patch = xdelta, Source File = 원본 BIN, Output File = 새 파일명)
   ```
   xdelta3 -d -s "SD Gundam - GGeneration (Premium Disc) (Japan).bin" SDGundam_GGeneration_PremiumDisc_PS1_KO_v1.0.xdelta "SD Gundam - GGeneration (Premium Disc) (Korean).bin"
   ```
3. 원본 `.cue` 를 복사해 이름을 바꾸고, `FILE "..."` 줄을 새 BIN 파일명으로 고칩니다.
4. 만들어진 `.cue` 를 DuckStation 등 PS1 에뮬레이터에서 실행합니다.

원본에서 만든 **상태저장(세이브 스테이트)** 은 불러오지 마세요.

## 한글화 범위
- 타이틀, 특별 영상 메뉴(영상 22편의 제목·설명·썸네일), 특별 팀 데이터 메뉴(팀 14종 소개)
- 메모리 카드 저장·덮어쓰기·초기화·삭제·오류 안내
- 영상 22편의 화면 글자와 음성 자막 (215개 글자, 102개 자막). 원래 글자를 지우고 같은 자리에 같은 색·움직임으로 한글을 넣음
- 모든 글을 직접 번역 (기계 번역 사용하지 않음)
- 글꼴: 작은 글자는 갈무리(늘리거나 줄이지 않음), 큰 글자는 나눔스퀘어 네오·서울한강체

### 그대로 둔 것
- 타이틀 로고와 작품 로고는 가리지 않고 아래에 작게 한글을 넣었습니다.
- 메모리 카드에 저장되는 제목과 팀 데이터 내용은 PS1 본체와 본편 게임이 읽는 데이터라 일본어로 남아 있습니다.
- 원래 영문인 글자와 음성·음악은 원본 그대로입니다.

## 확인 범위와 알려진 한계
- 원본 → xdelta → 결과가 바이트 단위로 같은 것을 확인했습니다.
- 에뮬레이터(mednafen PSX 코어, 헤드리스)에서 전원을 켠 뒤 타이틀, 영상 메뉴 22개, 팀 데이터 14종을 모두 열어 보고, **영상 22편을 끝까지 재생**했습니다.
- 메모리 카드 초기화·저장·덮어쓰기·용량 부족·삭제·카드 없음 안내를 화면으로 확인했습니다. 「저장에 실패했습니다」 등 게임에서 띄우지 못한 문구 2개는 그림 파일로만 확인했습니다.
- 저장한 팀 데이터를 본편 『SD건담 G제네레이션』에서 불러오는 것은 확인하지 않았습니다. 저장 데이터 자체는 바꾸지 않았습니다.
- 「SD건담 GCENTURY」 광고의 유닛 목록(약 0.4초)과 화면이 빠르게 움직이는 몇 프레임에는 작은 일본어가 남아 있습니다.
- 「건담 더 무비」 예고편의 노래 가사에는 자막을 넣지 않았습니다. 자막은 귀로 들은 내용을 옮긴 것이라 일부 대사는 원문과 다를 수 있습니다.
- **실기에서는 확인하지 않았습니다.**

문제를 발견하면 Issues에 상황과 화면을 함께 알려 주세요.

## 스크린샷
| | |
| --- | --- |
| ![건담 특별영상 메뉴](docs/images/02_movies.png)<br>건담 특별영상 메뉴 | ![특별 팀 데이터](docs/images/10_team.png)<br>특별 팀 데이터 |
| ![메모리 카드 저장](docs/images/11_overwrite.png)<br>메모리 카드 저장 | ![역습의 샤아 예고편](docs/images/03_cca.png)<br>역습의 샤아 예고편 |
| ![건담 더 무비 예고편](docs/images/04_movie.png)<br>건담 더 무비 예고편 | ![기동전사 건담 광고](docs/images/05_gundam.png)<br>기동전사 건담 광고 |
| ![기동전사 Z건담 광고](docs/images/06_zgundam.png)<br>기동전사 Z건담 광고 | ![SD건담 G센추리 광고](docs/images/07_gcentury.png)<br>SD건담 G센추리 광고 |
| ![신기동전기 건담 W 광고](docs/images/08_wing.png)<br>신기동전기 건담 W 광고 | ![기동신세기 건담 X 광고](docs/images/09_gundamx.png)<br>기동신세기 건담 X 광고 |

## 재빌드
번역문(`text/ko`)과 제작 도구(`tools`)를 공개합니다. 방법은 [docs/BUILD.md](docs/BUILD.md), 글꼴은 [docs/FONT_CREDITS.md](docs/FONT_CREDITS.md)를 보세요. 게임 원본·글꼴 파일은 넣지 않았습니다.
