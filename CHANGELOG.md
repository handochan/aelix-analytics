# 변경 이력

Aelix Analytics에서 사용자에게 보이는 변경을 적습니다. 형식은 [Keep a Changelog](https://keepachangelog.com/ko/1.1.0/)를 따릅니다.

**0.32.1부터 PyPI(`aelix-analytics`)와 GitHub Release에 게시합니다.** 그 이전 번호는 게시하지 않았고(0.32.0은 출시 후보까지만 만들었음), 그 wheel은 체크아웃에서
빌드했습니다([사용 안내](docs/USER-GUIDE.md#설치본wheel으로-쓰기)). 아래의 버전은 kit 버전(`KIT_VERSION`; `pyproject.toml`·manifest와 같음)이며, 새 프로젝트의
`analytics.json`(kit 0.8.0 전에는 `lab.json`)과 run의 `env.kit_version`에 남는 값입니다.

한 버전의 절은 main이 그 번호를 달고 있던 동안 병합된 변경입니다: 번호를 붙인 PR과, 그 뒤 번호를 올리지 않고 병합된 PR.
그래서 같은 번호를 적은 기록이라도 그 절의 어느 시점 코드가 썼는지는 run의 `env.kit_sha256`이나 commit으로 구별합니다.
날짜는 번호를 붙인 변경이 main에 들어간 날(KST)입니다. 동작의 자세한 차이는 [현재 계약](docs/CONTRACTS.md) F1절에 있습니다.

## [Unreleased]

없음. 병합된 변경은 그 PR이 병합될 때의 kit 번호 절에 적고, kit 번호를 올리는 PR은 새 절을 엽니다
([기여 가이드](CONTRIBUTING.md#배포와-운영-결정)).

## [0.32.1] - 2026-11-08

이 번호부터 PyPI(`aelix-analytics`)와 GitHub Release에 게시합니다. 첫 공식 베타입니다(#24). 0.32.0은 출시 후보까지만 만들고 게시하지 않았으므로,
[0.32.0 절](https://github.com/handochan/aelix-analytics/blob/v0.32.1/CHANGELOG.md#0320---2026-10-30)의 변경도 이 게시본에 들어 있습니다.
그보다 앞의 번호도 게시하지 않았고, 그 변경은 [변경 이력](https://github.com/handochan/aelix-analytics/blob/v0.32.1/CHANGELOG.md)의 이전 절에 있습니다.

### Added

- #170: aelix에서 모델이 bash로 kit을 거치지 않고 Python을 돌리면(`python scripts/x.py`, `uv run python …` 등 telemetry의
  `python_via_bash`), 확장이 그 bash 결과 끝에 한 줄을 붙입니다: 이 실행은 run으로 기록되지 않았고, 분석 단계였으면 `analytics_run`이나 셸의
  `analytics run scripts/x.py --title "…"`로 다시 실행하면 기록된다는 안내입니다. 한 세션의 첫 번은 길게, 그 뒤는 짧게 붙고, 막지 않으며
  결과의 원래 내용과 오류 여부는 그대로입니다. 활성 프로젝트가 없거나 이 kit이 쓰지 않는 프로젝트, kit 명령에는 붙지 않습니다. 판정은
  `python_via_bash`와 같고 명령의 글자를 읽으므로, `echo python`처럼 낱말 `python`만 든 명령에도 붙고 경로로 부른 Python
  (`.venv/bin/python x.py`)에는 붙지 않습니다(CONTRACTS C5). 그 판정에 맞춰 `python_via_bash`는 명령을 단순 명령으로 나눠 kit 진입점을 부르는
  것(`uv run analytics run …`, `--title`에 `python`이 든 `analytics run …` 등)을 빼고 판정합니다. 그 옆의 다른 Python(`python a.py && analytics
  status`)에는 전처럼 붙습니다. README에 skill이 셸의 `analytics run`으로 스크립트를 돌리면 기록된다는 안내가 있습니다.
- #156: 한 기록을 읽으면(`analytics_status`의 `part: records`·`id`, `analytics status --part records --id`, SDK `analytics.status(part="records", id=…)`)
  본문의 글자 수 `text_chars`(Unicode 코드 포인트)가 모든 페이지에 있습니다(`updating` 응답 제외). 전에는 글만 주어 모델이 `journal.jsonl`의 바이트를 직접 세기도
  했습니다. 기록 형식이 쓴 쪽의 규칙을 말해 주면 `text_truncated`도 있습니다: `analytics.event/2`는 `no`(자르지 않고 거절), kit 0.8.0 전의
  `lab.event/1`은 4,000자 미만이면 `no`, 꼭 4,000자이면 `possibly`(그 kit이 4,000자 뒤를 버렸고 더 길었는지는 기록에 없음). `text_truncated`는 불리언이 아니라 객체 `{state, rule}`입니다.
- #158: run ID를 날짜·시각·번호까지만 줄여 써도(`20261104-012254-01-eda-distributions`의 `20261104-012254-01`) 그것이 하이픈 경계에서
  앞부분인 run이 하나면 그 run으로 통합니다: 기록의 이름 참조(`--ref`, 도구의 `refs`, SDK), 한 기록·관계·출처 경로의 읽기
  (`analytics_status`, `analytics status --part …`), 재실행(`run --rerun-of`, `analytics_run`의 `rerun_of`). 기록에는 그 run의 전체 id를 쓰고
  (이름 참조는 준 글자를 `token`으로 남긴 `inferred` 결박), 읽기 응답의 `resolved_id`와 도구의 `refs:` 줄이 어느 run인지 알립니다. 둘 이상의 run의
  앞부분이면 `ambiguous_id`와 후보로 거절하고 아무것도 쓰지 않습니다. 준 글자 그대로 기록이 아는 것(옛 kit이 줄인 글자로 쓴 참조의 대상,
  첫 부분이 줄인 run ID처럼 생긴 데이터 경로 등)은 전처럼 그대로 읽습니다. 전에는 run이 없다는 `missing`·`record_not_found`·`rerun_unknown`이었습니다.
  저장된 기록은 바뀌지 않습니다. 평가 채점기(`tools/model_eval.py`)도 kit과 같은 규칙으로, 그 자리에서 끝나며 run 하나로 풀리는 줄인 run ID를 없는 ID로 세지 않습니다(E4의 Qwen R2 없는 ID는 이 규칙으로 다시 세면 A 3 · V 1에서 A 1 · V 0).
- #169: aelix 확장이 작업 디렉터리 **아래**의 프로젝트도 찾습니다. 저장소 루트처럼 위 폴더에서 aelix를 켜면 첫 프롬프트(또는 그 전의 첫
  `/analytics` 명령) 때 깊이 3까지 찾고(숨김 폴더·`node_modules`·`__pycache__`·링크·홈 디렉터리·찾은 프로젝트 안은 들어가지 않음, 디렉터리
  2,000개나 0.5초에서 멈추고 1초 안에 끝나지 않으면 찾은 것 없이 이어 감, 홈 디렉터리 자체에서는 찾지 않음), 신뢰 목록에 있는 프로젝트가
  하나면 묻지 않고 그 세션에 활성화합니다. 목록에 없는 프로젝트나 여러 프로젝트는 설정대로 합니다. 기본(`ask`)은 aelix의 대화형 화면에서
  묻습니다(이번엔 쓰지 않음 — 처음 선택된 것 / 쓰기 — 신뢰 목록에 더함 / 이 폴더에선 묻지 않음, 여럿이면 고르기). 질문은 CONTEXT.md가
  프롬프트에 들고 `analytics_run`이 그 프로젝트의 코드와 환경을 실행한다는 것을 말합니다. 작업 디렉터리나 그 위의 프로젝트가 여전히 먼저이고,
  그것이 신뢰 목록에 없을 때도 이제 같이 묻습니다. `ask`에서 물을 수 없는 실행(`-p`·json·rpc)은 활성화하지 않습니다: 아래에서 찾은 것은
  `no_project` 안내에 경로를 남기고, 작업 디렉터리나 그 위의 것은 전처럼 `project_untrusted`입니다.
- #169: 사용자 설정 `analytics-settings.json`(`analytics.settings/1`, 신뢰 목록 옆, 기록 schema의 `settings_1`). `unknown_projects`는
  처음 보는 프로젝트를 `ask`(기본)·`always`(묻지 않고 활성화, 물을 수 없는 실행에서도. 신뢰 목록에는 더하지 않음)·`never`로 다루고,
  `not_asked_in`은 "이 폴더에선 묻지 않음"으로 고른 작업 디렉터리입니다. schema에 맞지 않거나, POSIX에서 이 사용자의 것이 아니거나 다른
  계정이 쓸 수 있는 파일은 쓰지 않고(기본값) 고쳐 쓰지도 않습니다. 값은 `/analytics settings`와
  패널의 Settings(#162)로 바꿉니다(함수 `core.set_unknown_projects`·`core.stop_asking_in`). `/analytics where`가 설정 파일과 값을 보입니다.
- #171: aelix에서 모델이 bash로 kit을 거치지 않고 한 일이 **관찰된 활동**(`observed_activity`, ADR-0015)으로 journal에 남습니다. 확장이 bash 호출의
  앞(2초 안)과 뒤(3초 안)에서 프로젝트 파일의 상태를 비교해, kit 밖 Python을 돌렸거나 run·가져오기가 기록하지 않은 파일이 그 사이에 바뀌었으면
  가린 명령 글, 관찰 창의 시각, 바뀐 파일과 그 sha256, 명령이 가리킨 스크립트의 바이트를 기록합니다(긴 목록과 스크립트 사본은
  `.analytics/observed/<activity_id>/`). run이 아니며 입력·환경·출력은 남기지 않습니다. 결과 끝의 #170 안내는 `Observed as eN`을 덧붙이고, Python이
  아닌 명령도 설명되지 않은 변경을 남겼으면 짧게 알립니다(그 명령이 썼다고 말하지 않음). 명령 글은 토큰·비밀번호·URL 질의 값·알려진 키 꼴 등을
  `[redacted]`로 가린 뒤에만 남고, 비밀일 수 있는 이름의 파일은 해시하거나 복사하지 않습니다. 큰 `data/`(파일 2만 개 초과)나 연속 시간 초과에서는 그
  세션의 변경 관찰을 끄고 그렇다고 알립니다. 앞선 관찰이 아직 돌고 있어 건너뛴 호출은 telemetry의 `observation_skipped`로 남고 수로 보입니다.
  `analytics_status`는 관찰을 최근 기록에서 빼고 한 줄로 세고(`part=records kind=observed_activity`로 읽음), 맥락 블록은 현재 세션의 관찰이 있을 때 한 줄을 넣습니다. 공유본에는 들지 않고 내용 기준도 움직이지 않습니다. 첫 관찰이 표식의
  `min_writer_version`을 0.32.1로 올립니다(CONTRACTS C22).
- #171: Workspace가 관찰된 활동을 보입니다. Timeline과 종류별 목록의 행에 `Outside the kit` 배지와 바뀐 파일 수·run이 기록하지 않은 수·창의 시각,
  기록 페이지에 가린 명령·작업 디렉터리·결과·스크립트(사본이나 사본이 없는 사유)·바뀐 파일·남기지 않은 것, Evaluation의 Record coverage에 관찰 수와
  변경 관찰을 끈 세션의 그 뒤 bash 호출 수가 있습니다. 출처 추적(C18)은 생산자 판정을 바꾸지 않고, 같은 경로·바이트가 run 없이 바뀌는 것을 본 관찰을
  `changed_during`(검증 안 됨) 선과 `observed_changes` 후보로 보입니다. run의 입력에는 그 run보다 먼저 끝난 관찰만, 시작에 걸친 관찰은 `uncertain`으로
  붙고, run도 같은 바이트를 기록했으면 그렇다고 말합니다. 관찰에서 사용처로 갈 때도 같은 시간 방향을 따르고, 관찰만 본 파일도 출처 조회의
  출발점입니다. 공유본에는 들지 않습니다.
- #162: aelix에서 인자 없는 `/analytics`가 패널을 엽니다(aelix의 대화형 화면에서. `-p`·json·rpc와 `/analytics status`는 전과 같은 상태
  텍스트). 첫 화면은 프로젝트와 dataset·run·chart·열린 질문과 할 일의 수이고, Status, Workspace 열기·다시 만들기, Reports(목록·보기, 폴더에서
  새 Report나 새 버전 저장), 기록(note·finding·decision 등을 편집기로), 공유(미리보기·비공개 빌드·게시·zip·게시 시도), 분석 자산(목록·보기·
  검토·등록), Settings, 프로젝트 바꾸기·만들기, where·맥락·명령 도움말을 고릅니다. 각 동작은 사람이 칠 수 있는 `/analytics` 명령줄을 같은
  명령 처리로 돌리고 그 답을 보이므로 기록과 결과가 텍스트 명령과 같습니다. 게시, 프로젝트를 신뢰 목록에 더하는 사용, 처음 보는 프로젝트를
  묻지 않고 쓰는 설정 `always`, 자산 등록은 확인을 거칩니다. aelix의 공개 대화(`select`·`input`·`editor`·`confirm`)만 씁니다. 실제 TUI에서의
  모습은 사람 확인이 남았습니다.
- #162: 사람 명령 `/analytics settings [unknown_projects ask|always|never | not_asked_in add|remove DIR]`(#169의 사용자 설정을 보이고 바꿈.
  "이 폴더에선 묻지 않음"을 되돌리는 `core.ask_again_in`)와 `/analytics reports list | show ID@REV | save ID --files DIR --entry FILE --title
  TITLE --previous none|REV`(kit의 `analytics reports`와 같은 저장·조회. `--files`는 프로젝트 루트에서 읽고, 저장 뒤 Workspace를 다시
  만듭니다). 모델 도구는 사용자 설정에 닿지 않습니다. `/analytics record --literal KIND TEXT`는 TEXT를 옵션으로 읽지 않고 그대로
  기록합니다(패널의 편집기가 씀. 전에는 따옴표로 시작한 글 뒤의 `--refs-json` 같은 낱말이 옵션으로 읽혔음).
- #162: `analytics_run`의 guideline 한 줄이 그 밖의 kit 동작은 bash의 `analytics COMMAND`(체크아웃에서는 `bin/analytics`)로 하고, 게시·신뢰·
  자산 제안 모드와 등록·전환은 사용자에게(/analytics) 맡기라고 알립니다(2026-11-09 소유자 결정). 도구 글은 6,421자에서 6,610자로 189자
  늘었습니다.
- #204: kit이 만드는 페이지에 Aelix 마크가 있습니다. Workspace·공유본·channel 페이지의 브라우저 탭 아이콘이고, Workspace와 공유본 페이지의
  바닥글 제품 이름 앞에 작은 마크가 있습니다(공유본 바닥글에는 "Aelix Analytics ·"를 더함). 마크는 aelix 브랜드의 48px PNG를 페이지 안의
  `data:` URI로 넣으므로 파일이 늘지 않고 공유본의 보안 정책도 그대로입니다. 전에는 Workspace에 아이콘이 없었고 공유본은 빈 아이콘이었습니다.

### Changed

- #161: 에이전트가 Report를 저장하는 법을 압니다. `analytics_run`의 Script API에 `analytics.save_report`가 있고, guideline이 독자용 문서는
  `workspace/` 밖에 써서 run 안에서 저장하며 report ID는 소문자·숫자·`-`, 첫 버전은 `previous_revision=None`이라고 말합니다. 도구 설명과
  프롬프트 맥락은 Workspace를 "report"라 부르지 않습니다(맥락의 머리 줄이 `report:`에서 `workspace:`로). 도구 글(설명·snippet·guideline)은
  5,821자에서 6,421자로 600자(약 10%, 매개변수 schema까지 세면 10,284자에서 약 6%) 늘었고 거의 모두 `analytics_run`입니다. 매 턴의 맥락 줄은 71자 늘었습니다.
- #161: 저장이 report ID를 거절할 때(`name_not_portable`) hint가 쓸 수 있는 예를 줍니다(`monthly_report` → `monthly-report`). run 안에서 부른
  kit 함수가 거절하면 그 hint가 run 오류의 `hint`(도구 응답의 `fix:` 줄)에도 남습니다. README의 스크립트 API에
  Report 저장과 `analytics reports save`·`list` 사용법이 있습니다.
- #166: 도구와 명령의 응답도 Workspace를 report라 부르지 않습니다. `analytics_run`의 끝 줄이 `journal: e7 · report: …`에서
  `journal: e7 · workspace: …`로, 빌드 실패 줄이 `report build failed:`에서 `Workspace build failed:`로, `analytics_init`의 `report:`와
  `analytics_status`·`/analytics`·`analytics status` 글의 머리 줄 `report:`가 `workspace:`로, 같은 글의 읽지 못하는 기록 줄
  `… not in the report`가 `… not in the Workspace`로, `/analytics render`의 `report rebuilt:`가 `Workspace rebuilt:`로, `/analytics init`·`demo`의
  `Report:`가 `Workspace:`로, `/analytics` 도움말의 "rebuild the report"가 "rebuild the Workspace"로 바뀌었습니다. 실패한 run의 차트 경고는
  `… stay out of the Workspace gallery`(전에는 `report gallery`)입니다. 이 경고는 run 기록(`run.json`의 `warnings`)에도 남으므로 이 변경 뒤의
  run만 새 글이고 이전 run의 기록은 그대로입니다. 같은 0.32.1 번호라도 이 변경 전의 코드는 옛 표기를 냅니다(commit이나 run의
  `env.kit_sha256`으로 구별). 저장 형식과 결과 JSON의 키는 그대로입니다. 저장소 도구 `tools/usage_report.py`는 run 응답의 옛 줄과 새 줄을 모두
  읽습니다. 이 줄을 글자로 읽던 스크립트는 고쳐야 합니다.
- #168: HTML·SVG Report를 Workspace에서 새 탭으로 엽니다. Report 페이지의 `Open the report in a new tab`, Reports 탭의 그 행의
  `Open in a new tab`(최신 버전이 철회됐으면 행에는 없음), 파일 표의 HTML·SVG 이름이 보존한 원본
  (`artifacts/reports/<id>/<revision>/content/`)을 `target="_blank" rel="noopener noreferrer"`로 열고, 내려받기 링크는 곁에 남습니다. 전에는 내려받기만 있어 파일을 받아 따로 열어야 했습니다. 파일을 직접 여는 것과 같아 첨부(그림·CSS)의 상대
  경로가 동작하고 작성자의 스크립트는 그 탭에서 돕니다. 원본을 Workspace 페이지에 넣거나 복사하지 않고, 파일이 저장한 바이트가 아니면 전처럼
  내려받기만 둡니다. Markdown 본문 문서의 CSP, 공유본의 HTML 거절(`report_not_shareable`), 저장 형식은 그대로입니다. 한계: kit은 Workspace를
  `file://`로 열며, 거기서도 브라우저는 `file://` 페이지끼리 localStorage를 함께 써서 보고서 스크립트가 Workspace의 보기 설정(화면 언어,
  live 새로 고침)을 읽고 바꿀 수 있습니다. Workspace를 로컬 HTTP 서버로 열면 그 스크립트가 Workspace와 같은 origin에서 돕니다.
- #172: Workspace의 길어지는 목록이 한 규칙으로 접힙니다. 앞 20개를 보이고 나머지는 "Show N more (M in all)"(`<details>`, JavaScript 없이 열림)로
  접으며, 주소가 접힌 항목을 가리키면 열립니다. 한 페이지에 100개(index의 목록은 50개)를 넘는 항목은 넣지 않고 그 수와 모두 있는 곳(`run.json`,
  관계 페이지, `manifest.json`, 도구 로그 등)을 적습니다. 다른 곳이 모두를 담지 않는 버전 이력과 데이터셋의 run·시각화 목록은 상한 없이 접기만
  하고(이력의 보고 있는 버전과 최신은 접지 않음), run의 바뀐 입력은 100개를 넘어도 모두 보입니다. 대상은 run의 입력·출력·경고·환경·journal 기록·
  재실행 비교, 버전 이력, 데이터셋의 열과 run·시각화, Report의 근거·구성원·파일, Evaluation의 도구 목록, 분석 자산입니다. 전에는 run 입력만
  60행에서 끊었고 출력·데이터셋의 열·Report 파일 등은 끝없이 늘었으며, Report 이력은 5개를 넘으면 가운데를 한 줄로 접었습니다. 순서와 수는
  그대로이고, fixture S·M의 첫 HTML과 페이지 수도 그대로입니다(전체 HTML M +0.01%). 열이 100개를 넘는 데이터셋은 101번째부터의 열 통계가
  페이지에 없습니다.
- #184: Workspace의 차트 카드(Overview의 최근 시각화, Visualizations 탭과 그 목록 페이지)에서 입력 데이터가 처음부터 접힙니다. 접힌 줄이
  입력 수와 상태별 수를 말하고(`14 inputs · ⚠ 2 changed · ⚠ 1 missing`, 모두 같으면 `3 inputs · ✓ all unchanged`; 한국어 `입력 14개 · ⚠ 2개 바뀜 ·
  ⚠ 1개 없음`·`입력 3개 · ✓ 바뀐 것 없음`), 바뀌었거나 없어진 입력은 3개를 그 아래에 상태의 글과 경로로 보입니다(없어진 것, 바이트가 바뀐 것,
  줄 끝만 바뀐 것 순). 펼치면 전처럼 모든 입력이
  run 기록의 순서대로 있습니다(JavaScript 없이 열림). 전에는 입력 경로를 모두 펼쳐 입력이 많은 카드가 경로 목록이 됐습니다. run 페이지의
  입력 표와 다른 상세 페이지의 목록은 #172 그대로입니다. Overview의 Current insights·Open questions는 42열 세 줄에 들지 않는 긴 글의
  앞부분(낱말 단위로 채운 약 3줄, 문자소 묶음을 떼지 않음)과 `…`, `Show more`(`더 보기`)를 보이고, 네이티브 `<details>`라 스크립트 없이 펼쳐 글 전체를 봅니다. 종류·상태 배지·참조 배지·
  관계 링크는 그대로 보이고, 패널당 6개와 다른 목록의 글은 그대로입니다. 첫 HTML은 fixture S +2.5%, M +2.1%이고, 바뀐 페이지는 index와 시각화 목록 페이지뿐입니다.
- #171: telemetry(`.analytics/telemetry.jsonl`)의 bash `summary`는 관찰과 같은 규칙으로 가린 뒤 앞 300자를 남깁니다. 이미 쓴 줄은 그대로입니다.
  `analytics_status` 끝에 붙던 telemetry 수 안내(`python was run through bash N time(s)`)는 관찰의 줄로 바뀌었습니다.
- #171: run의 출력 비교가 관찰과 같은 상태 비교(`tree_state`)를 씁니다. 크기·mtime이 같고 정체성만 바뀐 파일(`rsync -a`의 교체)도 출력으로 남기고
  그 바이트를 다시 읽어 해시하며, 실행 뒤 나열했지만 stat하지 못한 파일은 지운 것으로 적지 않습니다.
- #209: README(PyPI 페이지의 설명)를 영어로 다시 썼습니다. 에이전트 시대의 분석 패러다임이라는 방향, 기능 소개(근거, 맥락, Workspace의 버전 이력과
  평가, 보고서, 재사용 자산, 공유), 출처 추적 그래프와 분석 지도를 비롯한 데모 Workspace의 화면, aelix 로고, 빠른 시작, 설치,
  사용법, 한계를 담고, 한국어는
  [README.ko.md](https://github.com/handochan/aelix-analytics/blob/v0.32.1/README.ko.md)입니다. 전에 README에 있던 자세한 안내(확장 등록, Windows,
  사람 명령, 작성 주체 규칙, 공유, 이전 kit에서 옮기기 등)는
  [사용 안내](https://github.com/handochan/aelix-analytics/blob/v0.32.1/docs/USER-GUIDE.md)(한국어)로 옮겼습니다. PyPI 페이지에서 그림은 그 버전
  tag의 파일을 엽니다. 설계 문서 가운데 이미 구현한 공유 build·폴더 게시·분석 자산·Report 저장을 구현 전으로 적던 상태 문구도 고쳤습니다.
- #221(게시 뒤): 지원하는 aelix를 0.1.1로 옮겼습니다(전에는 0.1.0b2).
  - README·사용 안내의 aelix 줄은 `"aelix[tui]==0.1.1"`입니다. aelix의 대화형 화면은 `[tui]` extra에 있어, 전의 줄(`aelix==0.1.0b2`)로는
    `aelix`를 대화형으로 열 수 없었습니다. #219에서 더한 계열 세 패키지 고정은 정식판에는 필요 없어 뺐습니다. 0.1.0b2로 설치했으면 새 줄을
    다시 실행합니다(`uv tool upgrade aelix`는 0.1.0b2를 지킴).
  - aelix 0.1.1은 대화형 화면에서 `yolo`가 아니면 확장 도구를 실행하기 전에 묻고 `plan` 모드에서는 막습니다(0.1.0b2는 묻지 않았음).
    `aelix extension update`는 경로로 설치한 wheel을 마지막으로 설치한 것으로 다시 설치합니다(0.1.0b2는 처음 것으로 되돌렸음).
  - `bash`의 `run_in_background`로 시작만 한 Python에는 다시 실행하라는 말 없이, run이 기록되지 않을 것이라는 한 줄이 붙습니다.
  - skill 자산 등록 기록의 loader 이름(`registration.loader_discovery.loader`)은 설치된 `aelix-agent-core` 배포판의 버전을 적습니다
    (전에는 늘 `aelix 0.1.0b2 load_skills`).
  - 저장소 CI·release의 uv는 0.13.10입니다. 실제 모델 평가 하네스는 기록된 측정의 조건인 aelix 0.1.0b2에 둡니다. 0.32.1의 PyPI 페이지
    (그 버전의 README)에는 `aelix==0.1.0b2` 줄이 남아 있습니다.

### Fixed

- #160: CLI의 `analytics reports save`·`update`·`clean`이 `record`·`import`처럼 끝나기 전에 Workspace를 다시 만듭니다. 전에는 저장이 성공해도
  다음 재생성 전까지 Reports 탭에 보이지 않았고, `analytics open`이 그 예전 화면을 열었습니다. 결과 JSON의 `workspace`에 빌드 결과가 있고,
  빌드가 실패해도 저장은 그대로입니다(`{error}`). SDK의 `save_report`는 전처럼 빌드하지 않습니다(run 안에서는 run이 끝난 뒤 빌드됩니다).
- #163: Workspace를 다시 만들 때 kit이 만든 페이지와 보기 폴더만 지웁니다. 전에는 페이지 폴더(`reports/`·`runs/` 등)의 `*.html`과
  `reports/<이름>/` 아래 폴더를 누가 만들었는지 보지 않고 지워, skill·bash 등으로 그곳에 옮긴 HTML 보고서와 그 그림·CSS가 사라졌습니다.
  이제 그런 파일은 남고, 빌드 결과의 `unmanaged`와 CLI의 stderr, `/analytics render`·`analytics_run`·`analytics_import`의 응답이 남긴 것과 Report로 저장하는
  방법을 알립니다. 이미 지워진 파일은 kit이 되살리지 못합니다.
- #168: 이름에 `#`·`%`가 든 파일로 가는 Workspace의 링크가 그 파일에 닿습니다. 전에는 `q#3.html`이 `q`를, `x%41.html`이 `xA.html`을
  가리켰습니다(Report 파일 표의 내려받기 링크 등, 프로젝트 안 파일로 가는 모든 링크).
- #162: 위 폴더에서 켠 aelix에서 세션이 쓰는 프로젝트(아래에서 찾은 것, `/analytics use`·`init`, `--analytics-project`)를 에이전트의
  bash도 찾습니다. 확장이 그 루트를 aelix 프로세스의 `AELIX_ANALYTICS_PROJECT`에 넣어(작업 디렉터리가 스스로 찾는 프로젝트나 사람이 둔 값이면
  넣지 않음) #170의 안내대로 부른 `analytics run scripts/x.py …`가 그 프로젝트에 기록합니다. 전에는 작업 디렉터리에서 프로젝트를 찾지 못했습니다.
- #162: `/analytics`의 명령이 세션의 첫 프롬프트 전에도 그 세션을 기록·Report·렌더에 남깁니다. 전에는 `status`·`assets` 말고는 첫
  프롬프트가 넣은 세션을 써서, 그 전의 `/analytics record` 등은 세션 없이 기록됐습니다.
- #211: Workspace의 run 페이지에서 입력 설명이 SDK를 옛 이름 `lab.*`으로 불렀습니다. 이제 `analytics.*`로 부르고, kit 0.8.0 전에
  기록한 run의 `via`는 `lab.*`으로 보인다고 덧붙입니다(영어·한국어). README의 run 그림도 새 문구로 다시 찍었습니다.
- #219(게시 뒤): aelix 0.1.0b2가 같은 베타로 고정하는 `aelix-agent-core`·`aelix-ai`·`aelix-coding-agent`에 정식판이 나온 뒤(2026-11-25)로
  uv 0.12 미만에서 README의 aelix 설치 줄(`aelix==0.1.0b2`만 적음)이 `No solution found`로 끝났습니다. README·사용 안내의 aelix 줄은 이제
  네 패키지를 모두 적습니다. 0.32.1의 PyPI 페이지(그 버전의 README)에는 앞의 줄이 남아 있습니다.

## [0.32.0] - 2026-10-30

첫 공식 베타의 출시 후보로 만들었지만 게시하지 않았습니다(2026-11-09 소유자 결정, #24). 첫 게시는 0.32.1이고, 이 절의 변경은 그 게시본에 들어 있습니다.
그보다 앞의 번호도 게시하지 않았습니다.

### Changed

- #24: README는 게시하는 버전의 PyPI 페이지에 남으므로 게시한 뒤에도 맞는 문장으로 바꿨습니다(이 번호는 게시하지 않았고, 이 준비는 0.32.1의
  게시본에 들어 있습니다). 설치는 PyPI의 이름 또는 체크아웃에서 만든 wheel이고, Evaluation 탭을 인사이트로 바꾸는 것처럼 설계만 있는 것은
  없다고 적습니다. kit 0.25.0부터 있는 Reports 탭을 설계 단계로 적던 문장도 고쳤습니다. PyPI 페이지의 링크가 여는 그 tag의 SECURITY·변경 이력·
  지원 범위·현재 계약도 게시한 뒤에도 맞는 문장으로 둡니다.
- #24: wheel의 설명(PyPI 페이지)에서 README의 상대 링크가 그 버전 tag의 GitHub 주소가 됩니다. 빌드가 바꾸며(hatch-fancy-pypi-readme 25.1.0),
  체크아웃의 README는 그대로이고, 코드 블록과 인라인 코드는 바뀌지 않습니다.

### Fixed

- #24: 릴리스 workflow의 Windows 확인이 Linux에서 만든 wheel과 Windows에서 다시 빌드한 wheel을 파일 바이트로 비교해 실패했습니다(main의 수동 실행
  41007605467). 두 wheel은 zip 헤더의 '만든 시스템' 칸만 다르므로, Windows에서는 멤버와 그 바이트를 비교합니다.

### Security

- #131: 새 프로젝트의 템플릿(`pyproject.toml`)이 Pillow에 하한 `pillow>=13`을 둡니다. matplotlib가 그림에 쓰는 Pillow는 12.3.0까지
  GHSA-8g5g-8vmr-9782(critical)를 포함한 9건에 노출됩니다. 오프라인이고 uv 캐시에 Pillow 13 이상이 없으면 새 프로젝트의 환경을 만들지 못합니다
  (전에는 캐시의 이전 Pillow로 만들었습니다). 저장소의 dev 환경도 같은 하한을 둡니다.
- 이미 만든 프로젝트의 Pillow는 kit이 올리지 않습니다. 그 프로젝트에서 `uv lock --upgrade-package pillow`와 `uv sync`를 실행하고, `uv.lock`의
  Pillow가 13 이상인지 확인하세요. 프로젝트의 `pyproject.toml`이 그보다 낮게 묶었으면 올라가지 않습니다
  ([사용 안내](https://github.com/handochan/aelix-analytics/blob/main/docs/USER-GUIDE.md#필요한-것)).

## [0.31.0] - 2026-10-29

### Added

- #21 PR-3: `analytics publish --switch-to ID (--to FOLDER | --target NAME)`. 대상에 있는 버전을 그 자리에서 다시 대조한 뒤 최신 주소만 그 버전으로
  되돌립니다. 이 프로젝트의 build 기록이 없는 기기에서는 channel history의 해시로 대조합니다. 현재 동작은 현재 계약 D7입니다.
- 저장한 대상: `analytics publish --save-target NAME --to FOLDER`와 `--target NAME`. `.analytics/publish-targets.json`에 저장하며, 새 프로젝트의
  `.gitignore`에 그 줄이 들어갑니다. 그 줄이 없는 프로젝트에서는 저장하지 않습니다.
- `analytics publish --list --to FOLDER | --target NAME`이 그 대상의 channel과 history를 함께 보입니다.
- #24 PR-1: 릴리스 workflow(`.github/workflows/release.yml`)와 `tools/release_check.py`. main의 tag 하나가 wheel·sdist를 한 번 빌드해 기록한 후보
  (`docs/releases/<번호>.sha256`)와 같은 바이트인지 대조하고, 세 OS에서 그 파일을 설치·업그레이드·제거한 뒤, 소유자가 승인하면 PyPI와 GitHub
  Release에 같은 파일을 올리고 PyPI가 그 바이트를 보이는지 확인합니다([릴리스 절차](CONTRIBUTING.md#릴리스-절차)).
- 배포본 메타데이터에 분류자(`Development Status :: 4 - Beta` 등)와 프로젝트 URL(Source·Issues·Changelog·Security)을 더했습니다.

### Changed

- channel 페이지는 최신 버전이 스스로 불러오는 스타일시트·이미지가 이 기기에서 열린 뒤에만 그 버전으로 옮깁니다. 아직 다 오지 않았으면 안내와
  이전 버전 링크를 보입니다.
- 다른 계정이 게시한 버전을 읽지 못해 보이면(POSIX 권한) 결과에 경고 `others_cannot_read`를 더합니다. receipt는 group 권한도 관찰합니다.
- #24 PR-1: README의 설치 안내에 게시된 배포본(첫 베타부터)의 설치·업그레이드·제거와, 새 wheel로 바꾸는 방법을 적었습니다. aelix 0.1.0b2의
  `aelix extension update`는 경로로 설치한 wheel을 갱신하지 않고 처음 설치한 경로의 wheel을 다시 설치하므로, 새 파일을 `aelix extension install`로
  설치하라고 안내합니다. SECURITY.md에 지원하는 버전·응답 기한·공지와 영어 요약을 적었습니다.

## [0.30.0] - 2026-10-27

### Added

- #21 PR-2: `analytics publish --build ID --to FOLDER [--channel NAME] [--reassign-channel]`와 `--list`. 결박된 build를 지정한 폴더에 전달하고, 옮긴 곳에서
  결박과 다시 대조한 버전만 최신 주소로 바꿉니다. 더 새 build가 아니면 최신을 바꾸지 않습니다(`not_newer`). 단계마다 중단해도 포인터에는 확인한 버전만 있고,
  다시 실행하면 재사용과 전환으로 끝납니다. 현재 동작은 현재 계약 D6입니다.
- 게시 시도의 시작 기록 `publish_attempt`(새 kind)와 `publish_receipt`의 필드. 첫 게시 전에 표식의 `min_writer_version`을 0.30.0으로 올립니다.
  receipt가 없는 시도는 Workspace Timeline과 `--list`에 결과가 기록되지 않은 시도로 보입니다.

### Changed

- build가 게시 기록에 남은 대상 폴더의 경로와 `file://` URL을 공유 사본의 금지 값으로 씁니다.

## [0.29.0] - 2026-10-27

### Added

- #21 PR-1: 폴더 게시의 바탕입니다. 게시 명령은 아직 없습니다([폴더 게시 설계](docs/design/PUBLISH-FOLDER.md)).
  - 포트에 메서드 셋을 더했습니다. `FileLocks.exclusive_within`은 정해진 시간까지만 잠금을 기다립니다. `AtomicFiles.rename_dir_new`는
    디렉터리를 내용이 없는 이름으로만 옮깁니다. `ProcessControl.machine_identity`는 이 기기의 식별자를 읽습니다.
  - 게시 대상 폴더의 판정·표식·channel 규칙(`publishing/target.py`)을 더했습니다. 판정은 대상에 아무것도 만들지 않습니다.

### Changed

- `analytics build`가 다른 build의 잠금을 30초까지만 기다리고, 그 뒤에는 아무것도 쓰지 않고 `build_busy`로 끝납니다(#21 OQ3). 전에는 상한 없이 기다렸습니다.
- `--verify`가 파일 목록이 manifest와 다른 사본을 거절할 때 어느 파일인지(`unlisted`·`missing`) 적습니다.
- `--verify`가 AppleDouble 파일(`._*`)을 `.DS_Store`처럼 OS 메타데이터로 봅니다. macOS는 FAT·exFAT·일부 공유에 바이트만 쓴 사본에도 이 파일을 만듭니다.

## [0.28.0] - 2026-10-27

### Added

- #20 PR5: 공유본을 받은 독자 쪽 검증입니다. 저장한 사본을 원본 없는 한국어·공백 경로와 HTTP 하위 경로에서 순회하고, OS 도구로 ZIP을 풀어
  대조하는 시험이 세 OS CI에서 돕니다. 브라우저 E2E(Playwright, `browser` 의존성 그룹)가 Linux 레그에서 Chromium으로 돕니다.
- 공유본 페이지에 CSP meta와 `data:` 아이콘을 둡니다. 사용자 HTML을 여는 frame은 `sandbox="allow-same-origin"`이라 `file://`에서도 자기 그림을
  불러옵니다(스크립트는 실행되지 않음, 2026-10-27 소유자 결정). `publication.js`가 없으면 안내를 보이고, 없는 파일은 패키지 경로로 적습니다.
  그림 페이지는 run으로, run 페이지는 코드와 입력·출력으로 잇습니다. 0.27.0 이하의 `--verify`는 0.28.0 사본을 거절합니다.
- 포함한 run의 사본 코드 안에서는 같은 스크립트의 run들이 기록한 그림 이름을 누출로 보지 않습니다. 사본에 넣지 않은 그 그림은 계속 빠지고
  다른 곳과 다른 스크립트의 코드에서는 그 이름이 금지입니다(2026-10-27 소유자 결정).

### Fixed

- 같은 스크립트를 같은 초에 두 번 실행해 생긴 run `X`·`X-2` 가운데 `X-2`만 담은 사본이 `X-2` 안의 `X`를 누출로 보고 멈췄습니다. 포함된 항목의
  ID(run ID·`visualization_id`·Report ID·CONTEXT 버전) 안에만 나오는 금지 토큰은 그 ID로 봅니다. `X`가 따로 나오거나 `<run_id>/<그림>` 키 안에
  나오면 여전히 멈춥니다(2026-10-27 소유자 결정). 환경 필드에는 이 예외와 코드 예외가 없습니다.
- run이 읽은 가져온 데이터셋이 사본에 없어, 그 이름을 담은 그림 caption이 멈췄습니다. 그 데이터셋은 이제 run과 함께 들어갑니다(read에서는 이름).
- 이전 CONTEXT 버전이 기준 버전과 같은 줄을 담으면 문장 토큰으로 멈췄습니다. 포함한 글의 한 줄과 통째로 같은 줄은 금지하지 않습니다.
- `plotly.min.js`가 빠진 사본의 안내가 페이지 기준의 없는 경로를 적었습니다. 패키지 경로 `assets/plotly.min.js`를 적습니다.
- 누출 검사가 금지 토큰마다 모든 글을 다시 대조해 #41 M fixture의 사본 하나에 몇 시간 걸렸습니다. 금지 목록을 한 번 색인해 같은 판정을 몇
  초 안에 냅니다.

## [0.27.0] - 2026-10-26

### Added

- #20 PR4: Report 범위의 공유본입니다. `analytics build`와 `--preview`가 `--report ID[@REV]`, `--scope project|reports`,
  `--collection ID@REV`, `--allow-withdrawn`을 받습니다. 고른 Report 버전은 버전 단위로 원래 경로 그대로 복사하고, 그 버전이 인용한
  근거(`based_on`)와 그 부속까지만 담습니다. 보기 페이지는 주입한 ReportRenderer의 문서를 스크립트 없는 frame으로 열고 원본 다운로드를
  둡니다. 묶음은 complete 구성원의 정확한 버전과 구성원 표(키·상태·사유)를 담습니다. Report 설명은 summary·purpose·change_reason·
  content_status만 공유합니다(2026-10-26 소유자 결정). manifest의 `scope.reports`가 고른 버전·manifest SHA-256·파일 대응을 남기고
  `--verify`가 대조합니다. 공유할 수 없는 버전은 `report_not_shareable`과 사유로 멈춥니다. 0.26.0 이하는 Report 사본을 검사하지 못합니다.

## [0.26.0] - 2026-10-22

### Added

- [#120](https://github.com/handochan/aelix-analytics/pull/120), #20 PR3: 사적 build·`analytics.publication/1` manifest와 완료 이벤트 결박,
  불확실 append 재조회, `--list`·독립 `--verify`, 프로젝트 밖 ZIP 생성/재생성을 더합니다. Workspace의 Timeline과 publication 참조는
  기록된 정체성·완료 상태와 현재 폴더 검사 결과를 따로 표시합니다. Report/collection 공유·publish·독자 수용은 후속입니다.

## [0.25.0] - 2026-10-21

### Added

- [#19](https://github.com/handochan/aelix-analytics/issues/19) PR3: Workspace의 `Reports` 탭(Insights 뒤)과 Report마다의 페이지입니다.
  탭은 Report마다 최신 버전 한 줄(`Version n of N`, 저장 시각, 철회·파일·content_status·묶음 `n of N complete`를 따로)을 보이고 본문은 읽지 않습니다.
  페이지는 #99의 버전 표현과, 버전마다 본문보다 먼저 시점·범위(`Created at`·`Based on`·scope), 판정한 근거, 묶음 구성원(사유·정확한 버전),
  원본 파일, 앞 버전과의 비교, 인용한 기록 수를 보입니다. 본문은 주입한 ReportRenderer가 만든 별도 문서로 열고 Workspace 페이지에 넣지
  않습니다(HTML·기타 형식과 바뀐 파일은 원본만). report_revision 참조 배지와 관계 페이지가 Report 페이지로 이어집니다.
  ReadModel에 `report_histories()`·`report_citations()`가 생겼습니다([계약 C19](docs/CONTRACTS.md#c19-workspace의-reports-탭과-페이지-kit-0250-19-pr3)).

## [0.24.0] - 2026-10-19

### Added

- #100: 관계 페이지에 `Provenance`·`All relations`·`History` 탭이 생겼습니다. `Provenance`는 기록·run·시각화 버전·데이터 파일이 무엇에서
  만들어졌는지(`Where it comes from`)와 무엇이 그것을 썼는지(`What uses it`)를 run 단위로 따라간 경로입니다: 인용 → run → 입력 → 그 바이트의
  생산자 후보 run → … → 가져온 데이터, 각 run이 만든 시각화는 곁가지로. 상자는 종류 이름·색·모양(run은 육각형), 상태(`Unchanged`·
  `Changed since read`·`Missing now`, 바뀐 파일은 지금 바이트를 쓴 run 후보)와 잇는 문장을 담고, JS 없이나 좁은 화면에서는 세로 목록,
  넓은 화면에서는 그림입니다. 노드 20개·선 30개를 넘으면 생략 수와 `Continue from here`를 보이고, 순환과 생산자 후보 여러 개를 표시합니다.
  `What can be checked`가 인용·run·코드 보존·가져온 데이터·중간 데이터·재실행 비교·분석 검사/결론 검토를 따로 말합니다. 결론의 증명이나 행
  단위 계보가 아닙니다.
- #100: `analytics_status`·`analytics status`·SDK `status`의 `part=relations`가 `direction=sources|uses`와 `depth`를 받아 같은 경로를
  같은 예산으로 돌려줍니다(새 도구·명령 이름 없음, 설계 §12의 3). 한 단계 조회는 그대로입니다.

### Fixed

- [PR #125](https://github.com/handochan/aelix-analytics/pull/125), #65: 새 프로젝트의 제목에 `"`·`\`·줄바꿈 같은 제어 문자(탭 제외)가 있으면 `pyproject.toml`이 TOML로 읽히지 않아 uv가 환경을 만들지 못했습니다.
  이제 제목을 escape한 TOML 문자열로 넣어 `description`이 제목 그대로 읽힙니다. 템플릿은 한 번에 채워, 제목 안의 `{{date}}` 같은 글도 쓴
  그대로 남습니다(`CONTEXT.md` 포함). kit 번호는 올리지 않았습니다.

## [0.23.0] - 2026-10-19

### Added

- #20 PR2: `analytics build --preview`와 명시적 `/analytics build --preview`로 read/evidence 범위의 메모리 패키지·링크·형식·누출 검사를 확인합니다. 원본 해시·과거 버전을 대조하고 파일별 제외와 검사 상태를 표시하며 프로젝트·환경을 새로 쓰지 않습니다. 저장 build·publication 결박·Report/collection·ZIP·publish는 후속입니다.

## [0.22.0] - 2026-10-19

### Added

- Report optional metadata and exact partial collection snapshots, with canonical metadata bytes bound through the existing retry fingerprint. CLI `reports save --metadata` and SDK use the same path ([PR118](https://github.com/handochan/aelix-analytics/pull/118), #19 PR2).
- Byte-only ReportRenderer contract and conservative Markdown/text views with original download links; arbitrary HTML/SVG/PDF/Office remain download-only. Workspace Reports integration follows in PR3.

## [0.21.0] - 2026-10-18

- #20 PR1: 内부 공유 모델·read/evidence 투영·공통 범위 닫힘·고정 snapshot과 `content_seq`를 구현했습니다. 허용 필드·참조 상태·파일 역할을 모델에서 검증하며 build/preview 명령·패키지 writer·Report 범위는 후속 PR입니다. 공개 진입점과 저장 형식은 그대로여서 kit 번호를 별도로 올리지 않았습니다.

- [#116](https://github.com/handochan/aelix-analytics/pull/116): Report 파일을 불변 버전으로 등록·보존하는 CLI/SDK, 같은 요청의 재시도·중단 복구·이전 버전 충돌 검사, 정확한 버전 철회/복원과 prepared 정리를 추가했습니다. metadata·이력과 선택한 파일 범위를 모델 없이 읽으며 Reports 화면·반복 묶음·형식별 보기는 후속 PR입니다.

## [0.20.0] - 2026-10-18

### Fixed

- #46: 입력 감지가 실행 중 glob·디렉터리500개 또는 정적 경로 글자200개 상한에 걸리면 기존 run `warnings`에 상한·감지 패스가 생략한 파일 후보 수를 남깁니다.
  실행 응답과 run 화면에 표시하고, 신선도·계보는 기록된 입력까지만 본다는 한계를 알립니다. 다른 패스가 같은 파일을 기록할 수 있으므로 패스별 수를 전체 run의 고유 누락 수로 보지 않습니다.
- #46: 정적 스캔의 경로 글자와 glob 결과를 정렬하여 같은 입력 목록을 기록합니다. 디렉터리는 생략 수를 세기 위해 나머지 이름을 열거하되 파일 내용 해시는500개까지만 읽습니다.

### Changed

- #46: 지표 관측이 많은 입력 참조 때문에 journal50KiB 한도를 넘는 실제 사례와 기존 거절·최종 기록 실패를 회귀시험하고 문서에 명시했습니다.
  참조 의미·저장 형식은 그대로이며 처리 방식 결정은 [#114](https://github.com/handochan/aelix-analytics/issues/114)에서 이어갑니다.

## [0.19.0] - 2026-10-18

### Added

- #99: Workspace가 버전이 있는 대상을 같은 모양으로 보입니다: 시각화(성공한 run마다), 데이터 파일(같은 경로의 다른 바이트마다; 같은 바이트를 다시 쓰면 재기록),
  스크립트 코드(다른 스냅샷 hash마다; 예전 코드로 돌아가면 그 번호), CONTEXT.md(스냅샷마다). `Version n of N · 시각`, 시간축 띠, 바뀐 이유 배지, 같은 원인의 버전을 접은 묶음,
  버전별 사용처(인용한 기록, 읽은 run, 코드의 run과 만든 버전, 그 버전일 때 쓴 인사이트), 최신 버전을 아직 아무도 쓰지 않았을 때의 안내가 있습니다.
  번호는 화면을 만들 때 세는 값이고, 링크와 인용은 run ID·sha256·스냅샷 이름을 그대로 씁니다. 목록은 JavaScript 없이 읽힙니다.
- #99: 스크립트마다 페이지(`scripts/<이름>-<hash>.html`)가 생겼습니다. 코드 버전과 그 diff, 만든 시각화·데이터를 보입니다. run 페이지의 `code version n of N`이 그리로 잇습니다.
- #99: 정정으로 이어진 기록의 관계 페이지에 정정 이력(`Correction history`)이 번호 없이 보입니다.
- #99: 읽기 모델에 버전 이력 함수(`visualization_history`·`data_history`·`code_history`·`context_history`·`correction_history`)가 생겼습니다. 기록 형식은 그대로입니다.

### Changed

- #99: 시각화 카드의 `vN` 배지 제목이 `Version n of N`이고, 이전 버전의 날짜 링크 대신 접은 띠와 `Version history` 링크가 있습니다.
  데이터셋 페이지는 머리 아래에 버전 이력을, Context 페이지는 diff 목록 대신 버전 이력(각 버전의 diff는 그 행 안)과 지금의 고정 섹션을 보이고, 지금의 CONTEXT.md는 접혀 있습니다.

## [0.18.0] - 2026-10-17

### Added

- #98: Workspace에 Analysis map(분석 지도) 탭이 생겼습니다. 스크립트와 그 run을 육각형 상자 하나로, 한 스크립트의 run이 쓰고 다른 스크립트의 run이 읽은 파일(경로와 바이트가 같음)을 화살표 위의 칩으로 보입니다.
  run 수가 많은 흐름 셋을 펼치고 나머지는 접습니다. 성공하지 못한 run과 그 run을 인용한 인사이트, 입력·앞 단계가 바뀐 스크립트, 생산자 후보가 여럿인 파일, 순환을 표시하고 `Needs attention`에 모읍니다.
  좁은 화면에서는 같은 내용이 글 목록으로 읽히고, 넓은 화면에서는 `Read the map as a list`를 펼치면 같은 목록이 됩니다(JavaScript 없이 동작). 생산자 후보는 확정 연결이 아니며 행 단위 계보도 아닙니다.

### Changed

- #98: Overview를 다시 짰습니다. CONTEXT.md의 고정 섹션(쓴 그대로)과 분석 초점, 분석 상태 6칸(인사이트의 근거, run, 입력 변경, 열린 항목, 재실행 비교, 분석 검사·결론 검토)이 첫 화면에 있고, 칸마다 따로 세며 하나의 점수로 합치지 않습니다.
  숫자 타일 다섯 개 대신 분석 지도 요약(가져온 데이터 → run → 시각화 → 인사이트)이 있고, 목록은 6개씩 보인 뒤 Insights 탭과 열린 항목의 목록 페이지(`lists/open-<n>.html`)로 잇습니다.
  최근 활동과 기록 범위·작업 피드백은 접혀 있습니다. 구역 탭에 항목 수가 보입니다. `Key information`은 `Current insights`, `Recent journal entries`는 `Recent activity`가 되었습니다.

## [0.17.0] - 2026-10-17

### Changed

- [PR #103](https://github.com/handochan/aelix-analytics/pull/103), #97: Workspace의 기록 목록이 기록마다 한 줄 행입니다(종류, 글, id·시각·작성자, 참조 판정 배지, 관계 링크 하나 `Relations N`).
  `State: current` 반복과 `Evidence`·`Related items`·`History` 세 링크를 없앴습니다. 기록의 상태는 정정·철회처럼 바뀐 때만 배지로 보입니다.
  참조 판정은 표시와 글자로 보입니다(`Version unbound` → `Version not named`, `Missing` → `Not found when cited`·`File missing now` 등, `Producer ambiguous` → `Several possible sources`).
  저장 값은 관계 페이지의 Details에 원문 그대로 있습니다.
- [PR #103](https://github.com/handochan/aelix-analytics/pull/103), #97: Timeline·Insights의 종류 필터가 종류별 전체 목록 페이지(`lists/kind-<kind>-<n>.html`)로 가는 링크입니다. 개수는 journal 전체 기준이고 JavaScript 없이 동작합니다.
- [PR #103](https://github.com/handochan/aelix-analytics/pull/103), #97: 관계 페이지는 기록의 글을 제목으로 두고, 정정 안내, "This record cites"·"Cited by" 묶음, 관계마다의 Details, 접힌 기술 세부로 다시 짰습니다.
  돌아가기 링크는 돌아갈 곳의 이름을 보입니다(`← Back to Insights`).
- [PR #103](https://github.com/handochan/aelix-analytics/pull/103), #97: 좁은 화면과 글자 확대: 글자 크기는 rem, 화면 나눔은 em이고, 좁은 화면의 상단 막대는 한 줄(메뉴 단추)이며 구역 탭은 넘치는 쪽을 흐리게 보입니다.
  주요 컨트롤은 44px 이상이고, plotly는 첫 그림이 보일 때 읽습니다(페이지를 막는 script가 아님). Data·Runs 표의 행에 id가 있어 원점 복귀가 그 행으로 돌아옵니다.

## [0.16.0] - 2026-10-17

### Added

- [PR #102](https://github.com/handochan/aelix-analytics/pull/102), #96: Workspace의 kit 문구를 message key 카탈로그(`en.json` 원본, `ko.json` 한국어)로 옮기고, 상단 메뉴로 화면을 English/한국어로 바꿉니다.
  선택은 브라우저에 기억하고 저장소가 막히면 URL 상태로 이어 갑니다. 사람이 쓴 글·경로·ID·코드와 기록은 바꾸지 않고, 종류·상태 같은 저장 값은
  화면의 이름표만 화면 언어로 보입니다(원래 값은 기록 원문에 그대로 있습니다).
  날짜는 화면 언어의 형식으로 보이고 기록의 offset을 바꾸지 않습니다. JavaScript가 없으면 지금처럼 영어입니다.

## [0.15.0] - 2026-10-14

### Added

- [PR #94](https://github.com/handochan/aelix-analytics/pull/94), #18: Insights·정확한 선택 버전의 작은 관계 그래프와 텍스트 대안, 제한된 첫 목록과 오프라인 전체 페이지 연결,
  필터·버전·원래 카드 위치를 유지하는 URL 복귀 상태를 제공합니다. 공통 읽기 모델의 판단을 유지하며,
  최신 버전은 별도 선택입니다. 실제 file URL·키보드·모바일·기록 규모의 소유자 QA는 구현 시험과 별도입니다.

## [0.14.0] - 2026-10-11

### Added

- [PR #93](https://github.com/handochan/aelix-analytics/pull/93), #16: authored/결정적 checkpoint를 같은 CLI·SDK·기존 record tool에서 작성합니다. 정확한 journal/CONTEXT/근거/Origin 기준,
  needs_review와 updates_available의 독립 평가, immutable 원문과 제한된 인계/후속 페이지를 제공합니다. SDK pending은 호출 당시 기준을 유지하며
  미래 근거 실패를 finalize_errors에 남깁니다. 모델 호출·새 model tool은 추가하지 않습니다. 실제 모델/사람 Q17과 릴리스는 별도 게이트입니다.

## [0.13.0] - 2026-10-11

번호를 붙인 변경은 [#17 B3-c 구현 PR92](https://github.com/handochan/aelix-analytics/pull/92)입니다.

- Aelix 사람 명령에 자산 목록·상세·요청 검토·상태 변경·명시적 프로젝트 등록과 현재 세션의 제안 모드 선택을 추가합니다.
- 상시 모드의 다음 턴 맥락과 일반 사람 상태는 CLI와 공용 창에서 먼저 기록한 제안 하나만 보입니다. 턴 종료는 파생 통계 사전 판정만 하며 추가 모델·새 턴·UI 알림을 시작하지 않습니다.
- Workspace Analysis assets는 후보 버전·저장된 판정과 미응답 알림을 정식 기록 링크로 읽습니다. 실제 여섯 도구 정의와 맥락의 Q11 bytes·검증된 tokenizer tokens를 합성 fixture에서 계측합니다.

## [0.12.0] - 2026-10-11

번호를 붙인 변경은 [#17 B3-b 구현 PR91](https://github.com/handochan/aelix-analytics/pull/91)입니다.

- 사람의 CLI `assets mode`와 SDK `set_asset_mode`로 프로젝트의 요청 시/상시 제안 모드를 선택합니다. 기본 모드는 on_demand이며 모델을 호출하지 않습니다.
- 일반 사람 텍스트 status에서 확정 근거·점수·거절 사유·명시적 정체성·롤링 창을 잠금 안에서 확인하고 자동 알림 하나를 먼저 기록합니다. 출력 실패도 창을 소비하며 미응답 기록은 pending으로 조회합니다.
- JSON·에이전트·SDK status와 모든 records/relations/context 상세 페이지는 자동 알림을 발행하지 않습니다. Aelix 세션·맥락 발행·Workspace 자산 화면과 Q11은 다음 B3-c 범위입니다.

## [0.11.0] - 2026-10-10

번호를 붙인 변경은 [#15 구현 PR89](https://github.com/handochan/aelix-analytics/pull/89)입니다.

- 기존 analytics_status와 CLI·SDK에서 같은 기준으로 기록 검색·전체 필드·맥락 섹션·한 단계 근거를 페이지로 읽습니다.
- 한국어·코드 어휘, 과거 판단·정정 연결, source revision/cursor와 읽는 동안의 변경을 표시합니다. 파생 인덱스가 없어도 원본으로 답합니다.

## [0.10.0] - 2026-10-10

번호를 붙인 변경은 [#17 B3-a 구현 PR88](https://github.com/handochan/aelix-analytics/pull/88)입니다.

- 분석 자산(Analysis asset)의 후보·검사·효과를 CLI·SDK·기존 analytics_record 도구에서 기록하고, 정확한 산출물 버전·독립 입력·경계 검사로 승격합니다.
- 명시적 프로젝트 등록은 원본 후보 바이트를 보존하고 목적지에 복사하며, 게시된 작업 receipt가 있는 불완전 등록만 이어서 기록합니다. 같은 내용의 기존 파일을 이 작업의 결과로 채택하지 않습니다.
- 요청한 후보 검토는 모델 호출 없이 판정하고 requested 이력을 남깁니다. 자동 제안·모드·Aelix 세션/맥락 발행은 #17의 다음 구현에서 다룹니다.
- 새 이름은 Asset candidate / Asset suggestion입니다. 과거 reuse_* 기록·논리 키·참조는 그대로 읽습니다. 등록·실제 loader 발견·실행은 각각의 상태로 보입니다.

## [0.9.0] - 2026-10-10

- CLI·SDK·기존 analytics_record 도구의 공통 경로로 미정/구체화 지표 정의, 정확한 부모·수정 버전, 현재 분석 초점과 명시적인 run 관측을 기록합니다.
- run 시작의 초점과 과거 정의·관측 범위를 보존하며 실행 상태·기록 완료·미검증 계산을 구별합니다. 자유 Python 분석에는 지표 등록이 필요하지 않습니다.
- 구조화 details가 상태 변경 관계를 정하고 추가 caller 상태 변경은 거절합니다. 잠금 안에서 동시 수정을 다시 검사하며 과거 비구조화 기록을 추정으로 바꾸지 않습니다.

## [0.8.0] - 2026-10-09

번호를 붙인 PR은 [#13]의 셋째 구현 PR(③, 새 writer와 정책 전환)인 [#84]입니다. 기록 형식이 바뀌는 버전입니다:
이 kit은 새 형식(`analytics.json`)의 프로젝트에만 쓰고, 그 전의 `lab.json` 프로젝트는 읽기만 하며 `analytics migrate`로 새 폴더에 옮깁니다.
바뀐 저장 이름의 표는 [사용 안내](docs/USER-GUIDE.md#옛-이름에서-옮기기)에 있습니다.

### Added

- `analytics migrate --to DIR [--dry-run]`(설치본 `analytics`, `bin/analytics`; kit의 `migrate`): `lab.json` 프로젝트를 새 빈 폴더에 새 형식으로
  복사합니다. 원본에는 옛 kit의 잠금 파일 둘 말고는 쓰지 않고, `--dry-run`은 아무것도 쓰지 않고 계획과 거절 이유를 먼저 보이며, 끊긴 전환은 같은
  명령으로 잇고 끝난 전환을 다시 부르면 원본과 사본을 대조합니다. 두 런처는 이 명령을 프로젝트의 환경 없이(`uv run --no-project`) 부르고, 커밋한
  뒤 kit이 답한 목적지(`~` 포함, kit이 푼 경로)의 환경을 `uv sync --locked`로 준비합니다(실패해도 전환은 끝났다고 알리고 0). 에이전트가 부른
  전환은 보고서와 응답에 `agent`로 남습니다.
  aelix의 도구·`/analytics`에는 이 명령이 없습니다. `.venv/`·`report/`·캐시·잠금과 운영체제 메타 파일(`.DS_Store`·`Thumbs.db`·`desktop.ini`,
  macOS가 FAT·exFAT 같은 볼륨에 만드는 AppleDouble `._<이름>`; AppleDouble은 2026-10-09 소유자 결정이며 일반 파일만, 그런 이름의 폴더·링크는
  보통 항목으로 복사)은 복사하지 않고 보고서에 적으며, 목적지의 것은 무시합니다(복사가 원본의 폴더·링크를 놓을 경로의 것은 쓰기 전에
  `not_empty`로 거절). 첫 ledger 줄이 끊긴 전환 디렉터리 옆에 macOS가 남긴
  `._progress.jsonl`도 내용으로 보지 않아 다시 부르면 새로 시작하고, 그 디렉터리를 지우지 못하면 `destination_write_failed`로 지울 폴더를
  알립니다. 그래서 macOS에서도 FAT32 같은 볼륨으로 전환할 수 있습니다 ([#84]).
- 링크를 만들 수 없는 목적지(FAT·exFAT 등)에서는 전환이 표식을 제자리에 쓰지 않고 이미 있는 이름을 바꾸지 않는 rename(Linux
  `renameat2(RENAME_NOREPLACE)`, macOS `renamex_np(RENAME_EXCL)`, Windows `os.rename`; 포트의 `AtomicFiles.rename_new`)으로 게시합니다. 그것도
  없는 목적지는 아무것도 복사하기 전에 `destination_invalid`(`details.reason: no_exclusive_rename`)로 거절합니다 ([#84]).
- aelix 확장이 aelix 프로세스의 환경에 `AELIX_ANALYTICS_ACTOR=agent`와 그 세션을 넣으므로, 에이전트가 aelix의 bash 도구로 부른 `analytics`·
  `python -m aelix_analytics`가 `agent`로 기록됩니다. 사람이 aelix에서 `!analytics …`처럼 친 줄이 aelix가 그 줄을 돌릴 셸(POSIX 셸이나
  PowerShell)로 읽어 전체로 kit 명령 하나이면 확장의 `user_bash` 처리가 `human`으로 기록하게 하고, 다른 `!` 줄 — kit을 부르지 않거나,
  `;`·`&&`·`|`·줄바꿈·`$(…)` 등으로 다른 명령과 합친 줄, 셸마다 읽는 법이 다른 `$`·`env -S`·모르는 옵션이 든 줄, cmd·fish 같은 다른 셸의 줄,
  Windows에서 cmd가 다시 읽을 수 있는 글자(`&`·`|`·`%`·`"` 등)를 담은 단어가 있는 줄, 셸이 펼치는 패턴·중괄호(`*`·`{a,b}`)나 PowerShell이
  단어를 달리 나누는 것(`'a'b`·`-p3.12`·`a,b`·`@x`)이 든 줄 — 은 건드리지 않습니다(그 안의 kit 기록은 `agent`). 한계: aelix 0.1.0b2는 마지막 확장의 답만 쓰므로, `!` 명령을 막거나 다른 실행기로 돌리는 확장이 먼저
  등록되면 kit 명령 하나인 줄에 한해 이 처리가 그 막음·실행기를 덮습니다(소유자가 2026-10-09에 그 범위로 정함, [현재 계약](docs/CONTRACTS.md)
  A). aelix 밖의 에이전트 호스트는 `AELIX_ANALYTICS_ACTOR=agent`를 설정합니다 ([#84]).

### Changed

- 쓰는 형식이 `analytics.project/2`입니다. `lab.json` 프로젝트의 모든 쓰기(run·import·record·render·demo, SDK, aelix 도구와 `/analytics`)는 새
  오류 `migration_required`와 전환하는 법을 알리는 안내로 첫 부수 효과 전에 거절되고, 맥락 동기화·캐시·로그 같은 부수 쓰기는 건너뜁니다. `status`
  JSON의 `project.migration_hint`와 글·맥락 블록의 `Older record format: …` 줄이 그것을 알립니다. `analytics open`은 있는 `report/index.html`을
  열고 더 갱신되지 않는다고 적으며, 페이지가 없으면 만들지 않고 그 사실과 전환하는 법을 적고 1로 끝납니다. 위쪽 디렉터리에 `lab.json`이 있는 새 형식 프로젝트는 `project.older_project_above`와 `warning:` 줄로
  알립니다 ([#84]).
- 새 프로젝트(`analytics init`·`demo`, `/analytics init`·`demo`, `analytics_init`)는 새 저장 이름입니다: `analytics.json`(`project_id`,
  `min_writer_version`·`kit_version` 0.8.0), `.analytics/`, `workspace/`, `data/imported/`, `runs/<id>/visualizations/`, 새 `.gitignore`.
  다른 프로젝트 안의 디렉터리와 끝나지 않은 전환의 목적지(표식 없이 전환 기록만 있는 폴더) 안에는 만들지 않습니다(`destination_invalid`,
  `details.reason: inside_project`; 전환 목적지는 2026-10-09 소유자 결정이며 `analytics migrate --to`도 같음). 그 전환은 같은 명령으로 이어
  끝냅니다. `.DS_Store`와 AppleDouble `._<이름>` 파일만 있는 폴더는 빈 폴더로 봅니다(그런 이름의 폴더·링크는 항목) ([#84]).
- 기록: journal 줄은 `analytics.event/2`(`actor_basis`·`means`·`request_id`, 쓰는 때 결박한 참조의 `version_binding`·`relation`·`basis`·`digest`),
  run은 `analytics.run/2`(`visualizations[]`·`sha256`·`data_sha256`, `reproduction.visualizations`), 가져오기는 `data/imported/`의
  `analytics.dataset/1`, 입출력의 `via`는 `analytics.*`, 맥락 버전은 `.analytics/context/`이고 `context` 이벤트가 sha256으로 가리킵니다.
  옛 형식의 기록은 그대로 읽습니다 ([#84]).
- 기록의 본문을 자르지 않습니다. 32 KiB(UTF-8)를 넘거나 줄(LF 포함)이 50 KiB 미만이 아니면 새 오류 `text_too_long`이고 아무것도 쓰지
  않습니다 — `record`·`analytics_record`가 먼저 하던 맥락 동기화도 하지 않고, run 안의 `analytics.record`는 부를 때 예외입니다(전에는 모든
  진입점이 4,000자 뒤를 버렸습니다). kit이 만드는 기록(가져오기·run 완료·프로젝트 생성)은 다른 곳에 통째로 남는 설명·제목을 4,000자까지
  인용합니다. 이벤트당 참조 24개의 상한과 풀지 못한 이름의 `other[]`는 없어졌습니다 ([#84]).
- kind `gap`은 `workflow_feedback`이 되었습니다. 입력의 `gap`은 `bad_kind`(안내가 새 이름을 알림)이고, kit CLI `record`의 모르는 kind는 사용법
  오류 2가 아니라 `bad_kind`와 1입니다. 옛 기록의 `gap`은 그대로 읽습니다 ([#84]).
- 쓰기(`record`·`run`·`import`·`init`·`render`·`demo`·`migrate`, `analytics_init`)의 응답에 `request_id`가 있고, `record`는 결박(`bindings`)과
  상태 변화(`targets`: `state_before`·`state_after`, 이미 닫힌 대상이면 앞의 기록 `made_by`)를 돌려줍니다. 공통 writer의 상태 변경(`record_update`)은
  같은 상태 변경이 겹치면 `state_conflict`로 거절하며, 그것을 부르는 공개 입력은 #14·#19가 엽니다 ([#84]).
- 작성 출처: 기록에 `actor_basis`(`declared`·`inferred`)와 `means`(`cli`·`sdk`·`tool`·`command`·`hook`)가 있습니다. `analytics`·
  `bin/analytics`는 `AELIX_ANALYTICS_ACTOR=human`을 채워 넘기지 않아 사람이 부른 기록은 `human`·`inferred`이고, run 밖 SDK의 작성 주체는
  `script`가 아니라 `human`(또는 밝힌 값)과 `sdk`입니다. kit CLI는 확장이 넘기는 내부 변수 `AELIX_ANALYTICS_MEANS`를 읽고 닫힌 목록 밖의 값은 새
  오류 `bad_means`로 거절합니다 ([#84]).
- 신뢰 목록이 `analytics-projects.json`(`analytics.trust/1`)입니다. 옛 `lab-projects.json`은 고치지 않고 `lab.json` 프로젝트의 활성화에만
  읽습니다 ([#84]).
- 관리 디렉터리가 표식의 배치마다입니다: 새 프로젝트의 `.lab/`·`report/`는 사람의 폴더라 run이 거기 쓴 파일은 출력이고, 새 프로젝트의
  `workspace/`·`.analytics/`는 출력이 아닙니다 ([#84]).
- `analytics`·`bin/analytics`의 프로젝트 찾기가 표식 없는 전환 목적지에서 멈추고 그 자리의 명령을 환경 없이 kit에 넘겨 `migration_incomplete`를
  보입니다(전에는 지나 위로 올라갔고, uv가 그 자리에 `.venv/`를 만들 수 있었습니다). aelix 확장도 명시한 프로젝트가 그런 목적지이면
  `migration_incomplete`입니다 ([#84]).

### Removed

- 공개 계약이 아닌 내부 이름 `core.add_note`·`append_event`·`NOTE_KINDS`·`MAX_EVENT_TEXT`·`MAX_EVENT_REFS`·`resolve_ref_aliases`와
  `/1` 쓰기 경로. 기록은 `core.record`·`writer.Writer`로 씁니다. 저장소 도구 `tools/eval_fixtures.py`의 `--format v1`은 `--kit-root`로 준
  0.8.0 전 kit으로만 만듭니다 ([#84]).

자세한 것은 [현재 계약](docs/CONTRACTS.md) A–G와 F1의 0.8.0 절, [측정 기록](docs/verification/2026-10-09-issue-13-writer.md)에 있습니다.

## [0.7.0] - 2026-10-08

번호를 붙인 PR은 [#13]의 둘째 구현 PR(①, 표식 판정과 쓰기 게이트)인 [#80]입니다.

### Changed

- 프로젝트를 `analytics.json`과 `lab.json` 가운데 가장 가까운 표식으로 찾습니다(kit CLI, SDK, `analytics`, `bin/analytics`, aelix 확장).
  `lab.json` 프로젝트 아래의 `analytics.json` 디렉터리에서 부른 명령은 더 이상 위쪽 프로젝트에 쓰지 않습니다. 사람의 파일인 `analytics.json`
  (예: `data/exports/analytics.json`)도 그 디렉터리에서 찾기를 멈추게 하므로, 그 안에서 부른 쓰기는 위쪽 프로젝트 대신 `marker_invalid`로
  거절되고 hint가 그 파일이 사람의 것일 수 있다는 것과 진입점마다 프로젝트 루트를 고르는 법을 알립니다. `analytics`와 `bin/analytics`는 표식
  이름의 항목이 디렉터리가 아니면(FIFO·링크 포함) 거기서 멈추고 kit이 거기서 다시 위로 찾습니다. `open`은 kit처럼 어디로도 이어지지 않는
  링크를 표식으로 세지 않고 kit이 프로젝트로 삼는 디렉터리의 페이지를 열며, 두 표식이 다 있는 디렉터리에서는 이미 만든 페이지도 열지
  않습니다 ([#80]).
- 이 kit은 `lab.json`(`lab.project/1`) 프로젝트에만 씁니다. 새 형식(`analytics.json`, `analytics.project/2`)·모르는 형식의 표식은
  `project_too_new`, 표식이 아닌 `analytics.json`이나 읽지 못하는 표식은 새 오류 `marker_invalid`, 두 표식은 새 오류 `marker_conflict`로
  쓰기를 첫 부수 효과 전에 거절하고 프로젝트를 바꾸지 않습니다. 읽기는 두 표식만 거절하고, 쓰지 않는 프로젝트에서는 맥락 동기화·캐시·
  `queries.jsonl`·`telemetry.jsonl`·Workspace 렌더 예약을 건너뜁니다. 모르는 표식의 프로젝트도 이제 읽습니다(전에는 읽기도 거절) ([#80]).
- `status` JSON에 표식의 판정(`project.marker`·`format`·`writable`·`write_refusal`)과 `writes_skipped`가 생기고, 쓰지 않는 프로젝트의 글과
  맥락 블록이 `read only:` 줄로 시작합니다. `not_listed`는 없어졌습니다 ([#80]).
- `analytics.event/2` 기록이 목록·맥락 블록·Workspace에 `lab.event/1` 기록과 함께 seq 순서로 보입니다 ([#80]).
- 새 writer가 쓸 `analytics.run/2`(Visualization `visualizations[]`·`visualization_id`·`sha256`, `reproduction.visualizations`)와
  `analytics.dataset/1`(`data/imported/`)을 읽고, 두 run 형식의 Visualization과 재실행 비교를 모든 화면과 재실행 비교에서 같게 읽습니다.
  `data/imported/`의 데이터셋은 `analytics.json` 프로젝트에서만 목록·view에 들고, `lab.json` 프로젝트의 데이터셋은 전처럼 `data/raw`·
  `data/derived`입니다. 가져오기 기록은 두 자리에서 다 읽으므로 `lab.json` 프로젝트의 `data/imported/`에 사람이 둔 `*.meta.json`은
  `status`·Workspace에 `unsupported`나 `damaged`로 보입니다. `status`와 Workspace의 CONTEXT 이력은 `.analytics/context/`의 버전도
  보입니다. 읽기 규칙 번호가 2가 되어 `source_revision` 값이 바뀝니다 ([#80]).

같은 번호에 [#13]의 전환 엔진 PR(②, [#82])이 다음을 더했습니다.

### Added

- `lab.json` 프로젝트를 새 폴더에 새 형식(`analytics.json`)으로 복사하는 전환 엔진(`aelix_analytics.migration`). 원본에는 옛 kit의 잠금 파일
  둘 말고는 쓰지 않고, 목적지에 만드는 파일은 모두 ledger에 먼저 적은 뒤 없는 이름에만 만들며(이 전환의 디렉터리 안 파일은 교체로 다시 씀),
  목적지 안의 링크를 따라가지 않고, 표식 게시가 마지막 커밋 지점이고, 끊기면 같은 호출로 잇습니다. 아직 명령으로 열지 않았습니다: `analytics migrate`는 다음 PR이 열고, 이 kit의 명령·도구는 그런 목적지에 쓰지 않습니다.
  기록 schema에 `analytics.migration/1`(계획·매핑·보고서)과 표식의 `migration`이 있습니다 ([#82]).

### Changed

- 표식 없이 `.analytics/migration/`이나 `.analytics/migration.lock`이 있는 디렉터리(커밋하지 않은 전환의 목적지)에서 kit CLI·SDK의 찾기가
  멈추고 모든 쓰기와 읽기를 새 오류 `migration_incomplete`로 거절합니다. 확장의 작업 디렉터리 찾기도 거기서 멈춥니다. 전에는 그런 디렉터리를
  지나 위로 올라갔습니다 ([#82]).
- 전환으로 만든 프로젝트는 옛 kit의 run이 기록한 경로를 그 전환의 매핑(원본 루트의 철자, 복사한 바깥 링크의 대상, `.lab/` → `.analytics/`)을
  거쳐 읽고, `status` JSON에 `project.migration`이 있습니다. 읽기 규칙 번호가 3이 되어 `source_revision` 값이 바뀝니다 ([#82]).

기록의 형식과 값은 그대로입니다. 자세한 것은 [현재 계약](docs/CONTRACTS.md) B·D·E·G와 F1의 0.7.0 절에 있습니다.

## [0.6.0] - 2026-10-08

번호를 붙인 PR은 [#13]의 첫 구현 PR(⓪, 내부 이름)인 [#79]입니다.

### Changed

- kit CLI의 결과 JSON에서 Workspace 빌드 결과의 키가 `report`에서 `workspace`로, run의 빌드 실패 키가 `report_error`에서
  `workspace_error`로 바뀝니다. `status` JSON의 Workspace `index.html` 경로도 `workspace`입니다. 값과 그 경로(`report/…`)는 그대로입니다 ([#79]).
- 내부 이름을 Analytics 이름으로 바꿨습니다(기록 형식 그대로, 예외는 아래): `LabError` → `AnalyticsError`, `Project.lab`·`Project.report` → `state_dir`·`workspace_dir`, `report.py` → `workspace.py`, Workspace 자원 `report.js`·`report.css` → `workspace.js`·`workspace.css`(렌더가 옛 파일을 지움), `window.__LAB_BUILD__` → `window.__ANALYTICS_BUILD__`(`build.js`는 0.6.0 전 kit이 만든 페이지를 위해 옛 전역도 정함), 브라우저 저장 키 `lab-live`·`lab-scroll:` → `analytics-live`·`analytics-scroll:`(옛 값을 한 번 읽고 남김), plotly 템플릿 `lab` → `analytics`, `schedule_report` → `schedule_workspace_render` ([#79]).

예외: run 기록의 `finalize_errors` 글처럼 오류 클래스의 이름을 담는 글에는 새 이름(`AnalyticsError`)이 보입니다([현재 계약](docs/CONTRACTS.md) F1).

## [0.5.0] - 2026-10-07

번호를 붙인 PR은 [#68]입니다. [#12]의 셋째 PR([#76])과 [#49]의 수정([#78])은 그 뒤 번호를 올리지 않고 병합됐습니다.

### Changed

- 기록의 경로가 프로젝트 기준 상대 경로 하나로 정해집니다. 프로젝트 안의 디렉터리 링크·junction 아래 파일, 대소문자나 유니코드
  정규화(NFC·NFD)가 다른 철자로 읽은 파일도 같은 경로로 기록되어 입력·출력·데이터셋·생산자 계보가 이어집니다. 철자는 파일 시스템에
  저장된 이름이고, kit이 관리하는 `runs/`·`.venv/`·`.lab/`·`report/`만 저장된 대소문자와 관계없이 그 이름으로 적습니다
  ([#68], [ADR-0006](docs/decisions/0006-common-record-contract.md) 9절).
- 프로젝트 밖을 가리키는 링크는 경계로 보고 그 아래 파일을 링크의 경로로 기록합니다(`external: false`). run이 새로 만든 밖으로의
  링크 아래 파일은 run 시작 뒤에 바뀐 것만 출력입니다 ([#68]).
- 0.5.0 전 kit의 run이 기록한 옛 경로 — 루트나 링크 대상 아래의 실제 절대 경로, 저장된 것과 다른 철자로 기록된 상대 경로(입력
  `data/derived/AGG.parquet`, 차트 `Scripts/Analysis.py::id`) — 를 지금의 경로로 대응해 읽어 데이터셋·생산자·차트 버전과 잇습니다.
  그렇게만 이어진 것은 추론(`basis: inferred`)으로 표시하고 확정 연결로 세지 않으며, 기록은 고쳐 쓰지 않습니다. 0.5.0 이후 run도
  기록한 글자는 옛 run의 것도 기록 그대로 읽습니다 ([#76], [ADR-0006](docs/decisions/0006-common-record-contract.md) 9절).
- status JSON에 추론을 가리키는 필드가 더해집니다: 생산자 판정의 `inferred_candidates`·`read_as`, 참조 판정의 `inferred_candidates`,
  차트 행의 `inferred_versions`·`inferred_inputs`·`inferred_upstream`, 데이터셋의 `inferred`. `analytics_status`·kit `status`와
  Workspace는 그 자리에 `inferred from an older kit's path`를 적습니다 ([#76]).

### Fixed

- 링크한 `data/` 아래에 저장한 출력이 run에서 빠지던 것, junction인 `data/`의 입력이 생산자와 이어지지 않던 것, `runs/`를 가리키는
  junction 아래 run 자신의 파일이 출력으로 기록되던 것, 대소문자만 다른 데이터셋 파일이 kit의 view 이름을 가져가던 것 ([#68]).
- journal의 마지막 줄이 줄 끝(LF) 없이 끊겨 있으면 다음 이벤트를 그 줄에 이어 써서, 그 이벤트가 깨진 줄 안에 들어가고(ADR-0006의
  복구로만 읽힘) 그다음 이벤트가 같은 seq·id를 다시 받던 것. 줄 끝만 없던 온전한 기록이나 CRLF의 CR만 남은 줄 뒤에 쓰면 그 기록을
  읽지 못하게 되던 것. 이제 LF를 먼저 써서 새 이벤트가 따로 한 줄이 되고, seq는 파싱하거나 복구한 모든 줄의 가장 큰 seq 다음
  값입니다(읽히는 줄이 이미 가진 id의 번호는 건너뜀). 이미 있는 바이트는 고쳐 쓰지 않으며 끊긴 줄은 `damaged`로 보입니다
  ([#78], [ADR-0006](docs/decisions/0006-common-record-contract.md) 6절).

0.5.0 전의 기록은 고쳐 쓰지 않습니다. 그 기록의 옛 경로는 위처럼 지금의 경로로 대응해 읽고 추론으로 표시합니다.

## [0.4.0] - 2026-10-06

번호를 붙인 PR은 [#62]입니다. [#64]와 [#66]은 그 뒤 번호를 올리지 않고 병합됐습니다.

### Changed

- kit이 쓰는 텍스트(기록 JSON·JSONL, 템플릿 사본, inline 스크립트, Workspace·차트 HTML, run 로그의 `print`)가 모든 플랫폼에서 LF입니다.
  Windows에서 CRLF였던 기록이 LF가 되어, 같은 내용이면 기록과 inline 스크립트의 `script.sha256`이 플랫폼마다 같습니다. 0.4.0 전에
  Windows에서 쓴 기록은 CRLF 그대로 읽고 고쳐 쓰지 않습니다 ([#62], [ADR-0007](docs/decisions/0007-line-endings.md)).
- 새 프로젝트에 `.gitattributes`(`* -text`)가 생깁니다. 줄 끝만 바뀐 입력과 코드에는 사유 `line_endings_only`가 붙고, 줄 끝만 바뀐
  CONTEXT 버전은 `CONTEXT.md line endings changed`로 보입니다 ([#62]).
- kit이 보이는 글이 영어입니다: Workspace의 탭(Overview·Visualizations·Timeline·Data·Runs·Context·Evaluation)·배지·버튼·빈 화면·오류와
  status 안내. 사람과 스크립트가 쓴 글은 번역하거나 정규화하지 않고 쓴 그대로 보이며, 데이터셋은 SQL view 이름이 아니라 쓴
  그대로의 이름으로 보입니다 ([#66]).
- 새 프로젝트의 `CONTEXT.md` 템플릿(고정 표식 `<!-- pin -->`)과 `analytics demo`가 영어이고, 새 프로젝트의 uv 프로젝트 이름은
  `analytics-<slug>`입니다. 기존 프로젝트의 파일은 바꾸지 않고 옛 템플릿의 제목과 `<!-- 항상 -->`도 읽습니다 ([#66]).

### Fixed

- 결과에 U+2028·U+2029·U+0085가 든 명령이 끝났는데도(run은 기록됐는데도) 확장에 `kit_failed … without a result`로 보이던 것.
  CLI 결과 줄이 세 문자를 이스케이프하고, 확장은 LF에서만 줄을 나눕니다 ([#64]).

## [0.3.0] - 2026-10-06

번호를 붙인 PR은 [#60]입니다. [#61]은 그 뒤 번호를 올리지 않고 병합됐습니다.

### Changed

- 공개 이름이 `analytics`입니다. 별칭은 없습니다: 사람용 명령 `bin/lab` → `bin/analytics`, 하위 명령 `note`·`report` →
  `record`·`render`, aelix 명령 `/lab` → `/analytics`, 도구 `lab_*` → `analytics_*`(`lab_note` → `analytics_record`), flag
  `--lab-project` → `--analytics-project`, 확장 파일 `extension/aelix_lab.py` → `extension/aelix_analytics.py`, SDK `note`·`chart` →
  `record`·`visualize` ([#60]).
- 환경 변수가 `AELIX_ANALYTICS_*`입니다(`LAB_PROJECT`·`AELIX_LAB_PROJECT` → `AELIX_ANALYTICS_PROJECT`, `AELIX_LAB_KIT` →
  `AELIX_ANALYTICS_RUNTIME_PATH` 등). 옛 이름을 설정해 두면 그것을 읽던 쪽이 새 이름을 알리는 오류로 멈춥니다. 기록의 형식과 저장
  이름(`lab.json`, `.lab/`, `lab.*/1`)은 그대로입니다. 옮기는 방법은 [사용 안내](docs/USER-GUIDE.md#옛-이름에서-옮기기)에 있습니다 ([#60]).
- status와 Workspace가 기록을 한 읽기 모델로 읽어 같은 판정을 보입니다: 읽기 기준(`as_of_seq`·`source_revision`), 마지막 run 대신
  같은 바이트를 출력한 생산자 후보, 읽지 못한 기록과 손상된 줄의 위치, run의 기록 상태(`recording incomplete`) ([#61]).
- status JSON: `datasets[].producer`는 지금 바이트를 출력한 성공 run이 하나일 때만 있습니다. 위치를 주는 필드(`unsupported`·
  `damaged`·`not_listed`·`shared_ids`, `datasets[].producer_candidates` 등)가 더해졌습니다 ([#61]).

### Removed

- status JSON의 `unreadable`(가족·버전별 개수). 위의 위치 필드가 대신합니다 ([#61]).

## [0.2.0] - 2026-10-06

번호를 붙인 PR은 [#58]입니다. [#59]는 그 뒤 병합됐고 보이는 동작을 바꾸지 않았습니다.

### Changed

- kit이 package `aelix_analytics`가 되었습니다. 스크립트의 SDK는 `import aelix_analytics as analytics`이고, `labkit`을 import하는
  스크립트는 안내와 함께 실패합니다(별칭 없음). 체크아웃의 실행 루트가 `<pack>/kit`에서 `<pack>/src`로 바뀌었습니다 ([#58]).
- 설치된 배포본의 package를 `python -m aelix_analytics`로 부르면 거절합니다. 설치 환경에서는 `analytics`를 씁니다 ([#58]).
- 도움말·안내·오류의 SDK 호출 예가 `analytics.read(…)` 형태입니다. 기록의 `via` 값은 그대로입니다 ([#58]).

## [0.1.0] - 2026-09-16

첫 kit은 PR 없이 main에 들어갔습니다([`6dc010b`](https://github.com/handochan/aelix-analytics/commit/6dc010bada0823a60064f233f3b930a666d52682)).
그 뒤 PR 없이 들어간 commit([`fb06e8a`]·[`7b205cd`], 이름을 Aelix Analytics로 바꾼 [`21b6a3c`]까지)과, 번호를 올리지 않고 병합된 아래의
PR도 이 절입니다.

### Added

- 분석 프로젝트: `CONTEXT.md`와 그 버전, 시간순 기록(journal), run 기록(실행한 코드의 바이트, 입력·출력과 sha256, 차트와 그 데이터,
  환경), 프로젝트마다의 uv 환경, 차트에서 코드·데이터로 가는 정적 HTML 리포트. 사람용 `bin/lab`과 aelix 확장(`lab_*` 도구 여섯 개,
  `/lab`).
- 모르는 버전의 기록을 읽지 않고 그 개수와 schema를 status와 리포트에 보입니다. 더 새 버전의 `lab.json`은 `project_too_new`로
  거절합니다. pandas 습관이나 옮겨 간 Polars API로 실패한 run에는 대신 쓸 표현을 `error.hint`로 남깁니다 ([`fb06e8a`]).
- `CONTEXT.md`를 `##` 섹션 단위로 맥락에 넣습니다. `<!-- 항상 -->`을 붙인 섹션과 앞에서부터 예산 안에 드는 섹션은 본문째,
  나머지는 제목과 줄 범위만 넣습니다 ([`7b205cd`]).
- Linux·macOS·Windows를 위한 이식 가능한 경계: 잠금, 기록 교체, 자식 프로세스, run의 제한 시간과 취소 ([#31]).
- 배포본: wheel 하나, 모든 플랫폼의 사람용 `analytics`(Windows에서는 `analytics.exe`), aelix가 entry point로 찾는 설치본 확장 ([#33],
  [ADR-0004](docs/decisions/0004-minimal-distribution-and-entry-points.md)).
- 확장이 모델에 보내는 글에서 생략하거나 자른 곳마다 빠진 양과 다시 읽을 위치를 적습니다 ([#53]).

### Changed

- 이식 가능한 경계와 배포본을 더하며 POSIX에서도 바뀐 동작: 예약 장치명과 플랫폼마다 다르게 읽히는 스크립트 경로의 거절, 리포트의
  `file://` 링크, run 중단의 기록, UTF-8로 고정한 CLI 입출력 등. 항목별로는
  [현재 계약 F1](docs/CONTRACTS.md#f1-이전-구현48b79cc과-달라진-posix-동작)에 있습니다 ([#31], [#33]).

### Fixed

- Windows에서 `taskkill`을 이름이 아니라 시스템 디렉터리의 절대 경로로 실행합니다. 작업 디렉터리의 같은 이름 프로그램을 실행하지
  않습니다 ([#35]).
- Windows에서 이미 끝난 프로세스 때문에 프로세스 트리가 남았다고 잘못 알리던 것 ([#57]).

[Unreleased]: https://github.com/handochan/aelix-analytics/commits/main
[0.4.0]: https://github.com/handochan/aelix-analytics/commit/402c78a42dc9b6a6f660f3a43d4f5c6e2a0fd9a7
[0.3.0]: https://github.com/handochan/aelix-analytics/commit/558efff58868967a38bd38de0920deff989b35fc
[0.2.0]: https://github.com/handochan/aelix-analytics/commit/938d75449b9b2463a91a3bf1b84169ce3618847f
[0.1.0]: https://github.com/handochan/aelix-analytics/commit/6dc010bada0823a60064f233f3b930a666d52682
[`fb06e8a`]: https://github.com/handochan/aelix-analytics/commit/fb06e8ac4555c1769cd17d401a0180247b3dbcb3
[`7b205cd`]: https://github.com/handochan/aelix-analytics/commit/7b205cd16738bc11de1d23e538c9423e7a55ea27
[`21b6a3c`]: https://github.com/handochan/aelix-analytics/commit/21b6a3c5d98e688aa3642662c4eb4b9093a12247
[#12]: https://github.com/handochan/aelix-analytics/issues/12
[#13]: https://github.com/handochan/aelix-analytics/issues/13
[#49]: https://github.com/handochan/aelix-analytics/issues/49
[#31]: https://github.com/handochan/aelix-analytics/pull/31
[#33]: https://github.com/handochan/aelix-analytics/pull/33
[#35]: https://github.com/handochan/aelix-analytics/pull/35
[#53]: https://github.com/handochan/aelix-analytics/pull/53
[#57]: https://github.com/handochan/aelix-analytics/pull/57
[#58]: https://github.com/handochan/aelix-analytics/pull/58
[#59]: https://github.com/handochan/aelix-analytics/pull/59
[#60]: https://github.com/handochan/aelix-analytics/pull/60
[#61]: https://github.com/handochan/aelix-analytics/pull/61
[#62]: https://github.com/handochan/aelix-analytics/pull/62
[#64]: https://github.com/handochan/aelix-analytics/pull/64
[#66]: https://github.com/handochan/aelix-analytics/pull/66
[#68]: https://github.com/handochan/aelix-analytics/pull/68
[#76]: https://github.com/handochan/aelix-analytics/pull/76
[#78]: https://github.com/handochan/aelix-analytics/pull/78
[#79]: https://github.com/handochan/aelix-analytics/pull/79
[#80]: https://github.com/handochan/aelix-analytics/pull/80
[#82]: https://github.com/handochan/aelix-analytics/pull/82
[#84]: https://github.com/handochan/aelix-analytics/pull/84
