# cmds-bio — 구요한 Link-in-Bio

구요한 (Yohan Koo · 커맨드스페이스) 개인 **링크인바이오** 페이지.
litt.ly / Linktree 를 대체하는 self-hosted 한 페이지짜리 정적 사이트.

- **Live** — https://bio.cmdspace.work
- **Vercel** — 프로젝트 `cmds-bio` (scope: `johnfkoo951s-projects`)
- **스택** — 순수 `index.html` 1개 (인라인 CSS/JS, 빌드 없음) + `assets/` 로고·대표사진·갤러리

## Quick start

```bash
cd /Users/yohankoo/DEV/cmds-bio

# 1) 편집 — index.html 만 고치면 됨
#    (링크/소셜/바이오/색상 전부 이 파일 안에)
#    프로필·링크 변경 시 확인 날짜 2곳 갱신: 게이트웨이 칩 + 푸터 <time id="pageUpdated">
#    한국어 페이지(index·about·agents)를 고쳤으면 영어 페이지 다시 생성 → en/*.html 함께 커밋
python3 scripts/build-en.py

# 2) (선택) SNS 팔로워 수 재수집 — assets/followers.json 갱신
bash scripts/refresh-followers.sh

# 3) 배포
vercel deploy --prod --yes --scope johnfkoo951s-projects
```

## SNS 집계 자동 갱신 (헤드리스 — omnicontrol 스케줄러용)

```bash
# 권장: 순수 셸 원샷 (수집 → JSON 갱신 → prod 배포)
cd /Users/yohankoo/DEV/cmds-bio && bash scripts/refresh-followers.sh --deploy

# LinkedIn 포함 (cmux 앱 실행 중 + LinkedIn 로그인 세션 필요)
cd /Users/yohankoo/DEV/cmds-bio && bash scripts/refresh-followers.sh --linkedin-cmux --deploy

# LinkedIn 수동 입력
bash scripts/refresh-followers.sh --linkedin 1234

# Claude 경유 (HTML 폴백 동기화·worklog 기록까지 위임)
cd /Users/yohankoo/DEV/cmds-bio && claude -p "/bio-sns-refresh" --dangerously-skip-permissions
```

- LinkedIn은 익명 수집이 차단(999/429)되어 수동 입력 또는 cmux 로그인 세션 경유만 가능.
- 실패한 플랫폼은 기존 값 유지 — 부분 실패에 안전. 상세 절차는 `.claude/skills/bio-sns-refresh/SKILL.md`.

## 연결 프로젝트 — cmdspace.work (`/Users/yohankoo/DEV/cmdspace-main`)

두 사이트는 프로필 직함·대표 수치·링크 자산을 공유하는 **연결 프로젝트**다.

| 공유 정보 | bio 위치 | cmdspace.work 위치 |
|---|---|---|
| 직함 (겸임교수·KIRD 객원교수) | index.html identity + docs/02-profile.md | index.html Operator 섹션 |
| 전체 활동 500+ / 지식 파일 1만여 / 그룹 임원 855명 대상 | index.html 크레덴셜 리스트 (활동 수는 `cmdspace-main/sync-activities.sh`가 Airtable 건수를 10단위 내림으로 자동 갱신 — 손으로 고치지 말 것) | data/activities.csv(동적, Airtable 소스) + 정적 카피 |
| 링크 자산 | index.html + assets/bio-links.json | Ecosystem hub 카드 |
| Last updated 표기 | 게이트웨이 칩 + 푸터 `<time>` | footer (CSV 최신 레코드 날짜) |

**한쪽에서 위 정보를 바꾸면 반드시 다른 쪽도 확인·갱신할 것.** 이력 기록: 이 레포 `docs/06-worklog.md` ↔ cmdspace-main `README.md`의 연결 프로젝트 섹션.

## 폴더 구조

```
cmds-bio/
├── index.html          # 페이지 본체 (프로필·소셜·링크·툴바 전부)
├── about.html          # /about 소개 페이지
├── agents.html         # /agents (scripts/build-agents.py 가 생성)
├── en/                 # 영어 페이지 /en · /en/about · /en/agents (scripts/build-en.py 가 생성, 손으로 고치지 말 것)
├── assets/
│   ├── cmds-icon-black.png       # clean PNG 로고 (favicon/light)
│   ├── cmds-icon-white.png       # clean PNG 로고 (hero/dark)
│   ├── cmds-lockup-black.png     # CMDSPACE lockup
│   ├── cmds-lockup-white.png     # CMDSPACE lockup dark
│   ├── profile-yohan.jpg         # 대표사진 portrait
│   ├── profile-yohan-square.jpg  # 대표사진 square crop
│   ├── profile-yohan-headshot.jpg # 히어로용 얼굴 중심 crop
│   ├── gallery/                  # cmdspace.work 현장 갤러리 24장 WebP
│   ├── gallery.json              # 갤러리 원본 메타데이터
│   ├── bio-links.json            # 링크 허브 데이터 원본(JSON)
│   ├── followers.json            # SNS 팔로워 수 + asOf (페이지가 fetch, 스크립트로 갱신)
│   ├── obsidian-professional-note-cover.jpg # 출판 도서 표지
│   ├── cmds-logo-round.png       # 파비콘·apple-touch-icon (DESIGN.md §1.3 round logo 표준)
│   └── og-bio.png                # 1200×630 공유 카드 이미지
├── vercel.json         # cleanUrls 설정
├── .vercelignore       # docs·README·scripts·미참조 이미지 배포 제외
├── scripts/
│   ├── refresh-followers.sh # SNS 팔로워 재수집 → followers.json 갱신
│   ├── build-agents.py      # agents.html 생성
│   └── build-en.py          # 한국어 페이지 → en/ 영어 페이지 생성
└── docs/               # 로컬 작업 문서 (공개 배포 안 됨)
    ├── 01-overview.md       # 구조·디자인 토큰
    ├── 02-profile.md        # 프로필·연락처·SNS (source of truth)
    ├── 03-content-guide.md  # 링크/소셜/바이오 편집법
    ├── 04-deployment.md     # 배포·도메인·DNS
    ├── 05-search-visibility.md # SEO·GEO·AEO 검색 노출성 체크
    └── 06-worklog.md        # 작업 로그 (감사 결과·변경 이력·후속 TODO)
```

