# 스텟마켓

KBO 데이터로 만든 지표와 1982년부터의 선수 기록을 싣는 블로그의 원고와 코드입니다. KBO, 각 구단, 스탯티즈와 관계없는 개인 연구입니다.

블로그: https://statsmarket.github.io

원고(`.qmd`)와 데이터로 웹페이지를 만들어 `docs/`에 넣는다. GitHub Pages는 `docs/`를 그대로 보여 준다.

## 폴더
| 위치 | 내용 |
|---|---|
| `papers/` | 논문 형식의 지표 설명. 새 글은 `_template`을 `2027-001`처럼 번호로 복사 |
| `posts/` | 선수 이야기와 영상 글. 새 글은 `_template`을 날짜로 시작하는 이름으로 복사 |
| `records/` | 타자, 투수, 선수, 검증 페이지 |
| `content/` | 첫 화면과 스토브리그·구단 페이지의 표(직접 고침). 소식은 `news.csv`에 한 줄씩 추가 |
| `data/featured.csv` | 첫 화면에 나올 주요 선수(직접 고침) |
| `data/`의 나머지 | 스크립트가 만드는 공개용 기록. 손으로 고치지 않음 |
| `work/` | 공개하지 않는 중간 결과. Git에 올라가지 않음 |

## 디자인 고치기
| 바꿀 것 | 위치 |
|---|---|
| 배경의 야구장 색(하늘, 조명, 흙, 잔디) | `assets/theme.scss`의 `body::before` |
| 유리 판의 투명도와 그림자 | `assets/theme.scss`의 `@mixin glass(투명도, 떠 있는 높이 1~3, 흐림)`과 `--lift-1`~`--lift-3` |
| 유리 굴절, 카드 기울기, 첫 화면 야구공 | `assets/glass.js` (굴절은 크롬 계열에서만 보이고, 다른 브라우저는 흐림만 쓴다) |
| 팀 태그와 카드 색 | `assets/theme.scss`의 "색 태그" (두 글자 약자, 태그 바탕, 태그 글자, 카드 표지의 밝은 색, 어두운 색 순서) |
| 페이지 위의 큰 아이콘 | `assets/theme.scss`의 "페이지 아이콘" 목록과 각 `.qmd` 머리말의 `body-classes` |
| 왼쪽 메뉴 | `_quarto.yml`의 `sidebar` |
| 표의 열, 카드에 보일 값, 지표 설명 | `assets/records.js` 위쪽의 `KIND` |

보기와 필터는 주소에 남는다. 예: `records/index.html?view=gallery&team=KIA&sort=HR`은 KIA 타자를 홈런순 갤러리로 연다. 글이나 영상 설명에 그대로 붙이면 된다.

`assets/theme.scss`에서 `:is([src$="…"])`처럼 괄호 안에 `$=`를 쓰면 Quarto가 변수로 잘못 읽어 렌더가 멈춘다. 선택자를 쉼표로 풀어 쓴다.

## 미리 보기
```bash
quarto preview
```

## 기록 다시 만들기
분석 프로젝트의 Python으로 순서대로 실행한다. 위치가 다르면 `KBO_PROJECT`로 알려 준다.

1. `tools/build_records.py`: 2023~2026년 투구 자료로 기록 계산
2. `tools/history/box.py`: 2001~2022년 경기별 타석 결과로 기록 계산
3. `tools/history/wiki.py`: 위키백과의 연도별 기록표 읽기(`wiki.py fetch`로 먼저 내려받음)
4. `tools/history/merge.py`: 시즌 자료와 대조
5. `tools/build_site_data.py`: 세이버 지표(`tools/advanced.py`)와 선수 유형(`tools/player_types.py`)을 계산하고 공개할 파일을 `data/`에 만들기
6. `tools/history/report.py`: 기록 검증 페이지의 표 만들기
7. `tools/build_pages.py`: 첫 화면과 스토브리그·구단 페이지의 조각(`_*.md`) 만들기
8. `quarto render`

`featured.csv`만 고쳤다면 5번과 8번만, `content/`만 고쳤다면 7번과 8번만 실행한다.

첫 화면 맨 위는 마지막 경기가 열흘 안이면 "이번 주의 기록"과 "최근 경기 결과", 아니면 한국시리즈 결과가 나온다. 시즌 중 화면은 `python tools/build_pages.py --week 2026-10-12`로 미리 만들어 `work/_week_preview.md`에서 볼 수 있다. `content/news.csv`의 `photo`에는 `content/photos.csv`에 출처를 적은 자유 이용 사진만 쓴다(보도 사진은 쓰지 않는다).

2~4번에 필요한 원자료는 `work/history/raw/`에 둔다(Git에 올라가지 않음). 내려받을 곳은 `records/verification.qmd`의 "쓴 자료"에 있다. 파일 이름은 `tools/history/common.py`와 `box.py`에 적힌 것을 따른다.

## 선수 유형
이름과 설명은 `content/types.csv`, 그림은 `tools/type_icons.py`(`assets/types/*.svg`를 만든다)에서 고친다. 고친 뒤 위의 5번과 8번을 실행한다. `tools/player_types.py`를 직접 실행하면 분류가 얼마나 되풀이되는지 나온다. scikit-learn이 필요하다.

## AI 수집 막기
`robots.txt`에 막을 수집기를 적는다. 지키는 것은 수집기의 몫이라 완전히 막지는 못한다.

## 방문 통계
`assets/stats.js`의 `CODE`에 GoatCounter 계정 이름을 적으면 켜지고 비우면 꺼진다. 통계는 `https://<계정 이름>.goatcounter.com`에서 로그인해서 본다. 끄거나 다른 서비스로 바꾸면 `about.qmd`의 "방문 통계"도 고친다.

## 이용 조건
블로그에 싣는 문구는 `copyright.qmd`, 저장소에 보이는 문구는 `LICENSE.md`에 있다. 하나를 고치면 다른 하나도 고친다. 스텟마켓이 새로 개발한 지표는 비영리 목적으로만 쓸 수 있다.

`data/`의 선수 기록은 CC BY-NC-SA 4.0 자료(Kaggle netsong/kbo-player-stats-19822025)를 바탕으로 하므로 같은 조건을 따른다. 출처를 밝히고 비영리로만 쓸 수 있다.