## ⚠️ 개인정보 주의

`docs/` 폴더(내부 작업 문서·프로필 source of truth)는 비공개 정보를 포함할 수 있어 **git에서 제외**되어 있습니다.
- `.gitignore` 로 커밋 제외 (로컬 전용 — 2026-07-04 히스토리에서도 완전 제거), `.vercelignore` 로 배포 제외.
- 이 레포는 public입니다 — 새 민감정보는 반드시 `docs/` 안에만 두세요.

## 따라 만들기 (Fork 가이드)

이 레포는 litt.ly/Linktree를 대체하는 self-hosted 링크인바이오의 실제 운영 예시입니다. 포크 후:
1. `index.html`의 프로필·링크·색상 토큰(`:root` CSS 변수) 교체, `assets/` 이미지 교체
2. `scripts/refresh-followers.sh`의 SNS 핸들을 본인 계정으로 수정 → `assets/followers.json` 자동 갱신
3. Vercel(또는 아무 정적 호스팅)에 배포 — 빌드 없음, 파일 그대로

## 링크 허브 업데이트

- 웹 표시: `index.html` 의 “커맨드스페이스 게이트웨이” 섹션
- 프로젝트 데이터: `assets/bio-links.json`
- 메인 볼트 원본 노트: `/Users/yohankoo/Local Obsidian_MBP/CMDSPACE_Local_MBP/70. Outputs/71. Published/bio-cmdspace-work-link-hub.md`
- `cmdspace.work`와 `bio.cmdspace.work`는 같은 링크 자산을 공유하므로, 링크 변경 시 두 사이트를 같이 확인합니다.
- **지금 열려 있는 강의** (`#now`, 게이트웨이 위): 신청·공개 기간이 있는 강의만 둡니다. 카드의 `data-phases`(until·ko·en)를 KST 날짜로 골라 상태 문구를 바꾸고, 마지막 until 이 지나면 카드가, 카드가 0개면 섹션이 사라집니다. `data-tags` 를 넣지 않아 게이트웨이 필터·개수에서 빠집니다. 상시 링크만 게이트웨이에 둡니다.
- **/agents** (에이전트와 하네스 소개): 정본은 `scripts/build-agents.py` 의 DATA. 고친 뒤 `python3 scripts/build-agents.py` → `agents.html` → `python3 scripts/build-en.py`. 수치 재측정 방법은 `docs/06-worklog.md` 2026-10-15 항목.

## 영어 페이지 (/en · /en/about · /en/agents)

- 한국어 페이지가 정본이고, 영어 번역은 각 요소의 `data-en` 계열 속성(`data-en`, `data-en-html`, `data-title-en`, `data-desc-en`, `data-tags-en`, `data-label-en`, `data-alt-en`, `data-phases`)에 둡니다. `python3 scripts/build-en.py` 가 그 영어를 서버 HTML 본문에 구워 `en/` 에 씁니다. JS를 실행하지 않는 검색·AI 크롤러도 영어 본문을 읽습니다.
- 영어 제목·설명·OG 문구와 JSON-LD 영어 값은 `scripts/build-en.py` 의 `PAGES`·`PERSON_EN` 이 정본입니다. 새 한국어 문구를 넣을 때 `data-en` 을 함께 달지 않으면 생성기가 "Korean text left in body" 경고를 냅니다.
- `python3 scripts/build-en.py --check` 는 `en/` 이 한국어 정본과 어긋나면 exit 1.
- 두 언어는 `hreflang`(ko · en · x-default=한국어)과 각자의 `canonical` 로 연결되고, sitemap.xml 에도 같은 대응을 적었습니다. 언어 버튼은 같은 페이지의 다른 언어 URL로 이동하며 선택을 `bio-lang` 에 저장합니다. 영어를 고른 방문자가 한국어 URL로 오면 영어 URL로 보내고, 영어 URL은 리다이렉트하지 않습니다.
- SNS 집계 자동 갱신(`refresh-followers.sh`)은 `index.html` 과 `followers.json` 만 고칩니다. 영어 페이지도 브라우저에서는 `followers.json` 을 읽어 최신 수치를 보여 주고, HTML에 구운 폴백 수치는 다음 `build-en.py` 실행 때 따라옵니다.

## Freshness semantics

- Profile/link verification dates (gateway + footer) change only after a content review, never on a follower refresh.
- `followers.json`: `lastAttemptAt` is the collection attempt; per-platform `checkedAt` is the actual successful verification date; `status` is `verified` or `retained`.
- Missing historical verification dates stay `null`, not inferred from a previous global timestamp. Failed or skipped fetches preserve the count and verification date.
- Offline regression check: `python3 scripts/test-follower-freshness.py`.
- 2026-09-12: education and community roles added; KIRD title/name and filter labels aligned with the canonical profile. Main hub reviewed in parallel.
