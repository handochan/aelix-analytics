# Aelix Analytics 계약 v1

Aelix Analytics가 현재 **약속하는 것과 약속하지 않는 것**의 전부입니다. 코드가 기준이며,
이 문서와 코드가 다르면 코드가 맞고 문서를 고칩니다. 스키마 이름에 버전(`/1`)이 붙습니다.

## A. aelix 확장 표면 — 쓰는 것 전부

| 표면 | 쓰임 |
|---|---|
| `setup(aelix)` | 단일 파일 `extension/aelix_analytics.py`의 팩토리. 설치본에서는 같은 파일이 모듈 `aelix_analytics.extension`이고, aelix가 entry point `aelix.extensions: aelix-analytics = aelix_analytics.extension:setup`과 manifest `aelix_analytics/aelix-plugin.toml`로 찾습니다 |
| `register_flag("analytics-project", type="str")` | 프로젝트 지정 |
| `register_tool` × 6 | `analytics_status`, `analytics_query`, `analytics_import`, `analytics_run`, `analytics_record`, `analytics_init` — 모두 `execution_mode="sequential"`, 스키마는 `pattern` 없는 평범한 JSON Schema, `prompt_snippet`·지침은 줄마다 200자 이하 |
| `register_command("analytics")` | 사람 명령(`/analytics`) |
| `on("before_agent_start")` | `BeforeAgentStartResult(system_prompt=기존 + 맥락 블록)` — 그 요청에만 적용, 누적되지 않음 |
| `on("tool_execution_start" / "tool_execution_end")` | 모든 도구 호출을 `.analytics/telemetry.jsonl`에 기록(이 kit이 쓰는 프로젝트에서만, B "표식 판정과 쓰기". kit 0.8.0 전에는 `.lab/telemetry.jsonl`). bash 명령의 `summary`는 가린 뒤 자름(kit 0.32.1, C5·C22). `tool_execution_end`는 `tool_result`가 오지 않은 호출(다른 확장이 막음, 취소)에 `tool_call`이 남긴 관찰의 시작을 버림 |
| `on("tool_call", error_mode="continue")` | 이 kit이 쓰는 활성 프로젝트에서 bash 호출마다(줄 전체가 kit 명령줄 하나인 것은 빼고) 관찰의 시작: journal의 끝, 명령이 가리킨 스크립트의 바이트, 프로젝트 파일의 상태를 2초 안에 별도 스레드에서 봄. 막지 않음(kit 0.32.1, #171, C22) |
| `on("tool_result", error_mode="continue")` | bash 결과마다 관찰의 끝과 기록(3초 안, C22), 그리고 결과 끝의 글 블록 하나(`ToolResultPatch(content=원래 블록 + 글 블록 하나)`): kit을 거치지 않고 Python을 돌린 결과(C5의 `python_via_bash` 판정)에는 그 실행은 run으로 기록되지 않았고 분석 단계였으면 `analytics_run`(셸에서는 `analytics run scripts/x.py --title "…"`)으로 다시 실행하면 기록된다는 한 줄(한 세션의 첫 번은 길게, 그 뒤는 짧게)에 관찰된 활동의 id(`Observed as eN: …`)나 기록하지 못한 사유를 덧붙임. aelix 0.1.1의 `bash`가 `run_in_background`로 시작만 한 Python에는 다시 실행하라는 말 없이, run이 기록되지 않을 것이고 그 뒤 바뀌는 파일을 kit이 보지 못한다는 한 줄(#221). 그 밖의 명령에는 그 창에 바뀐 파일을 run이나 가져오기가 기록하지 않았을 때만 그 사실과 id(그 명령이 썼다고 말하지 않음). 그 세션의 변경 관찰을 끈 호출에는 그 사실을 한 번. 활성 프로젝트가 없거나 이 kit이 쓰지 않는 프로젝트에서는 아무것도 하지 않음. 막지 않고, 원래 블록·`is_error`·`details`는 그대로(kit 0.32.1, #170·#171) |
| `on("agent_end")` | 분리된 프로세스로 `render --if-changed` 시작(이 kit이 쓰는 프로젝트에서만) |
| `on("user_bash")` | 사람의 `!`·`!!` 명령 가운데 aelix가 그 줄을 돌릴 셸로 읽어 줄 전체가 kit 명령 하나인 것(아래 "aelix 안의 작성 주체")에만 `UserBashResult(operations=…)`: aelix의 로컬 셸(`aelix_coding_agent.tools.bash.create_local_bash_operations`, 환경을 주지 않으면 `aelix_coding_agent.util.shell_env.get_shell_env`)에 그 명령의 환경에만 `AELIX_ANALYTICS_ACTOR=human`을 더한 것. 나머지 명령에는 결과를 돌려주지 않음(kit 0.8.0) |
| aelix 프로세스의 `os.environ` | `setup()`이 `AELIX_ANALYTICS_ACTOR=agent`를 넣고(있던 값을 덮음) `AELIX_ANALYTICS_SESSION`을 지우며, `before_agent_start`가 그 세션의 파일 경로로 바꿈(없으면 지움)(kit 0.8.0). kit 0.32.1부터 `/analytics` 명령도 그 맥락의 세션으로 바꾸고, 세션이 쓰는 프로젝트를 작업 디렉터리가 스스로 찾지 못하면 `AELIX_ANALYTICS_PROJECT`(와 같은 값의 표시 `AELIX_ANALYTICS_PROJECT_FROM_AELIX`)로 넣음(아래 "aelix 안의 작성 주체", #162) |
| `events.emit` / `events.on` | 채널 `aelix-analytics:instance`로 한 runtime에 사본이 하나만 설정되게 확인 |
| `ctx.has_ui`·`ctx.ui.select`·`ctx.ui.notify` | 작업 디렉터리에서 찾은 처음 보는 프로젝트를 묻고, 찾아 활성화한 프로젝트를 알림(아래 "작업 디렉터리에서 찾은 프로젝트", kit 0.32.1). `notify`는 `/analytics init`·`demo`의 진행 알림에도 |
| `ctx.ui.select`·`input`·`editor`·`confirm` | 인자 없는 `/analytics`의 패널(아래 "`/analytics` 패널", kit 0.32.1). `ctx.has_ui`일 때만 |

쓰지 않는 것: manifest의 선언형 기여(`[contributes]`: 명령·도구·hook·MCP·테마 선언), provider·login·API adapter,
메시지 렌더러, descriptor·TUI 위젯, MCP, subprocess hook, `send_message`·`append_entry` 같은 세션 조작.
manifest는 설치본이 aelix에 자기를 밝히는 데만 씁니다: `id = "aelix-analytics"`, 시작할 때 로드(`on_startup_finished`),
사실인 capability 네 개(`shell_exec`·`fs_write`·`fs_read_user`·`net` — aelix가 이 확장에는 아무것도 강제하지 않습니다),
`license = "Apache-2.0"`(배포본의 라이선스, `LICENSE`). 체크아웃의 파일 로드
(`aelix -e`·symlink)는 manifest 없이 로드됩니다.
확장은 aelix 프로세스 안에서 stdlib와 aelix API, 그리고 실행 루트(kit 디렉터리: package `aelix_analytics`를 담은 디렉터리, D)의
`aelix_analytics/core.py`와 그 형제 `aelix_analytics/_platform.py`·`aelix_analytics/relations.py`(기록을 ADR-0006대로 읽는 읽기 모델, E)·
`aelix_analytics/writer.py`(표식 판정과 쓰기 게이트, kit 0.7.0부터. kit 0.8.0부터 새 형식의 공통 writer도), 그리고 `core`가 가져오는 그 밖의
stdlib 전용 형제(자산·checkpoint·publication 관찰, kit 0.32.1부터 관찰된 활동의 `aelix_analytics/observed.py`와 run과 함께 쓰는 파일 상태의
`aelix_analytics/tree_state.py`, C22, `/analytics reports`가 쓰는 Report 저장 `aelix_analytics/report_app.py`, #162)만 import합니다. 그 형제는
`core`가 로드할 때 함께 묶습니다: 로드가 끝나면 합성 package가 없어지므로 함수 안에서 나중에 import하는 형제는 aelix 프로세스에서 찾지 못합니다.
설치본에서는 그 앞에 package `aelix_analytics`와 `aelix_analytics._install`(실행 루트의 위치)이 import됩니다. kit 0.2.0부터 이
package가 kit 전체이지만, 그 `__init__`은 모듈 수준에서 stdlib만 import합니다: SDK 함수의 정의뿐이고 kit 모듈은 함수를 부를 때,
`core`는 `__version__`을 물을 때 import됩니다. 그래서 aelix 프로세스의 `aelix_analytics.*`는 package와 `_install`·`extension`뿐입니다.
호스트에서 SDK 함수를 부를 수는 있지만 run을 기록하는 경로가 아닙니다([ADR-0004](decisions/0004-minimal-distribution-and-entry-points.md) 결정 9).
세 kit 파일은 실행 루트의 package 디렉터리를 `__path__`로 갖는 합성 package의 submodule로 로드됩니다. package 이름에 kit 경로의 해시가 들어가고
로드가 끝나면 `sys.modules` 항목을 지우므로, 호스트 환경에 설치된 `aelix_analytics`(배포본 자신의 package)를 가리거나 두 pack이
캐시를 공유하는 일이 없습니다.
kit은 모듈 이름으로 정합니다: `aelix_analytics.extension`으로 import된 설치본은 `importlib.resources`로 찾은 자기 kit을
쓰고 `AELIX_ANALYTICS_RUNTIME_PATH`를 따르지 않습니다. 파일로 로드된 경우 `AELIX_ANALYTICS_RUNTIME_PATH`가 있으면 그것, 파일 옆에
kit이 있으면(경로로 로드한 설치본) 그것, 아니면 체크아웃의 `src/`입니다(`/analytics where`가 어느 것인지 보여 줍니다).
프로젝트는 `/analytics use` → `--analytics-project` → `AELIX_ANALYTICS_PROJECT` → 작업 디렉터리와 그 조상 가운데 표식(`analytics.json`
또는 `lab.json`)이 있는 가장 가까운 디렉터리(신뢰된 것, 또는 이 세션에 활성화한 것) → 작업 디렉터리 아래에서 찾아 이 세션에 활성화한
프로젝트(kit 0.32.1, 아래 "작업 디렉터리에서 찾은 프로젝트") 순서로 찾습니다(kit 0.7.0 전에는 `lab.json`만). `AELIX_ANALYTICS_PROJECT`는 kit CLI와 사람용 `analytics`도 작업 디렉터리보다 먼저 읽는 한 변수입니다(kit 0.3.0 전에는
CLI의 `LAB_PROJECT`와 확장의 `AELIX_LAB_PROJECT` 둘이었습니다): aelix를 위해 설정해 두면 다른 프로젝트 안에서 부른 명령도 그
프로젝트에 기록합니다.
kit 0.7.0부터 확장은 찾은 프로젝트를 표식으로 판정합니다(B "표식 판정과 쓰기"). 명시한 프로젝트(`/analytics use`, `--analytics-project`,
`AELIX_ANALYTICS_PROJECT`)는 그 디렉터리 자체에 두 표식 가운데 하나가 있어야 하고(표식 없는 전환 목적지이면 kit 0.8.0부터 `migration_incomplete`,
B "프로젝트 찾기"), 두 표식이 다 있으면 모든 도구·명령이 `marker_conflict`입니다.
쓰는 도구와 명령(`analytics_record`·`analytics_import`·`analytics_run`, `/analytics record`·`render`·`reports save`, Workspace가 아직 없을 때의 `open`)은 이
kit이 쓰지 않는 프로젝트에서 aelix 프로세스 안에서 거절합니다: inline 스크립트를 쓰기 전이고 uv를 부르기 전입니다. 읽는 도구
(`analytics_status`·`analytics_query`)와 `/analytics status`·`context`·`use`·`reports list`·`show`는 읽고, 부수 쓰기 — 맥락 동기화, `telemetry.jsonl`, `agent_end`의
Workspace 렌더 — 는 건너뜁니다. `/analytics use`는 읽을 수 있는 프로젝트(두 표식이 아닌 것)를 신뢰 목록(B)에 적습니다: 이 kit이 쓰지 않는
프로젝트여도 그렇고, 목록은 프로젝트 트리 밖에 있습니다. 맥락 블록과 `analytics_status`는 머리의 `read only:` 줄로 거절 이유를 알립니다.
확장이 aelix 프로세스 안에서 쓰는 기록 — `analytics_record`, `/analytics record`·`reports save`(kit 0.32.1), `analytics_init`·`/analytics init`·`/analytics demo`의 프로젝트 생성, 맥락 동기화 — 은 진입점이 정한 작성 출처(`Origin`: 모델 도구
`agent`·`tool`, `/analytics` `human`·`command`, hook `system`·`hook`, `analytics_status` 안의 동기화 `system`·`tool`)로 공통 writer가 씁니다(kit
0.8.0부터, C1). kit 자식 프로세스가 쓰는 기록 — `analytics_run`·`analytics_import`, `/analytics render`, `/analytics demo`의 데이터와 run,
`analytics_init`·`/analytics init`의 첫 렌더, `agent_end`의 렌더(렌더의 맥락 동기화) — 은 확장이 넘기는 `AELIX_ANALYTICS_ACTOR`(선언한 작성 주체:
모델 도구 `agent`, `/analytics` `human`, 분리해 시작한 렌더 `system`)·`AELIX_ANALYTICS_SESSION`과 실행 수단 `AELIX_ANALYTICS_MEANS`(kit 0.8.0부터:
모델 도구와 그것이 예약한 렌더 `tool`, `/analytics`의 명령과 그것이 예약한 렌더 `command`, `agent_end`의 렌더 `hook`)를 받습니다(kit 명령줄의
`Origin`, D). 기록(`analytics.event/2` 줄과 `analytics.run/2`)에는 `actor`·`actor_basis`·`means`와, 있으면 `session`이 남습니다. kit 0.8.0 전의
`lab.event/1` 줄에는 `actor`와 `session`만 남았고 자식의 실행 수단은 늘 `cli`였습니다.
**aelix 안의 작성 주체**(kit 0.8.0, [설계](design/RECORD-WRITER-AND-MIGRATION.md) 4.2절·OQ1, 소유자 결정 Q17-b). 확장은 aelix 프로세스의 환경을
바꿉니다: `setup()`이 `os.environ`에 `AELIX_ANALYTICS_ACTOR=agent`를 넣고 `AELIX_ANALYTICS_SESSION`을 지우며, 프롬프트마다(`before_agent_start`)
그 세션의 파일 경로로 바꿉니다(세션 파일이 없으면 지웁니다). aelix를 띄운 셸에 이 변수들이 있어도 덮습니다: aelix 에이전트가 부른 CLI는
에이전트의 기록입니다. aelix 0.1.1의 bash 도구는 호출마다 이 환경을 복사해 자식에 주므로, 에이전트가 bash 도구로 부른 `analytics`·
`bin/analytics`·`python -m aelix_analytics`는 `agent`·`declared`·`cli`와 그 세션으로 기록합니다(D). `AELIX_ANALYTICS_MEANS`는 넣지 않습니다.
aelix가 띄우는 다른 자식(다른 확장의 `exec`, MCP 서버, 사람의 `!` 명령)도 두 변수를 물려받습니다. 확장 자신의 kit 자식은 허용 목록으로
만든 환경에 작성 주체를 직접 넣으므로 영향이 없습니다.
kit 0.32.1부터(#162) 확장은 세션이 쓰는 프로젝트도 같은 길로 셸에 줍니다: 작업 디렉터리 아래에서 찾아 활성화한 프로젝트(A "작업 디렉터리에서 찾은
프로젝트"), `/analytics use`·`init`·`demo`·`analytics_init`이 정한 프로젝트, `--analytics-project`의 프로젝트를 활성화하거나 프롬프트를 시작할
때 `AELIX_ANALYTICS_PROJECT`에 그 루트를 넣고, 자기가 넣었다는 표시로 같은 값의 `AELIX_ANALYTICS_PROJECT_FROM_AELIX`를 함께 둡니다(내부
프로토콜. 두 값이 다르면 그 뒤에 누가 바꾼 것이므로 사람의 값으로 읽음).
kit의 명령줄은 `AELIX_ANALYTICS_PROJECT`를 작업 디렉터리보다 먼저 읽으므로, 위 폴더에서 켠 aelix의 에이전트가 bash로 부른 `analytics run
scripts/x.py …`(#170의 안내)도 그 프로젝트에 기록합니다. 작업 디렉터리나 그 위의 프로젝트(셸의 명령이 스스로 찾는 것)는 넣지 않고, 사람이
`AELIX_ANALYTICS_PROJECT`를 직접 두었으면 덮지 않습니다(그때 `/analytics use`로 바꾼 프로젝트는 셸에 가지 않음: 한계). 다른 프로젝트로
바꾸면 바꾸고, 활성 프로젝트가 없어지거나 작업 디렉터리의 것이 되면 지우며, 새 세션(`setup()`)도 지웁니다. 확장 자신은 표시가 있는 값을 사람이
정한 프로젝트로 읽지 않습니다(찾은 방법 `via`가 그대로).
같은 환경이 사람의 `!`·`!!` 명령에도 가므로, `user_bash` 처리기는 **줄 전체가 kit 진입점을 부르는 단순 명령 하나일 때만** aelix의 로컬
셸을 `AELIX_ANALYTICS_ACTOR=human`을 더해 돌려주고, 그 명령은 `human`·`declared`·`cli`로 기록합니다(2026-10-09 소유자 결정의 보정,
[#13](https://github.com/handochan/aelix-analytics/issues/13#issuecomment-6072183477)). 줄은 aelix가 그 줄을 돌릴 셸이 읽는 대로 읽습니다.
그 셸은 aelix 자신의 규칙으로 정합니다(aelix 0.1.1의 `tools.bash._resolve_shell`: `$SHELL`, Windows에서는 `$SHELL`이 있는 파일일 때만이고
아니면 PowerShell, 그다음 cmd). 판정이 읽는 셸은 POSIX 셸(sh·bash·zsh·dash·ksh·mksh·ash)과 PowerShell(pwsh·powershell) 둘이고, 그 밖의
셸(cmd·fish·nu·csh 등, 판정이 모르는 셸)에서는 어느 줄에도 결과를 돌려주지 않습니다(그 셸에서 사람이 부른 kit은 `agent`로 기록됩니다).
그 명령의 프로그램이 `analytics`(어느 디렉터리든, `analytics.exe` 포함)이거나, Python(`python`·`python3.12`·`py` 등)이 자기 옵션 다음에
`-m aelix_analytics`(`aelix_analytics.cli` 같은 하위 모듈 포함)나 kit을 import하는 `-c`를 받으면(한 글자 옵션을 묶은 `-Im`·`-Ic`도 `-m`·`-c`)
kit 명령이고, 둘 다 `uv run`과 그 옵션 뒤에 올 수 있습니다. POSIX 셸에서는 그 앞에 `NAME=value`·`env`(와 그 옵션, 뒤의 `NAME=value`)·`exec`·
`command`·`time`·`nohup`이 올 수 있고, PowerShell에서는 줄 맨 앞의 호출 연산자 `&`(`& C:\venv\Scripts\python.exe -m aelix_analytics status`)가
올 수 있습니다. `env`와 `uv run`의 옵션은 판정이 아는 것만 건너뜁니다: 값을 받지 않는 것과 다음 단어(또는 `-uNAME`·`--with=x`처럼 자기
나머지)를 값으로 받는 것(`env`의 `-i`·`-u NAME`·`-C DIR`·`-P`·`-a`, `uv run`은 0.11의 `--help`에 있는 옵션). 배치 파일(`analytics.cmd`·`.bat`)은
kit 진입점으로 보지 않습니다(Windows는 그것을 cmd로 돌리고, cmd는 인자를 자기 규칙으로 다시 읽습니다. kit은 배치 파일을 두지 않습니다).
Windows에서는 확장자 없는 이름(`analytics`·`python`·`py`·`uv`)도 셸이 PATH·PATHEXT에서 배치 파일(버전 관리자의 shim 등)로 찾을 수 있으므로,
어느 셸에서든 줄의 단어(리디렉션 대상 포함) 가운데 하나라도 cmd가 읽는 글자(`&`·`|`·`<`·`>`·`^`·`%`·`!`·`"`·`(`·`)`)를 가지면 받지 않습니다.
그 글자는 따옴표나 이스케이프로만 단어에 들어가므로 보통의 kit 명령에는 없고, `analytics record note 'a & b'`·`'50% done'` 같은 줄은 Windows에서
`agent`로 남습니다(좁힘). 그 명령은 파일이나 디스크립터로의 리디렉션(`> out.txt`·`>> log`·`< in.txt`·`2>&1`·`2>/dev/null`, PowerShell에서는 스트림 하나의 파일로의 출력 `n>`·`n>>`와 병합 `n>&1`만)을 가질 수
있습니다. POSIX 셸로는 셸처럼 따옴표와 역슬래시를 풀어 읽고(줄 끝의 역슬래시와 줄바꿈인 줄 이음은 따옴표 밖과 큰따옴표 안에서 지움), 따옴표
안이나 역슬래시 뒤의 연산자 문자는 단어입니다(`analytics record note 'a; b'`). PowerShell에서는 역슬래시가 이스케이프가 아니라 글자이고 따옴표
안의 같은 따옴표 둘(`''`·`""`)이 하나이므로 그렇게 읽고, POSIX 셸로 읽어도 받는 줄만 받습니다.
그 밖의 줄에는 결과를 돌려주지 않습니다. 다른 연산자나 둘째 명령이 있는 줄 — `;`·`&`·`&&`·`||`·`|`·`|&`, 명령을 나누는 줄바꿈, 서브셸과 묶음
(`( … )`·`{ …; }`), 명령 치환(`$(…)`·백틱), 프로세스 치환(`<(…)`·`>(…)`), here-document·here-string(`<<`·`<<<`)과 `&>`, 셸의 복합 명령
(`if`·`while`·`!` 등) — 과, 프로그램이 kit이 아닌 줄(`grep analytics notes.txt`, `sh -c '…'`, kit을 import하는 스크립트 `python a.py`)입니다.
판정이 열어 두는 줄도 그렇습니다: 작은따옴표 밖의 `$`(셸마다 다르게 펼치는 `$'…'`·`$"…"`·`${…}`·`$[…]`·`$((…))`과 `$HOME`까지), 백틱,
닫히지 않은 따옴표, 줄 끝의 역슬래시, 줄바꿈이 뒤따르는 주석(단어 첫머리의 `#`), 탭·줄바꿈 밖의 제어 문자(캐리지 리턴 포함), `env -S`
(그 문자열을 나눠 첫 단어를 돌리므로 프로그램이 그 문자열의 것), 판정이 모르는 `env`·`uv run` 옵션(다음 단어를 값으로 받을 수 있어 프로그램이
다른 단어일 수 있음), 셸이 단어 여럿으로 펼치는 패턴과 중괄호(따옴표 밖의 `*`·`?`·`[`·`{`·`^`, 단어 가운데의 `#`·`~`: 옵션의 값이 두 단어가
되면 다음 단어가 프로그램이 되어 `env -u {X,touch} analytics`는 `touch`를 돌림. `^`·`#`·`~`는 시작 파일이 켤 수 있는 zsh의 EXTENDED_GLOB의 것이고,
`analytics data import *.csv`처럼 kit 자신의 인자에 있어도 받지 않음). 단어 첫머리의 `#`부터는 주석이라 셸은 그 앞 단어만 돌리므로 판정도 그
앞 단어로 봅니다(`uv run --with #x analytics`는 `uv run --with`이라 받지 않음. 따옴표 안의 `#…` 단어에서도 자르므로 그쪽은 덜 받을 뿐). PowerShell에서는 줄바꿈, 백틱(그 셸의 이스케이프), `'`·`"` 밖에 그 셸이 따옴표로 읽는 글자(‘ ’ “ ” 등), 따옴표 밖의 공백·탭 아닌 공백 글자(그 셸은 나눔), `--%`, `{`·`}`,
`<`(`<#`는 주석을 엶)도 그렇고, 따옴표로 시작하는 첫 단어(`&` 없이는 값이지 명령이 아님)·`NAME=value`·`env`도 받지 않습니다. 프로그램
단어는 글자나 `_`, 점과 글자(`.venv\Scripts\python.exe`), 경로(`.\`·`..\`·`./`·`\`·`/`·`~`)로 시작할 때만 받습니다: `1/…`·`.5…`·`@…`·`[…]`·`+…`·`,…`는
그 셸에서 식이고, PowerShell이 명령으로 돌리는 `-c/analytics`(`./-c/analytics`를 돎)·`!…`도 받지 않습니다. PowerShell이 단어를 POSIX
셸과 달리 나누는 곳도 받지 않습니다(`ab45982`의 점검, pwsh 7.6.5로 확인): 따옴표로 시작한 단어가 닫는 따옴표 뒤에 공백·탭·연산자·줄 끝이
아닌 글자를 가진 것(그 셸은 닫는 따옴표 뒤를 다른 단어로 읽어 `& 'touch'/x/analytics`는 `touch`를 돌리고, `'a'.b`는 식), `-`로 시작하지 않는
단어의 가운데에서 열리는 따옴표(`.'x'`는 `x`를 점 소싱. 그래서 프로그램 단어는 따옴표 하나로 된 단어일 때만 따옴표를 가지며, 그 셸이
`analytics`로 돌리는 `ana'lytics'`도 받지 않음), `-`로 시작하는 단어의 따옴표 밖 `.`(그 셸은 매개변수로 읽어 `-p3.12`를 `-p3`과 `.12`로 넘기므로
`uv run -p3.12 analytics`에서 uv는 `.12`를 돌림. `--`로 시작하거나 `-` 뒤가 숫자인 단어, `:` 뒤는 그대로 넘김), 따옴표 밖의 `,`(배열: 따옴표가
든 배열은 원문을 공백에서 나눠 넘겨 `a, "b c"`가 `a,`·`"b`·`c"`가 됨), 단어 첫머리의 `@`(splatting: `@args`는 단어가 없어짐)와 `]`, 와일드카드
`*`·`?`·`[`(Unix에서 펼침), 단어 가운데의 `>`(`analytics>out`은 그 이름의 명령), 프로그램 앞의 리디렉션(`2>&1 analytics`는 `2>&1`이라는 명령),
`>&` 바로 뒤에 따옴표 없는 1이 오지 않는 병합(`2>& 1`·`2>&'1'`은 그 셸의 파스 오류). `#` 뒤도 읽으므로 그 뒤의 연산자도 셉니다. kit을 부르고 둘째 명령이 없어도 받지 않는 줄이 있습니다: `uv run -m`·`--module aelix_analytics`(kit은
`uv run … python -m aelix_analytics`나 `uv run analytics`로 부름), `sudo analytics …`(sudo는 자기 옵션을 받고 프로그램을 다시 찾음), 끝의 `&`
(`analytics run x &`, 백그라운드 목록이지 단순 명령이 아님), 끝의 `;`(`analytics status;`, 뒤에 아무것도 없어도 연산자로 읽음), PowerShell의 모든 스트림 리디렉션 `*>`·`*>>`·`*>&1`(`analytics status *> log.txt`·`analytics status *>&1`: pwsh 7.6.5의 파서는 리디렉션 하나를 가진 kit 명령 하나로 읽지만, 판정은 `*`를 와일드카드로 먼저 읽어 받지 않음. 확신이 없는 쪽으로 둔 좁힘, `c399fc3`의 점검). 그런 줄은 aelix가 하던 대로(다른 확장의 결과가 있으면 그 결과대로) 돌고, 그 안에서
부른 kit은 프로세스 환경대로 `agent`·`declared`로 기록합니다(`cd proj && analytics status`도 그렇습니다).
한계: 출처 기록이지 인증이 아닙니다(명령이 변수를 지우거나 바꾸면 그대로 기록합니다). aelix 0.1.1은 `user_bash` 처리기들이 돌려준
결과(`UserBashResult`) 가운데 종류와 상관없이 마지막 것 하나만 씁니다: 셸을 바꾸는 결과(`operations`)든 실행을 대신하거나 막는 결과
(`result`)든 그렇습니다(aelix의 `hooks._reducer_user_bash`). 그래서 다른 확장도 결과를 돌려주면 등록 순서에 따라 다릅니다. 그 확장이 뒤면 사람의
kit 명령은 그 확장의 결과대로 처리됩니다(그 셸로 돌아 `agent`로 기록되거나, 막히면 돌지 않음). 이 확장이 뒤면 kit 명령 하나인 줄은 그
확장의 결과 대신 aelix의 로컬 셸로 돕니다: 그 확장이 셸(샌드박스·원격 실행 등)을 돌려줬으면 사용자가 고른 실행 격리를 그 명령에서 비키고,
**`!` 명령을 막거나 대신 실행하는 확장(정책·승인 등)이었으면 그 확장이 막은 kit 명령이 로컬 셸에서 돌아 기록을 씁니다.** 곧 이 처리기는
kit 명령 하나인 줄에 한해, 먼저 등록된 다른 확장의 막음이나 실행기를 덮을 수 있습니다. 다른 명령과 합친 줄과 kit을 부르지 않는 줄은 어느
순서에서도 그 확장의 결과대로입니다(막혔으면 막힌 채). 소유자는 이 처리기를 두고 덮는 범위를 그 kit 명령 하나로 줄이기로 했습니다
(2026-10-09, [#13](https://github.com/handochan/aelix-analytics/issues/13#issuecomment-6072183477); 같은 날 앞선 결정 [6070315072](https://github.com/handochan/aelix-analytics/issues/13#issuecomment-6070315072)의 질문은 kit 호출이 하나라도 있으면 줄 전체를 로컬 셸에서
돌리던 당시의 동작보다 좁게 설명했습니다).
판정은 그 셸의 문법을 위의 범위만큼 흉내 낸 것이며, 그 밖의 것은 받지 않는 쪽으로 둡니다(받지 않은 kit 명령은 `agent`로 기록되는 좁힘).
처음 구현은 줄을 POSIX 셸로만 읽어, bash·zsh의 `$'…'`, PowerShell에서 역슬래시가 글자인 줄(`\;`·`"C:\data\"`), 캐리지 리턴, `env -S`, 판정이
몰랐던 `uv run` 옵션이 둘째 명령을 kit 명령 하나로 보이게 했습니다(③ 보정판 점검에서 실제 aelix로 재현, 막는 확장이 먼저일 때 둘째 명령이 돎).
`ab45982`의 점검은 PowerShell에서 따옴표로 시작한 단어와 그 뒤를 한 단어로 읽어, 한 명령이지만 kit이 아닌 프로그램(`& 'touch'/x/analytics`의
`touch`)을 돌리는 줄을 kit 명령 하나로 보는 것을 찾았습니다(aelix 0.1.0b2의 로컬 셸과 pwsh 7.6.5로 재현). 그 처리에서 같은 종류 — 셸이 펼친
옵션의 값 때문에 프로그램이 바뀌는 POSIX 셸의 패턴·중괄호(`env -u {X,touch} analytics`, bash·zsh·ksh에서 실행해 확인)와 PowerShell의 배열·
splatting·매개변수 나눔 — 도 받지 않게 했습니다.
판정은 프로그램의 이름만 보고 PATH에서 그 이름이 무엇으로 풀리는지는 보지 않습니다(그래서 Windows에서는 위처럼 cmd가 읽는 글자가 든 줄을
받지 않습니다. 맨 이름이 배치 파일로 풀려 cmd가 인자를 다시 읽는 경우는 ③의 PowerShell 점검이 찾았고, Windows 기기가 없어 실행하지
않았습니다). aelix가 줄을 돌릴 셸은 aelix의 내부 함수로 알며, 그것을
부를 수 없으면 결과를 돌려주지 않습니다.
네 경우(셸을 돌려주는 확장의 두 순서, 막는 확장의 두 순서)와 막는 확장이 먼저일 때 다른 명령과 합친 줄과 `$'…'`가 든 줄이 막힌 채인 것을
시험이 aelix 0.1.1의 실제 등록으로 확인합니다(`tests/test_agent_cli.py`). 판정 표는 셸 군마다 있고, 함정 줄(점검이 찾은 줄과 그 변형)을
시험을 돌리는 기기에서 찾은 셸(sh·bash·zsh·dash·ksh·pwsh)로 aelix처럼 실제로 돌려 kit 명령 하나로 판정한 줄이 둘째 명령이나 kit이 아닌 프로그램(`touch`)을 돌리지 않음을 확인합니다
(`tests/test_extension.py`, POSIX 기기). Windows의 PowerShell·cmd 자식으로 돌리는 것은 CI의 Windows aelix 레그(T22)뿐입니다. RPC 모드의 `bash` 명령은 처리기
없이 이 환경을 쓰므로 사람이 불러도 `agent`입니다. aelix 밖의 에이전트 호스트에는 이 처리가 없어서, 그 에이전트가 부르는 CLI는 밝히지 않으면
`human`·`inferred`로 남습니다. 그런 호스트는 에이전트의 셸에 `AELIX_ANALYTICS_ACTOR=agent`를 설정합니다(D).
kit 0.3.0 전의 이름(확장 파일 `extension/aelix_lab.py`, 명령 `/lab`, 도구 `lab_*`, flag `--lab-project`, 환경 변수 `AELIX_LAB_*`)은
등록하지도 읽지도 않습니다. 확장이 읽던 옛 환경 변수(`AELIX_LAB_PROJECT`·`AELIX_LAB_UV`·`AELIX_LAB_TRUST_FILE`, 파일 로드에서는
`AELIX_LAB_KIT`도)가 설정돼 있거나 aelix의 명령줄에 `--lab-project`(`--lab-project=…` 포함)가 있으면, 확장은 로드할 때 새 이름을
알리는 `RuntimeError`로 멈춥니다. aelix는 이를 확장의 로드 오류로 보이고 아무것도 등록하지 않습니다. 별칭이 아닙니다([ADR-0005](decisions/0005-names-first-storage-with-the-new-writer.md)
결정 7). aelix 0.1.1은 등록되지 않은 flag를 말없이 받고 `get_flag`가 그 값을 주지 않으므로, 옛 flag를 무시하면 작업
디렉터리의 프로젝트에 기록되기 때문입니다. 판정은 aelix를 시작한 명령줄(`sys.argv`)이라, 명령줄 없이 aelix를 품은 호스트는
해당하지 않습니다. 확인은 그 명령줄의 토큰을 aelix의 해석 없이 그대로 읽으므로, 다른 옵션의 값이 `--lab-project`나
`--lab-project=…`인 경우(예: `--append-system-prompt --lab-project`)에도 로드가 멈춥니다. 확장은 자기가 읽은 적 없는 옛 이름(kit이
읽던 `LAB_*`)은 보지 않고, 그 이름은 그것을 읽던 쪽이 거절합니다(D). 확장 파일을 경로로 로드할 때 kit을 찾지 못하면 이 확인보다 "kit not found"가 먼저입니다(그때 `AELIX_LAB_KIT`가
있으면 읽지 않는다고 덧붙입니다).
**작업 디렉터리에서 찾은 프로젝트**(kit 0.32.1, [#169](https://github.com/handochan/aelix-analytics/issues/169), 2026-11-09 소유자 결정).
확장은 세션마다 한 번, 첫 프롬프트(`before_agent_start`)나 그 전의 첫 `/analytics` 명령(`use`·`init`·`demo`·`help` 말고)에서 프로젝트를
찾아 활성화합니다(`activate_found_project`). 세션 시작(`session_start`)이 아닌 것은 aelix 0.1.1이 TUI에 UI를 붙이기 전에 세션을 시작해 그때는
물을 수 없기 때문입니다. 이름으로 정한 프로젝트(`/analytics use`·`--analytics-project`·`AELIX_ANALYTICS_PROJECT`)가 있으면 찾지 않습니다.
작업 디렉터리와 그 조상에서 찾은 프로젝트가 먼저입니다: 신뢰된 것은 전처럼 묻지 않고 쓰고, 읽을 수 없는 것(두 표식, 커밋하지 않은 전환의
목적지)은 전처럼 거절하며, 신뢰 목록에 없는 것은 아래처럼 설정과 사람이 정합니다(전에는 늘 `project_untrusted`). 그런 프로젝트가 없으면 작업
디렉터리 **아래**를 찾습니다(`core.find_projects_below`): 깊이 3까지(작업 디렉터리의 자식이 1), 너비 우선·이름 순으로, 숨김 디렉터리(`.`으로
시작: `.git`·`.venv`·`.analytics` 등)·`node_modules`·`__pycache__`·링크(심볼릭 링크·junction)·홈 디렉터리·찾은 디렉터리 안으로는 들어가지
않습니다(그래서 `/Users`·`C:\Users`에서 켜도 홈의 Desktop·Documents 등을 읽지 않음). 표식이나 전환 기록이 있는 디렉터리를 찾는 것은
`find_project`와 같습니다. 디렉터리를 2,000개 읽었거나 0.5초가 지나면 그때까지 찾은 것으로 멈춥니다. 시간은 디렉터리 사이와 한 디렉터리의
항목마다 봅니다. 읽지 못하는 디렉터리는 건너뛰고, 홈 디렉터리 자체와 파일 시스템의 루트에서는 찾지 않습니다(프로젝트 밖의 것이 많고, macOS는
Documents 같은 폴더를 읽을 때 사람에게 권한을 물을 수 있음). 파일 시스템이 한 번의 읽기에 답하지 않는 경우(멈춘 네트워크 마운트, 권한
질문)는 찾기 안에서 끊지 못하므로, 확장은 찾기와 후보의 판정을 aelix의 event loop 밖(작업 스레드)에서 하고 1초(`FIND_SECONDS`)만 기다립니다.
그 뒤에는 찾은 것 없이 프롬프트를 이어 가고, 남은 스레드는 스스로 끝납니다. 찾은 디렉터리 가운데 `/analytics use`처럼 읽을 수 있는 것만
후보입니다.
- 신뢰된 후보가 하나면(처음 보는 후보가 함께 있어도) 묻지 않고 활성화하고, UI가 있으면 알립니다(`notify`).
- 신뢰된 후보가 여럿이거나 처음 보는 후보만 있으면 사용자 설정(B "사용자 설정"의 `unknown_projects`)과 사람이 정합니다.
  - `ask`(기본): aelix의 대화형 UI(`ctx.has_ui`)가 있고 작업 디렉터리가 설정의 `not_asked_in`에 없을 때 `ctx.ui.select`로 묻습니다. 선택지는
    처음에 선택된 `Not now`(실수로 누른 Enter가 아무것도 신뢰하지 않도록), 후보마다 `Use <전체 경로> (trusted)` 또는 `(adds it to the trust
    list)`, `Don't ask in this folder`입니다. 질문과 알림의 경로는 제어 문자(ESC·C1 등)·서식 문자(U+202E 같은 양방향 제어)·줄 구분자를 `?`로
    보이고(aelix가 선택지를 prompt_toolkit의 `ANSI()`로 그리므로), 그렇게 같아 보이는 두 경로는 뒤의 것에 ` [n]`을 붙여 두 선택지로 둡니다. 질문 글은 프로젝트를 쓰면 그 CONTEXT.md가 모델의 프롬프트에 들어가고 `analytics_run`이 그
    프로젝트의 스크립트를 그 프로젝트의 Python 환경으로 실행한다는 것, 믿는 프로젝트만 쓰라는 것을 말합니다. `Use`는 처음 보는 후보를 신뢰
    목록에 더하고(쓰지 못해도 이 세션에는 씀) 활성화하고, `Not now`와 닫은 질문은 이 세션에 활성화하지 않으며(다음 세션에 다시 물음),
    `Don't ask in this folder`는 작업 디렉터리를 `not_asked_in`에 더합니다(그 디렉터리만, 아래 디렉터리는 아님). 물을 수 없는 실행(`-p`·
    `--mode json`·RPC, UI가 없는 맥락)은 처음 보는 후보와 여러 후보를 활성화하지 않습니다: 아래에서 찾은 후보는 도구와 명령의 `no_project`
    글(`Found below the working directory and not activated: …`)에 경로로 남고 hint가 사람의 `/analytics use DIR`을 알리며, 작업 디렉터리나
    그 위의 신뢰되지 않은 프로젝트는 전처럼 `project_untrusted`입니다. stderr에는 쓰지 않습니다.
  - `always`: 신뢰된 후보 없이 처음 보는 후보가 하나면 묻지 않고 그 세션에 활성화합니다(신뢰 목록에는 더하지 않음). 사람이 자기 설정으로
    고른 것이므로 물을 수 없는 실행에서도 그렇습니다. 후보가 여럿이면 `ask`처럼 묻고, 물을 수 없으면 활성화하지
    않습니다.
  - `never`: 처음 보는 후보는 묻지도 활성화하지도 않습니다(`no_project`·`project_untrusted`는 `ask`의 물을 수 없는 실행과 같음).
- 활성화는 그 세션 동안입니다(다시 설정한 세션은 다시 찾음). 작업 디렉터리 아래에서 찾은 프로젝트의 `via`는 `below the working directory`,
  작업 디렉터리와 그 조상의 것은 전처럼 `working directory`입니다. `/analytics where`는 설정 파일과 `unknown_projects`의 값, 파일을 쓰지 않으면
  그 이유도 보입니다.
- aelix는 확장에 권한 모드(default·yolo 등)를 알려 주지 않으므로 확장은 그것을 보지 않습니다. 묻지 않고 쓰려는 사람은 `always`를 고릅니다.
  실제 TUI에서 질문이 보이는 모습은 사람 검증으로 남겼습니다(시험은 가짜 UI와 aelix의 실제 hook 맥락). 깊이와 한도 밖의 프로젝트는
  `/analytics use DIR`로 정합니다.
**`/analytics` 패널**(kit 0.32.1, [#162](https://github.com/handochan/aelix-analytics/issues/162), 2026-11-09 소유자 결정). 인자 없는
`/analytics`는 aelix의 대화형 화면(`ctx.has_ui`)에서 패널을 엽니다(aelix-memory의 `/memory`와 같은 방식). 화면이 없는 실행(`-p`·json·rpc,
맥락 없이 부른 명령)의 인자 없는 `/analytics`와 `/analytics status`는 전과 같은 상태 텍스트입니다. 패널을 열기 전에 다른 명령처럼 프로젝트를
찾습니다(위 "작업 디렉터리에서 찾은 프로젝트"의 질문이 먼저). 패널은 `/analytics` 명령을 고르는 화면이고 따로 구현한 기능이 아닙니다:
동작마다 사람이 칠 수 있는 명령줄을 같은 명령 처리(`analytics_command`, 같은 명령 맥락)로 돌리고 그 명령의 답을 보이므로, 같은 명령과
같은 기록(`human`·`command`)·결과를 냅니다. 패널이 직접 읽는 것은 메뉴를 그리는 데 쓰는 것뿐입니다: 활성 프로젝트와 `core.status`의 개수,
고를 목록(`reports list`·`build --list`·`assets list`의 답), 사용자 설정(B), 자산 제안 모드. 쓰는 aelix API는 `ctx.ui`의 `select`·`input`·
`editor`·`confirm`뿐입니다(import를 더하지 않음). 긴 답은 64칸·8줄씩 쪽으로 넘깁니다: aelix 0.1.1의 대화는 터미널 높이에서 5줄을 뺀 만큼까지
쓰므로 24줄 터미널에도 들어가게 했습니다(실제 TUI에서는 사람이 확인). 대화의 제목·확인 글에는 제어·서식 문자(색, 커서 이동, 방향 바꿈)가
가지 않습니다: 사람이 입력한 폴더 이름이나 기록의 글에 있어도 빼고 보입니다. 긴 경로의 선택지는 앞을 줄여 끝의 폴더 이름을 남깁니다.
label은 영어입니다([용어](TERMINOLOGY-AND-LANGUAGE.md)).
- 첫 화면의 제목은 프로젝트의 제목·경로·찾은 방법과 dataset·run·chart·열린 질문과 할 일의 수이고, 쓰지 않는 프로젝트는 `read only:` 줄을
  더합니다. 항목은 순서대로 Status(`status`), Open the Workspace in the browser(`open`), Rebuild the Workspace(`render`), Reports(`reports
  list`·`show`·`save`), Record a note, finding, decision …(`record --literal KIND TEXT`, 글만으로 쓰는 note·finding·decision·assumption·question·todo·
  workflow_feedback, 편집기에서. 편집기의 글은 따옴표나 `--refs-json` 같은 낱말이 있어도 그대로 기록), Share: build and publish(`build --preview`·`build`·`build --list`·`publish --build ID --to FOLDER`·
  `build --zip-of ID --zip PATH`·`publish --list`), Analysis assets(`assets list`·`show`·`review`·`register`), Settings, Switch or create a
  project(`use DIR`·`init DIR [title]`), Where, context and command help(`where`·`context`·`help`), Close입니다. `lab.json` 프로젝트는
  Status 다음에 kit의 전환 안내(`migration_hint`)를 보이는 항목이 있고, 전환 자체는 전처럼 사람이 터미널에서 합니다(아래 B "프로젝트 전환").
  활성 프로젝트가 없으면 Use a project…, Create a new project…, Settings, Where…, Close입니다. Use a project…는 작업 디렉터리 아래에서 찾고
  활성화하지 않은 프로젝트(지금 쓰는 것은 빼고)를 먼저 보이고, `use`나 `init`이 돈 뒤에는 바로 첫 화면으로 돌아가 그 프로젝트를 보입니다.
- 확인(`ctx.ui.confirm`)을 거치는 동작: 게시(밖으로 나감), 프로젝트를 신뢰 목록에 더하는 `use`(그 CONTEXT.md가 프롬프트에 들고
  `analytics_run`이 그 코드를 실행한다는 글과 함께), 처음 보는 프로젝트를 묻지 않고 쓰는 설정 `always`, 자산 등록(프로젝트의 `.aelix/skills/`나
  `lib/`로 복사). 거절하면 명령을 돌리지 않습니다. 비공개 빌드(Build a publication privately)는 고르면 바로 돕니다: 프로젝트 안의
  `.analytics/publications/`에만 쓰고 밖으로 나가지 않습니다. zip·Report 저장·기록은 입력 대화가 곧 확인입니다(비우거나 닫으면 돌리지 않음).
- Settings는 사용자 설정(B)의 `unknown_projects`와 `not_asked_in`(목록의 폴더에서 다시 묻기, aelix를 켠 폴더에서 묻지 않기), 활성 프로젝트의
  자산 제안 모드(`assets mode on_demand|always_on --scope project|session`)를 바꿉니다.
- Create a new project…는 경로에 공백이 있으면 돌리지 않습니다: `/analytics init DIR [title]`이 첫 공백에서 DIR을 끝내기 때문입니다.

패널이 쓰는 텍스트 명령 가운데 둘은 kit 0.32.1에 새로 생겼고, 둘 다 사람의 명령입니다(모델 도구가 아님).
- `/analytics settings [unknown_projects ask|always|never | not_asked_in add|remove DIR]`: 사용자 설정을 보이고, 주면 하나를 바꾼 뒤
  보입니다(`core.set_unknown_projects`·`stop_asking_in`·`ask_again_in`). 상대 DIR은 aelix의 작업 디렉터리에서 읽습니다. 바꾼 값은 다음 찾기
  (세션마다 한 번)부터 적용됩니다. 이 명령은 `help`처럼 프로젝트를 찾지 않습니다(찾기의 질문을 바꾸는 명령이 그 질문을 띄우지 않도록).
- `/analytics reports list [--limit N --offset N] | show ID@REV [--limit N --offset N] | save ID --files DIR --entry FILE --title TITLE
  --previous none|REV`: kit의 `analytics reports`와 같은 Report 저장(`core.reports`·`core.save_report`, C16)을 aelix 프로세스
  안에서 부르고 그 JSON으로 답합니다. `--files`의 상대 경로는 프로젝트 루트에서 읽습니다(확장이 프로젝트에서 돌리는 kit 명령, run 안의
  `analytics.save_report`와 같음). 저장의 작성 출처는 `human`·`command`이고, `record`처럼 Workspace 다시 빌드를 분리해 예약합니다(그래서 답에
  `workspace`가 없음). kit의 `analytics reports`에 있고 이 명령에 없는 것 — `save`의 `--based-on`·`--metadata`·`--request-id`, `show`의
  `--file`·`--file-offset`·`--file-limit`, `list`·`show`의 `--verify-files`, 그리고 `update`·`clean` — 은 셸의 `analytics reports`로 합니다
  (주면 `bad_query`).
- `/analytics record --literal KIND TEXT`: TEXT를 옵션으로 읽지 않고 그대로 기록합니다(패널의 편집기가 씀). `--literal` 없이는 전처럼,
  따옴표로 시작한 첫 낱말 뒤의 `--details-json`·`--refs-json`을 옵션으로 읽습니다. 전에 `--literal`은 kind로 읽혀 `bad_kind`였습니다.

`/analytics`의 명령은 그 맥락의 세션을 작성 출처에 넣습니다(kit 0.32.1, #162): 세션의 첫 프롬프트 전에 패널이나 텍스트 명령으로 쓴 기록·Report와
시작한 렌더도 그 세션입니다(전에는 `status`·`assets`만 맥락의 세션을 넣고, 다른 명령은 첫 프롬프트가 넣은 세션을 썼으므로 그 전에는 세션이 없었습니다). `reports`·`build`·
`publish`·`assets`·`settings`는 인자를 셸처럼 나누므로 공백이나 역슬래시(Windows 경로)가 있는 경로는 따옴표로 묶습니다(`--to 'C:\shared\q3 out'`).

에이전트와 사람의 나눔(같은 소유자 결정): `analytics_run`의 지침 한 줄이 그 밖의 kit 동작은 bash의 `analytics COMMAND`(체크아웃에서는
`bin/analytics`, `--help`)로 하고 게시·신뢰·자산 제안 모드와 등록·전환은 사용자에게 맡기라고 알립니다. 지침이므로 bash의 `analytics publish`를 막지는 않습니다. 사용자
설정을 바꾸는 함수는 모델 도구에서 닿지 않습니다(`/analytics settings`와 패널만). 실제 TUI에서 패널이 보이는 모습은 사람 검증으로 남겼습니다
(시험은 가짜 UI와 aelix 0.1.1의 로더·명령 맥락).
aelix는 세션을 만들 때마다(시작, `/new`, `/resume`, `/fork`, `/reload`) 확장을 다시 설정합니다. 파일 로드는 그때마다 새
모듈이지만 설치본의 모듈은 프로세스에 한 번 import되므로, `setup()`이 활성 프로젝트·세션 같은 상태를 매번 처음부터
시작합니다(체크아웃 경로와 같은 결과). 그래서 설치본을 업그레이드하면 aelix를 다시 시작해야 새 코드가 로드됩니다.
한 aelix runtime에는 이 확장의 사본 하나만 설정됩니다. 먼저 설정된 사본이 등록을 마친 뒤 runtime의 event bus
(`aelix.events`, 채널 `aelix-analytics:instance`)에서 응답하고, 뒤의 사본은 아무것도 등록하지 않고 stderr에 알립니다.
이 확인이 없는 이전 버전의 사본은 응답하지 않으므로 감지되지 않습니다(G).
분석 라이브러리는 전부 프로젝트 uv 환경의 자식 프로세스에서 돕니다.
도구와 명령의 응답은 kit이 기록에서 다시 만드는 페이지를 Workspace라 부르고, 저장한 문서인 Report(C16)와 구별합니다(kit 0.32.1, #166):
`analytics_run`의 끝 줄 `journal: e7 · workspace: <run 페이지>`와 Workspace 빌드가 실패했을 때의 `Workspace build failed: …`,
`analytics_init`의 `workspace: <index.html>`, `analytics_status`·`/analytics`·kit `status` 글의 머리 줄 `workspace: <index.html>`과 읽지 못하는
기록의 줄 `unsupported: … are in no list here and not in the Workspace — …`, `/analytics render`의 `Workspace rebuilt: <index.html>`,
`/analytics init`·`demo`의 `created <root> (active). Workspace: <index.html> — …`, `/analytics` 도움말의 `rebuild the Workspace`, 실패한 run의
차트 경고 `… stay out of the Workspace gallery`입니다. #166 전에는 모두 report였습니다(`report:`·`report build failed:`·`not in the report`·
`report rebuilt:`·`Report:`·`rebuild the report`·`report gallery`). 같은 0.32.1 번호라도 #166 전의 코드는 옛 표기를 내므로 commit이나 run의
`env.kit_sha256`으로 구별합니다. 차트 경고는 run 기록의 `warnings`에도 남아, 그 전의 run 기록은 옛 글 그대로입니다. 저장 형식과 결과 JSON의
키(`workspace`·`workspace_error`, D)는 그대로이고, 저장소 도구 `tools/usage_report.py`는 run 응답의 옛 줄과 새 줄을 모두 읽습니다.

### A1. 모델에 가는 텍스트의 생략과 다시 읽을 위치

맥락 블록과 도구 응답은 길이 때문에 일부를 빼거나 자릅니다. 그 자리에는 무엇이 얼마나 빠졌는지와 다시 읽을 위치를 적습니다.
위치는 정본 파일(`CONTEXT.md`의 줄 범위, `journal.jsonl`, `runs/<id>/run.json`·`stdout.txt`·`stderr.txt`,
`data/imported/<name>.meta.json`(kit 0.8.0 전과 `lab.json` 프로젝트는 `data/raw/`))이나 기존 도구 호출이고, 저장되지 않는 것은 그렇다고 적습니다. 맥락 블록에서 뺀 것은
`Omitted from current context`, 잘린 응답은 `truncated`/`Truncated`로 적습니다([용어](TERMINOLOGY-AND-LANGUAGE.md) 6절).

| 텍스트 | 빼거나 자르는 것 | 적는 것 |
|---|---|---|
| 맥락 블록의 CONTEXT.md 섹션 | 고정하지 않았고 4,000자 예산에 들지 않는 섹션 | 섹션마다 이름과 `read offset N limit M`. 파일 경로는 목록의 머리 줄에 한 번 |
| 맥락 블록의 머리말(첫 `## ` 위) | 4,000자 뒤 | 뺀 글자 수와 `read <CONTEXT.md> offset 1 limit <첫 제목 앞의 줄 수>` |
| 맥락 블록의 핵심 정보·열린 항목 | 최근 12개 밖의 항목, 300자 뒤의 글 | 목록마다 한 줄: 뺀 항목 수(최근 12 / 전체), 300자에서 잘린 항목이 있다는 사실, `read <journal.jsonl>`(id로 찾음) |
| `analytics_status` | 최근 run 8개, 차트·열린 항목·핵심 정보 16개, 최근 기록 10개 밖 | 목록마다 뺀 개수와 journal(run은 `runs/<id>/run.json`도). journal 경로는 `journal:` 줄에 한 번. 핵심 정보는 전체 수를 세지 않고 "최근 16개만, 더 있으면 journal"로 적습니다. 한 줄로 줄인 글 — 항목 글(열린 항목·핵심 정보 160자, 최근 기록 120자), 목표(160자), run·차트 제목(80·70자), 오류 요약(100자) — 은 `…`로 끝날 뿐 따로 적지 않습니다. 전문은 journal(id로 찾음), `CONTEXT.md`, `runs/<id>/run.json`에 있습니다 |
| `analytics_status`의 기록·관계 줄(E) | 머리의 `unsupported:`·`damaged:`·`ids on several lines:` 줄에서 위치 5개(`ids on several lines:`는 id마다 줄 2개까지, 모두 5개), 데이터셋의 생산자 후보와 그 경로를 쓴 run, 그 가운데 옛 kit의 경로로만 이은 run(E, `inferred from an older kit's path: …`)에서 3개, 핵심 정보의 `refs:` 요약에서 이름을 적는 상태마다 대상 3개 밖. `refs:` 요약은 살펴볼 상태(`missing`·`ambiguous`·`content_changed`·`unsupported`)의 참조가 있는 항목에만 붙습니다 | 뺀 개수와 위치: kit의 `status` 명령이 내는 JSON(위치는 `unsupported`·`damaged`·`shared_ids`, 후보와 그 경로를 쓴 run은 데이터셋의 `producer_candidates`·`written_by`, 옛 kit의 경로로만 이은 run은 `inferred`, 요약을 붙이지 않은 항목의 참조 수는 `references`에 모두 있음), 참조 대상은 journal의 그 항목 `refs`. 요약을 붙인 항목의 상태별 참조 수와 확정 연결 수는 줄이지 않습니다. 대상과 공유 id는 한 줄 80자로 줄여 `…`로 끝납니다. 이 줄들은 9,000자 예산에 듭니다 |
| `analytics_status`가 9,000자를 넘을 때 | 상한이 없는 목록 — 맥락에서 뺀 섹션 이름, view 이름, 데이터셋, 차트별 STALE 입력 — 을 줄이는 효과가 큰 것부터, 들어가는 가장 많은 개수(적어도 20·40·20·5개)로 | 뺀 개수와 위치(`CONTEXT.md`, `runs/<id>/run.json`, view 이름을 모두 보는 순서 있는 `analytics_query` 호출: `ORDER BY table_name LIMIT 50 OFFSET 0`, 이어서 `OFFSET 50, 100, …`을 50행보다 적게 올 때까지). 그래도 넘으면 줄 끝에서 자르고, 마지막 줄에 보이지 않는 절과 항목 수, journal 경로. 9,000자는 위 행의 개수·위치 줄(`journal:` 줄 포함)과 머리말이 4,000자를 넘는다는 줄을 빼고 셉니다. 그래서 그 줄들을 더해 9,000자를 넘는 것만으로는 목록을 줄이지 않고, 응답은 그 줄들만큼 9,000자보다 길 수 있습니다 |
| `analytics_run` | 입력·출력·경고 10개, 차트 12개, 출력 열 12개 밖, stdout·stderr의 꼬리 | `read <runs/<id>/run.json>`(모두 있음), `+N more columns`, 목록 밖 차트 수와 run.json, 로그는 `truncated: the last N characters`와 로그 파일. 로그가 잘렸는지는 로그 파일이 kit의 꼬리(4,000 bytes)보다 큰지로 정하고, 그때만 꼬리 앞에 kit이 붙인 `…`를 뗍니다(로그가 스스로 `…`로 시작하면 그대로). ok인 run의 1,500자 이상 stderr를 보이지 않을 때도 그 사실과 파일 |
| `analytics_query` | 14,000자에 들지 않는 행(행 단위: 줄바꿈이 든 값의 행도 한 행) | 첫 줄 `N row(s) shown of M fetched`, 마지막 줄에 뺀 행 수와 결과가 저장되지 않으니 `LIMIT/OFFSET`으로 나눠 읽으라는 안내. 셀(48자)에 맞게 잘린 값은 셀에 들어가는 48자씩 읽는 방법: `substr(<column>, <start>, 48)`, `<start>` = 1, 49, 97, … |
| `analytics_run`·`analytics_import`·`analytics_query`의 14,000자 절단 | 들어가는 마지막 줄 끝에서 자름. 그 줄 끝이 남은 길이의 절반보다 앞이면(그만큼 긴 한 줄) 그 줄 안에서 길이에 맞춰 자름 | 뺀 글자 수와 run 페이지·run.json / 데이터셋 페이지·meta.json(전체 schema) / 결과가 저장되지 않음 |
| `analytics_record`, `/analytics record` | 없음(kit 0.8.0부터). 본문이 UTF-8로 32 KiB를 넘거나 줄이 50 KiB 미만이 아니면 아무것도 쓰지 않고 `text_too_long`(C1). kit 0.8.0 전에는 4,000자 뒤를 잘라 기록했습니다 | 거절의 본문 바이트 수와 두 상한(`details`), 긴 글은 파일로 두고 그것을 가리키는 짧은 글을 기록하라는 hint |
| 오류 응답 | `details`의 2,000자 뒤, `kit_failed`가 담는 stderr 1,500자 앞 | 뺀 글자 수, `the last 1,500 characters` |

줄 번호는 aelix read 도구가 세는 방식과 같습니다: 파일을 UTF-8로 읽어 `\n`으로만 나누고 1부터 세며, 앞의 빈 줄도 셉니다.
CRLF의 `\r`은 제목을 찾고 이름을 붙일 때만 떼고, 블록에 넣는 텍스트와 섹션 선택에 쓰는 섹션 길이는 줄 끝을 `\n`으로 바꾼
텍스트로 셉니다(CRLF 파일도 LF 파일과 같은 섹션이 들어감). 마지막 섹션은 파일 끝의 빈 줄을 빼고 셉니다. 단독 CR·U+2028·FF
같은 문자는 줄을 나누지 않으므로, 단독 CR로만 줄을 나눈 CONTEXT.md는 한 줄이고 전부 머리말입니다(앞 4,000자와
`offset 1 limit 1`). 이때 `analytics_status`는 줄 끝이 단독 CR이라 한 줄이라고 적고 LF나 CRLF로 저장하라고 안내합니다.

한계: 위치는 경로·줄 범위·도구 호출이고 텍스트를 만든 시점을 고정하지 않습니다. 텍스트를 만든 뒤 CONTEXT.md가 바뀌면 줄 범위가
맞지 않을 수 있고, journal과 run 기록은 그 뒤에 더해진 것도 함께 보여 줍니다. 위 생략 위치 문자열 자체는 cursor를 담지 않습니다.
kit 0.11.0의 같은 기준에 묶인 cursor·다음 페이지·부분 조회는 [A2](#a2-제한된-맥락기록근거-조회-kit-0110)를 따릅니다.
50 KiB를 넘는 한 줄은 aelix read 도구가 읽지 않습니다. 블록의 생략 섹션 목록과 오류 hint는 길이 상한이 없습니다(#15).

### A2. 제한된 맥락·기록·근거 조회 (kit 0.11.0)

`analytics_status`의 인자 없는 현황은 그대로이고 도구는 6개입니다. `part=records|relations|context`를 주면
`core.retrieve`와 같은 부분 조회를 합니다. SDK는 `analytics.status(part=..., ...)`, 사람 CLI는
`analytics status --part records --query '반품률 야간 배송'`처럼 같은 기능을 씁니다. 부분 조회는 맥락을 자동 동기화하거나
새 journal 기록을 남기지 않습니다. 검색 캐시의 부수 쓰기도 먼저 표식 gate를 통과합니다.

- `records`: 읽을 수 있는 journal의 ID·전체 JSON 필드에 대해 NFC/casefold 리터럴 단어를 AND 검색합니다. `kind`(관찰된 활동은
  `kind=observed_activity`, C22)·재생한
  `state`·포함하는 기록 시각 `since`/`until`(UTC offset이 있는 ISO timestamp)로 좁힙니다.
  기간 필터는 offset이 있는 읽을 수 있는 기록 시각만 비교하며, 그 범위는 `time_filter_scope`로 밝힙니다. 시각 미확인 기록은 ID·기간 없는 조회로 읽습니다. 어휘·현재 상태·근거 존재가 순위를 정하고, 동점에서는 가장
  오래된 것과 최신 것을 번갈아 보여 줍니다. 의미 검색은 없습니다. 요약(240자)의 생략은 `summary_omitted`·`text_chars`로
  밝힙니다. 모든 일치 결과는 페이지에 남고, 안 나온 사실을 없었다고 단정하지 않습니다.
- `records` + `id`: 선택한 기록의 `{field, value}`를 순서대로 돌려줍니다. `eN`·중복 ID의 `journal:<line>`·
  `run:<run_id>`·`report:<report_id>/<revision_id>`를 받습니다. 필드 값은 문자열·JSON까지 통째로 반환하며 자르지 않습니다.
  그래서 큰 한 필드가 한 페이지 목표 크기를 넘을 수 있습니다. 알 수 없거나 읽지 못한 ID는 `record_not_found`, 중복 ID는
  `ambiguous_id`와 줄 후보입니다. run·Report 검색은 관련 journal의 완료 기록으로 찾고 그 버전 ID로 읽습니다.
  기록에 문자열 `text`가 있으면 모든 페이지가(`updating` 응답 제외: 그때는 항목도 비어 있음) 그 글자 수 `text_chars`를 줍니다(kit 0.32.1, #156): Unicode 코드 포인트(Python의 `len`)이고,
  검색 결과의 `text_chars`와 같은 단위이며 `journal.jsonl`의 UTF-8 바이트 수가 아닙니다. 기록 형식이 쓴 쪽의 규칙을 말해 주면
  `text_truncated`도 줍니다. `text_truncated`는 불리언인 `context_truncated`(status)·`truncated`(query)와 달리 객체 `{state, rule}`(상태와 그 규칙의 글)입니다: `state`가 `no`여도 참·거짓으로 판정하면 참이므로 `state`를 읽습니다. `analytics.event/2`는 `no`입니다: 공통 writer는 받은 글을 통째로 남기고,
  UTF-8로 32 KiB를 넘는 글은 자르지 않고 거절합니다(C1). kit이 만든 본문(`project`·`import`·`run` 기록)이 다른 곳에 통째로 남는 필드를 줄여 인용한 것 — 4,000자 뒤를 `…`로 줄인 제목·설명(C1의
  `writer.excerpt`), run 오류의 300자 요약(전체는 `run.json`의 `error.message`) — 도 writer가 자른 것이 아니라 `no`이고, `rule`이 그렇게 말합니다. `lab.event/1`은 4,000자 미만이면 `no`, 꼭 4,000자이면 `possibly`입니다:
  kit 0.8.0 전의 writer가 4,000자 뒤를 버렸고, 그보다 길었는지는 기록에 없습니다. 4,000자보다 긴 `lab.event/1` 글(그 writer가 쓰지
  않은 글)에는 `text_truncated`가 없습니다. run·Report처럼 `text`가 없는 기록에는 둘 다 없습니다. 글자 수는 32 KiB 쓰기 상한에 얼마나
  가까운지를 말하지 않습니다(그 상한은 바이트입니다).
- run을 가리키는 ID — `run:<run_id>`, 관계의 run ID, 출처 경로의 `<run_id>/<visualization_id>` — 는 줄여 쓴 run ID(C1, kit 0.32.1, #158)도
  받습니다. 그 run의 전체 id로 읽고(요청과 cursor도 전체 id의 것), 응답의 `resolved_id`(`input`: 준 ID, `id`: 읽은 ID)가 어느 run인지 말합니다.
  둘 이상의 run의 앞부분이면 `ambiguous_id`와 준 모양의 후보(`run:<run_id>` 등)입니다. 준 ID 그대로 기록이 아는 것을 가리키면 풀지 않고
  그대로 읽습니다: 기록·run·Report 버전, 앞선 기록이 그 글자로 가리킨 대상(0.32.1 전의 kit이 줄인 run ID 그대로 쓴 참조의 대상 —
  `run:<줄인 ID>`의 incoming이 그 기록을 보임), 출처 경로의 시작점(첫 부분이 줄인 run ID처럼 생긴 데이터 파일의 정체성 경로
  `20261104-012254-01/input.csv` 등). 그때는 `resolved_id`가 없습니다.
- `relations` + `id`: 선택한 ID의 한 단계 참조 판정이며 `direction=outgoing|incoming|both`를 받습니다. 참조의
  `state`·`basis`·`version_binding`·`confirmed`는 공유 reader(E)의 값입니다. 누락·미확인·추론 참조를 확정 근거로 만들지 않습니다.
- `relations` + `id` + `direction=sources|uses`(kit 0.24.0, #100): 출처 경로입니다([C18](#c18-출처-추적-kit-0240-100)). 기록·run(`run:<id>`)·
  시각화 버전(`<run_id>/<visualization_id>`)·CONTEXT.md 버전(`context:<이름>`)·데이터 파일(정체성 경로, 지금 바이트)에서 출발해 무엇에서
  만들어졌는지(`sources`)나 무엇이 그것을 썼는지(`uses`)를 run 단위로 따라갑니다. `depth`(1–100)는 출발점에서 몇 번째 run까지 갈지이고,
  생략하면 기록이 닿는 데까지입니다. 이 두 방향에서만 받습니다. 결과는 Workspace와 같은 예산(노드 20·선 30)으로 자른 한 답입니다:
  `items`는 노드(가까운 단계 순), `edges`는 선, `total`은 전체 노드 수, `omitted`는 생략한 노드(`count`)와 선(`edges`)의 수이고,
  `trail`에 출발점·방향·깊이·예산·전체 선 수·순환(`cycles`)·확인 줄(`checks`)·이어 읽기(`continue_from`: 예산이나 깊이가 멈춘 노드마다
  `{part: relations, id, direction}`)를 담습니다. cursor는 없고(`cursor`를 주면 `bad_query`) `limit`은 쓰지 않습니다. 모르는 출발점은
  `record_not_found`입니다. 판정은 공유 reader(E)의 값 그대로이며 새 판정이 없습니다. 사람 CLI는
  `analytics status --part relations --id ID --direction sources [--depth N]`, `/analytics status`도 같은 옵션입니다. `continue_from`의 각 읽기는
  같은 방향·`depth`·`as_of_seq`이고 출발점 자신이 아니며, 데이터의 바이트는 `data:<경로>@<sha256>`로 이어 읽습니다.
- `context`: CONTEXT의 preamble/섹션을 통째로 페이지로 읽습니다. `id=context:<보존 파일명>`이면 정확한 옛 버전,
  생략하거나 `context:current`이면 현재 파일입니다. `as_of_seq`만으로 당시 CONTEXT를 추정하지 않습니다.

모든 페이지는 `source_revision`·`as_of_seq`·`returned`·`total`·`has_more`·`omitted`·`cursor`·`read_more`를 담습니다(출처 경로의
`cursor`·`read_more`는 늘 `null`이고 이어 읽기는 `trail.continue_from`입니다).
`limit`은 1–100(기본 8)이며 cursor는 part/ID/필터/방향/as_of/limit/정책에 결박됩니다. 다른 질의면
`cursor_query_mismatch`, 원본 기준이 달라지면 `stale_cursor`와 현재 기준입니다. 질의 없는 journal 순서 목록만 명시한
`as_of_seq`를 유지해 새 append 뒤에도 이어 읽습니다. cursor에 보존한 구간의 원래 줄 ID·바이트 지문도 결박하여
그 구간이 수정되면 이어 읽지 않고 `stale_cursor`로 거절합니다. 조회 중 기준 변경은 두 번까지 재시도하며 계속 바뀌면 `updating`과
관측 기준, 빈 결과, unknown total을 반환합니다. 토큰은 서명·변조 방지나 스냅샷을 보장하지 않는 싼 일관성 표식입니다.

`as_of_seq`는 그때까지의 journal 판단과 완료 사실을 재생합니다. 더 늦은 run/Report/import 완료는 과거 근거 대상을 만들지 않습니다.
현재 보존 파일의 유무·해시는 지금 확인하며 과거 바이트 스냅샷으로 표시하지 않습니다. `record_state`와 `/1`의 별도
`legacy_resolved_by`는 원래 판단·정정/철회·미적용 update를 유지하고, 판단의 현재성은 데이터 현재성·계산 검사·결론 검토와 별개입니다.

`.analytics/cache/retrieval.sqlite3`는 journal의 ID/검색문만 가진 파생 SQLite 인덱스입니다. 사용 전 정본의 전체 projection과
대조하고 선택한 답의 본문·상태·근거는 정본에서 읽습니다. 형식·정책·source revision 변경이나 손상은 `index.state`와
`answered_from`으로 표시하며 원본으로 답하고 재구축합니다. 읽을 수 없는 DB는 닫고 버린 뒤 다음 조회가 재구축합니다.
FTS5는 있으면 vocabulary를 만들지만 질의는 substring 경로를 씁니다. 짧은 한국어·코드·FTS 없는 환경의 recall이 같은 이유입니다.
읽기 전용 프로젝트는 캐시도 새로 쓰지 않습니다. 임베딩·추가 LLM·서버·새 상시 도구는 이 경로에 없습니다.

## B. 프로젝트 파일 규약

| 경로 | 규약 |
|---|---|
| `analytics.json` | 이 kit이 쓰는 프로젝트의 표식(`analytics.project/2`, [기록 schema](schemas/analytics-records.schema.json)의 `project_2`, kit 0.8.0부터): `schema`, `project_id`, `title`, `created_at`, `min_writer_version`, `kit_version`. `init`이 만들 때 두 번호는 그 kit의 번호입니다. 전환으로 만든 프로젝트의 표식은 선택 필드 `migration`(`id`·`report`·`report_sha256`)으로 전환 보고서를 바이트째 묶습니다(아래 "프로젝트 전환"). kit 0.7.0은 이 프로젝트를 읽고 쓰지 않았습니다. 위치 탐색의 표식은 이것과 `lab.json`(아래 "표식 판정과 쓰기") |
| `lab.json` | 옛 형식(`lab.project/1`)의 표식. kit 0.8.0 전에는 이 kit이 쓰는 프로젝트의 표식이었고, kit 0.8.0은 그 프로젝트를 읽기만 합니다(쓰기는 `migration_required`, 아래 "표식 판정과 쓰기"). 그 프로젝트의 경로는 옛 이름(`.lab/`, `report/`, `data/raw/`, run의 `charts/`)입니다 |
| `.analytics/migration/<id>/`, `.analytics/migration.lock` | 전환의 기록(ledger `progress.jsonl`, 계획·매핑·보고서·제안, 원본 표식의 바이트)과 목적지 잠금(아래 "프로젝트 전환"). git이 무시하지 않는 프로젝트의 이력입니다 |
| `CONTEXT.md` | 자유 형식 Markdown. `## Goal`(옛 템플릿은 `## 목표`, Objective도) 아래에서 `(`로 시작하지 않는 첫 줄이 목표로 쓰임. 제목에 `<!-- pin -->`(옛 템플릿의 `<!-- 항상 -->`, `<!-- always -->`도)을 붙인 `## ` 섹션은 맥락 블록에 늘 들어감(A1). 새 프로젝트의 템플릿은 영어이고(#10), 기존 파일은 고쳐 쓰지 않음 |
| `journal.jsonl` | append-only. 한 줄에 이벤트 하나. 직접 고치지 않음. kit 0.8.0이 쓰는 줄은 `analytics.event/2`이고 그 전의 줄은 `lab.event/1`입니다(C1) |
| `data/imported/<name>.parquet` | `analytics_import`(kit의 `import`)만 만든다(kit 0.8.0부터. 그 전에는 `data/raw/`). 같은 이름 재가져오기는 거절. 수정하지 않는 것이 규약(강제 아님). 같은 이름이 `data/raw`에도 있으면 view 이름을 먼저 받습니다(E "view 이름"). `lab.json` 프로젝트의 `data/imported/`는 사람의 디렉터리이고 데이터셋 목록에 들지 않습니다 |
| `data/imported/<name>.meta.json` | 가져오기 기록(`analytics.dataset/1`, C4) |
| `data/raw/<name>.parquet`·`.meta.json` | kit 0.8.0 전의 `import`가 가져온 데이터와 그 기록(`lab.dataset/1`). 이 kit은 읽기만 합니다. 전환한 프로젝트에도 그대로 있고 데이터셋 목록에 듭니다(C4) |
| `data/derived/**.parquet` | run이 쓴다 |
| `scripts/**.py` | 사람·모델이 편집하는 코드. run 입력·출력 비교에서 제외 |
| `runs/<id>/` | run이 만든 뒤 바꾸지 않는 것이 규약. `<id>` = `YYYYMMDD-HHMMSS-<script slug>[-n]`. Visualization 파일은 `runs/<id>/visualizations/`(kit 0.8.0 전에는 `charts/`, C3) |
| `workspace/` | Workspace. 파생물이라 언제든 지우고 다시 만들 수 있음(kit 0.8.0 전과 `lab.json` 프로젝트는 `report/`. kit 0.8.0은 그 `report/`를 다시 만들지 않습니다) |
| `.analytics/` | kit의 상태: `context/` 버전, `telemetry.jsonl`, `queries.jsonl`, `cache/`, `adhoc/`(run 밖 SDK의 `save`), `demo/`(데모의 원본 CSV), `lock`(journal), `run.lock`(run 직렬화), `workspace.lock`, 전환의 `migration/`·`migration.lock`(kit 0.8.0부터. 그 전과 `lab.json` 프로젝트는 `.lab/`, 잠금 이름 `report.lock`). `analytics.json` 프로젝트의 `.lab/`·`report/`는 사람의 디렉터리이고, 화면은 `.lab/`의 `context/`·`telemetry.jsonl`·`queries.jsonl`도 함께 읽습니다(E "CONTEXT 이력") |
| `.gitattributes` | 새 프로젝트(kit 0.4.0부터)에 템플릿이 넣는 `* -text`와 이유 주석: git이 이 프로젝트 파일의 줄 끝을 바꾸지 않습니다([ADR-0007](decisions/0007-line-endings.md) 결정 5). 다른 git 저장소 안의 하위 디렉터리에 만든 프로젝트에서는 그 하위 트리에 한해 상위 저장소의 줄 끝 규칙(예: `* text=auto eol=lf`)을 덮습니다. 지우면 git이 `core.autocrlf` 설정이나 상위 저장소의 규칙대로 줄 끝을 다룹니다(git 자체의 기본값은 아무것도 변환하지 않음). 기존 프로젝트에는 만들지 않습니다(#13의 전환 보고서가 제안) |
| `.gitignore` | 새 프로젝트의 템플릿(kit 0.8.0): `.venv/`, `__pycache__/`, `.analytics/`의 `cache/`·잠금 넷·`adhoc/`·`publications/`, `workspace/`, `data/`, `runs/*/visualizations/*.data.parquet`. 전환이 옛 `.gitignore` 끝에 더하는 새 이름과 같은 목록입니다(시험이 비교). 기존 파일은 고쳐 쓰지 않음 |
| `pyproject.toml`·`uv.lock` | 프로젝트 환경(Python `>=3.12`, 분석 라이브러리)의 선언과 lock. 새 프로젝트의 템플릿은 duckdb·polars·pyarrow·matplotlib·plotly·pygments·markdown-it-py의 범위와 보안 수정의 하한 `pillow>=13`(kit 0.32.0, #131: Pillow 12.3.0까지 GHSA-8g5g-8vmr-9782 등 9건)을 둡니다. 런처·`bin/analytics`·확장의 init은 이어서 `uv sync`로 `uv.lock`과 환경을 만들고, 실패하면 `--offline`으로 한 번 더 합니다(kit 자신의 `init`과 SDK는 lock을 만들지 않고, 첫 `uv run`이 만듭니다). 그래서 오프라인이고 uv 캐시에 하한을 채우는 버전이 없으면 환경을 만들지 못합니다. kit은 이미 만든 프로젝트의 Pillow를 올리지 않습니다(lock이 pyproject와 맞지 않을 때 kit이 시작한 `uv run`이 lock을 다시 쓰는 것은 아래 "읽기 전용"과 같습니다). 이전 템플릿의 프로젝트에서는 사람이 `uv lock --upgrade-package pillow`와 `uv sync`를 실행합니다(그 `pyproject.toml`이 Pillow를 13 미만으로 묶었으면 올라가지 않음). `build`는 이미 있는 `.venv`를 그대로 쓰므로 동기화하지 않습니다 |
| 신뢰 목록 | 프로젝트 **밖**의 `~/.aelix/agent/analytics-projects.json`(`analytics.trust/1`, [기록 schema](schemas/analytics-records.schema.json)의 `trust_1`, kit 0.8.0부터. `AELIX_ANALYTICS_TRUST_FILE`·`AELIX_CODING_AGENT_DIR`로 변경). init, `/analytics use`, 전환의 커밋, 작업 디렉터리에서 찾은 프로젝트를 묻는 질문의 `Use`(kit 0.32.1, A)가 추가하며(이미 있으면 파일을 그대로 둠), 작업 디렉터리와 그 조상이나 아래에서 찾은 프로젝트가 묻지 않고 활성화되려면 목록에 있어야 합니다(설정 `always`는 예외, 아래 행). 같은 디렉터리의 옛 목록 `lab-projects.json`(`lab.trust/1`, kit 0.8.0 전의 것)은 읽기만 하고 그 경로는 `lab.json` 프로젝트의 활성화에만 씁니다(항목을 옮기지 않음). `AELIX_ANALYTICS_TRUST_FILE`이 있으면 그 파일 하나를 어느 가족이든 읽어 모든 프로젝트에 쓰고, 더할 때 `analytics.trust/1`로 씁니다. 목록이 파일 링크면 그 대상을 씁니다 |
| 사용자 설정 | 프로젝트 **밖**, 신뢰 목록과 같은 디렉터리의 `analytics-settings.json`(`analytics.settings/1`, [기록 schema](schemas/analytics-records.schema.json)의 `settings_1`, kit 0.32.1, [#169](https://github.com/handochan/aelix-analytics/issues/169). 기본은 `~/.aelix/agent/`, `AELIX_ANALYTICS_TRUST_FILE`이 있으면 그 파일의 디렉터리). aelix 확장이 작업 디렉터리에서 찾은 프로젝트를 활성화하는 방식(A): `unknown_projects` — 신뢰 목록에 없는 프로젝트를 `ask`(기본, 물을 수 있을 때 묻기)·`always`(묻지 않고 그 세션에 활성화, 물을 수 없는 실행에서도. 신뢰 목록에 더하지 않음)·`never`(묻지도 활성화하지도 않음) — 와 `not_asked_in`(묻지 않을 작업 디렉터리의 canonical 경로, 그 디렉터리만). 없는 필드는 기본값입니다. 확장은 settings_1에 맞는 파일만 씁니다: `schema`가 `analytics.settings/1`이고 `unknown_projects`가 세 값 가운데 하나(enum은 닫혀 있음)이며 `not_asked_in`이 겹치지 않는 비지 않은 문자열의 목록인 JSON 객체(모르는 필드는 허용하고 남김). 맞지 않는 파일(다른 가족·버전, 모르는 값, JSON이 아님)과 읽지 못하는 파일은 모든 설정이 기본값(`ask`, 묻는 쪽)인 것으로 읽고 고쳐 쓰지 않으며(`settings_unsupported`, `details.reason`: `invalid`·`unreadable`), 읽기와 쓰기가 같은 판정을 씁니다. POSIX에서는 이 사용자의 것이 아니거나(파일이나 그 링크, `not_owned`) 그룹·다른 사용자가 쓸 수 있는(`writable_by_others`) 파일도 쓰지 않습니다: 신뢰 목록 옆 디렉터리를 다른 계정이 쓸 수 있으면(`AELIX_ANALYTICS_TRUST_FILE`이 공유 디렉터리) 그 계정이 `always`를 심을 수 있기 때문입니다. 확장이 쓴 파일은 POSIX에서 이 사용자만 읽고 쓰는 `0600`입니다. Windows는 소유자와 권한을 보지 않습니다(한계). 신뢰 목록 자체는 이 판정을 하지 않습니다(전과 같음). 쓰기는 원자적 교체이고, 파일이 대상이 있는 링크면 그 대상을 씁니다. 두 프로세스가 함께 바꾸면 나중의 교체가 이기고 앞의 변경은 사라집니다(신뢰 목록과 같은 한계). 바꾸는 함수는 `core.set_unknown_projects`(목록 밖의 값은 `setting_invalid`)와 `core.stop_asking_in`(질문의 `Don't ask in this folder`)·`core.ask_again_in`(그 되돌리기, kit 0.32.1, #162: 주어진 경로와 그 canonical 경로를 목록에서 뺌)이고, 읽는 함수는 `core.read_settings`(`ignored`: 파일을 쓰지 않는 이유)입니다. 사람은 `/analytics settings`와 패널의 Settings로 바꿉니다(A "`/analytics` 패널", [#162](https://github.com/handochan/aelix-analytics/issues/162)). 모델 도구는 설정을 읽지도 바꾸지도 않습니다 |

run의 **출력 비교 대상**은 프로젝트의 이름 공간(E의 경로 정체성)에서 `.venv .analytics runs workspace scripts .git __pycache__ …`와
`analytics.json journal.jsonl CONTEXT.md pyproject.toml uv.lock .python-version .gitignore .gitattributes`를 뺀 모든 파일입니다(`.gitattributes`는
kit 0.4.0부터. kit 0.8.0 전에는 `.analytics`·`workspace`·`analytics.json` 대신 `.lab`·`report`·`lab.json`이었고, 지금 `.lab/`·`report/` 아래에
run이 쓴 파일은 출력입니다). 최상위에서 앞의 이름은 디렉터리·링크·파일(워크트리의 `.git` 파일 등) 어느 것이든 뺍니다(kit 0.5.0부터). 이름 공간은 루트 아래의 트리에, 그 안에서 밖을 가리키는 링크(심볼릭 링크, junction; 디렉터리와 파일)
아래를 더한 것입니다. 안을 가리키는 링크와 루트·조상·관리 디렉터리(`runs`·`.venv`·`.analytics`·`workspace`)로 풀리는 링크로는 내려가지
않습니다. 관리 디렉터리는 표식의 배치 하나의 것이고 두 배치를 합치지 않습니다([설계](design/RECORD-WRITER-AND-MIGRATION.md) 2.3절): `lab.json`
프로젝트를 읽을 때는 `.venv`·`.lab`·`runs`·`report`입니다. run이 만들거나 지우거나 다른 대상으로 바꾼 링크 아래의 규칙은 G에 있습니다.

kit이 쓰는 텍스트 파일 — 기록(JSON·JSONL), 템플릿 사본과 `.python-version`, inline 스크립트, Workspace, kit이 만드는 차트 HTML·JSON,
build stamp, 데모의 `CONTEXT.md`, kit이 감싸는 run 로그(스크립트의 `print`) — 은 모든 플랫폼에서 UTF-8(BOM 없음)·LF입니다(kit 0.4.0부터,
[ADR-0007](decisions/0007-line-endings.md) 결정 2). inline 스크립트와 kit이 쓰는 HTML은 내용의 CR까지 LF로 씁니다(Python과 브라우저는 둘을 같게
읽습니다). 사용자 파일(입력·스크립트 파일, 코드 스냅샷, CONTEXT 버전, 가져온 원본의 사본, 스크립트가 쓴 파일과 바이트)은 바이트 그대로이고,
해시는 저장된 바이트의 sha256입니다(결정 3). 남은 한계는 G의 '줄 끝'에 있습니다.


**표식 판정과 쓰기(kit 0.7.0, [#13](https://github.com/handochan/aelix-analytics/issues/13)의 첫 구현 PR ①).** 디렉터리는 두 표식으로 판정합니다
([설계](design/RECORD-WRITER-AND-MIGRATION.md) 4.3절, `writer.marker_state`). 이 kit이 쓰는 형식은 `analytics.project/2` 하나입니다(`writer.WRITABLE`,
kit 0.8.0부터. kit 0.7.0은 `lab.project/1` 하나).

| 디렉터리 | 판정 | 쓰기 | 읽기 |
|---|---|---|---|
| 표식 없음 | `none` | `no_project` | `no_project` |
| `lab.json`: `lab.project/1`, `schema` 없음, 또는 JSON 객체로 읽을 수 없음 | `legacy` | `migration_required`(kit 0.8.0부터. 그 전에는 씀) | 읽음 |
| `lab.json`: 다른 `schema`(예: `lab.project/2`) | `unknown` | `project_too_new` | 이 kit이 아는 기록을 읽고 표식을 보고 |
| `analytics.json`: `analytics.project/2`(필수 필드 `schema, project_id, title, created_at, min_writer_version`, PEP 440 정규형의 `min_writer_version`) | `current` | 씀(kit 0.8.0부터). `min_writer_version`이 이 kit의 번호보다 높으면 `writer_too_old`. kit 0.7.0은 `min_writer_version`과 관계없이 `project_too_new` | 읽음 |
| `analytics.json`: 다른 `schema`(예: `analytics.project/3`) | `unknown` | `project_too_new` | 아는 기록만 |
| `analytics.json`이 JSON 객체가 아니거나 필드가 모자람, `min_writer_version`이 정규형이 아님, 또는 어느 표식이든 읽지 못함 | `invalid` | `marker_invalid` | 아는 기록만, 이유를 보고 |
| 두 표식 | `conflict` | `marker_conflict` | `marker_conflict` |
| 표식 없이 `.analytics/migration/` 또는 `.analytics/migration.lock`이 있음(커밋하지 않은 전환의 목적지, #13의 둘째 PR부터) | `incomplete` | `migration_incomplete` | `migration_incomplete`(`details`: 전환마다 ledger가 이른 단계 `step`과 원본, 목적지 잠금이 있는지) |

- 판정은 쓰기 작업의 첫 부수 효과 — 잠금 파일·디렉터리·캐시·로그 줄 포함 — 전에 두 표식을 새로 읽어 합니다(캐시 없음). journal에 쓰는 함수는
  journal 잠금을 잡은 뒤 한 번 더 판정하고, run은 run 잠금(`.analytics/run.lock`)을 잡은 뒤 run 디렉터리를 만들기 전에 한 번 더 판정합니다. 거절된 쓰기는 프로젝트 트리를 바꾸지 않습니다(시험은 경로·크기·수정 시각·sha256과 잠금 파일까지
  비교합니다). 쓰는 진입점: kit의 `run`·`import`·`record`·`render`·`demo`, SDK의 `record`·`save`·`visualize`(run 밖과 run 안, run 안은 호출마다),
  확장의 쓰는 도구·명령(A). `init`은 이 표와 따로 없거나 비어 있는 디렉터리만 받고(`.DS_Store`와 macOS의 AppleDouble 파일 — `._<이름>`인
  일반 파일, lstat으로 판정 — 만 있으면 빈 것이고 그런 이름의 폴더·링크는 항목입니다. 전환의 목적지와 같은 판정 `core.empty_directory_entry`,
  2026-10-09 소유자 결정의 보정 [#13](https://github.com/handochan/aelix-analytics/issues/13#issuecomment-6072183477)), kit 0.8.0부터 그 위쪽 디렉터리에 어느 표식이든 있거나(다른 프로젝트 안) 표식 없는
  전환 기록이 있으면(위 표의 커밋하지 않은 전환의 목적지 안, 2026-10-09 소유자 결정 [#13](https://github.com/handochan/aelix-analytics/issues/13#issuecomment-6070315072)) 아무것도 만들기 전에
  `destination_invalid`(`details.reason: inside_project`, `details.project`: 그 위쪽 디렉터리)로 거절합니다. kit CLI·두 런처·`analytics_init`·
  `/analytics init`·`demo`가 모두 이 판정을 씁니다. 전환의 목적지와 같은 규칙입니다(`writer.project_above`,
  [설계](design/RECORD-WRITER-AND-MIGRATION.md) 6.2절): 프로젝트 안에서는 0.7.0 이전 kit을 부르면 위쪽 프로젝트에 쓰고, 커밋하지 않은 전환의
  목적지 안에 만들면 그 전환이 이어지지 못하거나(`destination_mismatch`) 커밋한 뒤 프로젝트 안의 프로젝트가 되기 때문입니다. 그 전환은 같은
  `analytics migrate` 명령으로 이어 커밋합니다.
- `lab.json` 프로젝트의 쓰기 거절 `migration_required`(kit 0.8.0)의 글은 그 프로젝트가 옛 형식이라 이 kit이 읽기만 한다는 것이고, hint는 그
  프로젝트 안에서 `analytics migrate --to <new empty folder>`로 새 폴더에 사본을 만들라는 것(`--dry-run`으로 미리 보기, 원본은 그대로, aelix에서는
  사람이 터미널에서 부른 뒤 `/analytics use <new folder>`)입니다. `details`는 `marker`·`format`·`operation`(거절한 쓰기)·`command`(`analytics migrate
  --to DEST`)입니다([설계](design/RECORD-WRITER-AND-MIGRATION.md) 7절). 명령은 아래 "프로젝트 전환"입니다.
- 읽기 작업의 부수 쓰기 — 맥락 동기화, 해시·프로필 캐시(`.analytics/cache/`), `queries.jsonl`, `telemetry.jsonl`, Workspace 렌더 예약 — 는 이
  kit이 쓰지 않는 프로젝트에서 건너뜁니다. kit의 `status`는 표식의 판정과 건너뛴 것을 JSON과 글에 보입니다(D).
- 열리지 않는 표식(Windows에서 다른 프로세스가 교체하는 중 등)은 교체의 재시도 예산(`REPLACE_ATTEMPTS`·`REPLACE_POLL_SECONDS`, 약 2초) 안에서
  다시 읽고, 그래도 읽지 못하면 `invalid`(`details.reason: unreadable`)입니다. `none`이나 깨진 표식으로 보지 않습니다. 깨진 `lab.json`을 `legacy`로
  보는 것은 kit 0.7.0 전의 동작(빈 표식으로 읽고 씀)을 바꾸지 않기 위해서입니다. 표식 이름의 디렉터리는 표식이 아닙니다.
- 읽기 전용은 uv 환경 동기화를 포함하지 않습니다. 런처·`bin/analytics`, 확장의 `analytics_query`가 그 프로젝트의 환경으로 kit을 부르면
  (`uv run --project`) uv가 `.venv/`를 만들거나 `uv.lock`을 다시 쓸 수 있습니다. 기록이 아니라 환경이기 때문입니다([#13](https://github.com/handochan/aelix-analytics/issues/13)
  소유자 결정 OQ13). 확장의 쓰는 도구·명령은 uv를 부르기 전에 거절합니다.

**프로젝트 찾기.** 시작 디렉터리 — kit의 `--project`·`AELIX_ANALYTICS_PROJECT`나 작업 디렉터리, SDK의 `AELIX_ANALYTICS_PROJECT`나 작업
디렉터리, 런처·`bin/analytics`의 작업 디렉터리 — 에서 위로 올라가며 두 표식 가운데 하나라도 있는 첫 디렉터리가 프로젝트이고, 그 디렉터리를 위
표로 판정합니다(kit 0.7.0부터, 그 전에는 `lab.json`만 찾았습니다). 그래서 `lab.json` 프로젝트 아래의 `analytics.json` 디렉터리에서 부른 명령은
그 디렉터리의 것이고 위쪽 프로젝트에 쓰지 않습니다. 반대로 `analytics.json` 프로젝트 아래의 `lab.json` 디렉터리는 그 `lab.json` 프로젝트입니다.
런처와 `bin/analytics`는 표식의 내용을 읽지 않고 찾은 디렉터리를 kit에 넘깁니다. 둘은 표식 이름의 항목이 디렉터리가 아니면 — 파일, FIFO,
고리를 이루거나 어디로도 이어지지 않는 링크 — 거기서 멈추고, kit은 넘겨받은 디렉터리(`--project`)에서 자기 규칙으로 다시 위로 찾습니다. kit은
디렉터리가 아닌 항목을 표식으로 세되 `stat`이 없다고 답하는 것(어디로도 이어지지 않는 링크)은 세지 않으므로, 두 명령은 kit이 거절할 디렉터리를
지나쳐 위쪽 프로젝트로 가지 않습니다. `open`은 kit 없이 페이지를 여므로 표식의 있음을 kit의 규칙으로 봅니다: 어디로도 이어지지 않는
링크는 표식이 아니고, 고리를 이루는 링크는 표식입니다. 그래서 찾기가 멈춘 디렉터리에서 위로, 표식 이름의 항목이 어디로도 이어지지 않는
링크뿐인 디렉터리는 kit처럼 지나쳐 kit이 프로젝트로 삼는 디렉터리의 Workspace를 엽니다(`AELIX_ANALYTICS_PROJECT`는 준 그대로). 그
디렉터리에 두 표식이 다 있으면 열지 않고 stderr에 그 사실을 적고 종료 코드 1입니다(두 명령이 같은 바이트). 확장의 명시한 프로젝트는 그
디렉터리 자체를 판정합니다(A).
표식 없는 전환 목적지(표식 없이 `.analytics/migration/`이나 `.analytics/migration.lock`이 있는 디렉터리)에서도 찾기가 멈춥니다(kit 0.7.0,
#13의 둘째 PR부터): kit CLI·SDK는 그 디렉터리를 프로젝트로 삼고 `incomplete`로 판정해 거절하고(`migration_incomplete`), 확장의 작업 디렉터리
찾기도 거기서 멈춰 활성화하지 않습니다(목적지는 커밋 뒤에야 신뢰 목록에 들므로 보통 `project_untrusted`, 신뢰된 것이면 `migration_incomplete`).
확장의 명시한 프로젝트(`/analytics use`, `--analytics-project`, `AELIX_ANALYTICS_PROJECT`)가 그런 디렉터리이면 kit 0.8.0부터 `project_missing`·
`project_invalid`가 아니라 `migration_incomplete`입니다(그 전에는 표식이 없다고 답했습니다). 런처·`bin/analytics`의 찾기도 kit 0.8.0부터 그런
디렉터리(그 안에 `.analytics/migration`이나 `.analytics/migration.lock`이라는 항목이 있거나, 검색 권한이 없는 `.analytics/`)에서 멈추고(그 전에는
지나 위로 올라가 위에 표식이 없으면 `no_project`), kit이 `--project`에서 다시 위로 찾아 그런 디렉터리에 이르는 곳 — 그 디렉터리, 그 아래,
`AELIX_ANALYTICS_PROJECT`로 준 그 아래 — 에서는 모든 명령을 프로젝트의 환경 없이(`uv run --no-project --python 3.12`) kit에 넘겨 kit의 거절
(`migration_incomplete`)을 그대로 보입니다. uv가 거기 `.venv/`를 만들지 않게 하려는 것입니다(설계 4.3절). `open`도 그 자리에서 페이지를 만드는
단계(`render`)를 그렇게 부르고 그 답과 종료 코드로 끝나며 문서를 여는 프로그램을 시작하지 않습니다.

**프로젝트 전환(엔진 kit 0.7.0, 명령 kit 0.8.0, [#13](https://github.com/handochan/aelix-analytics/issues/13)의 둘째·셋째 PR,
[설계](design/RECORD-WRITER-AND-MIGRATION.md) 6절).** `analytics migrate --to DIR [--dry-run]`(kit은 `python -m aelix_analytics [--project SRC]
migrate --to DIR [--dry-run]`, D)이 `lab.json` 프로젝트를 새 폴더에 새 형식으로 복사합니다. 원본은 다른 명령처럼 찾은 프로젝트입니다
(`--project`·`AELIX_ANALYTICS_PROJECT`·작업 디렉터리에서 위로 가장 가까운 표식). 찾지 못했거나 찾은 디렉터리가 목적지 자신이면 원본 없는
호출이고, 원본을 이미 확인한 전환을 잇거나 커밋된 전환을 확인할 때만 받습니다(그 밖에는 `no_project`, 목적지 자신이면 `source_not_legacy`).
원본은 판정 게이트(`admit`)를 거치지 않고 전환의 규칙으로 읽습니다: `lab.json` 프로젝트가 아니면 `source_not_legacy`(`details.state`).
에이전트가 부른 전환(`AELIX_ANALYTICS_ACTOR=agent`)도 받고 ledger의 `start`, 보고서, 응답(미리 보기·커밋·`already_migrated` 모두)에 그 작성
주체(`actor`·`actor_basis`·`means`, 있으면 `session`: `agent`·`declared`·`cli`)를 적습니다(OQ14).
모델 도구와 `/analytics migrate`는 없습니다(사람이 터미널에서 부릅니다). 커밋한 목적지는 `analytics.json` 프로젝트라 이 kit의 진입점이 씁니다
(커밋 전에는 `migration_incomplete`). 엔진이 지키는 것:

- 원본(`lab.json` 프로젝트)에는 옛 kit의 잠금 파일 둘(`.lab/run.lock`, `.lab/lock`, 없을 때 생김) 말고는 아무것도 쓰지 않습니다. 그 잠금을
  기다리지 않고 잡아(`FileLocks.try_exclusive`, 옛 kit의 `exclusive`와 같은 파일·바이트 범위) 계획·복사·원본 재확인 동안만 쥡니다. `.lab/`이 없거나
  잠금 파일을 만들거나 열 수 없는(읽기 전용) 원본은 잠금 없이 전후 비교로만 지킵니다(ledger·보고서의 `locks: not_taken`과 이유, OQ15). 복사가 읽는
  바깥 링크의 대상에도 쓰지 않고, 목적지가 원본이나 그 대상과 같거나 안이나 위이면 `destination_invalid(overlaps_source)`입니다.
- 사본은 같은 상대 경로·같은 바이트이고(CRLF 그대로), 위치가 바뀌는 것은 `.lab/X` → `.analytics/X`, `lab.json` → 전환 디렉터리의
  `source-marker.json`, 밖을 가리키는 링크(대상의 바이트를 링크 자리에 복사)뿐이며 `mapping.json`이 셋을 적습니다. 내용이 바뀌는 것은
  `.gitignore` 끝에 덧붙이는 새 이름의 줄뿐입니다(전후 해시와 diff). `.venv/`·`report/`·`.lab/cache/`·`.lab`의 잠금 셋·`__pycache__/`·
  운영체제 메타 파일(`.DS_Store`·`Thumbs.db`·`desktop.ini`와, kit 0.8.0부터 macOS의 AppleDouble 파일 `._<이름>`, 어느 깊이에서나. AppleDouble은
  일반 파일만이고 그런 이름의 폴더·링크는 보통 항목으로 복사합니다)은 복사하지 않고 보고서 `excluded`(`os_metadata`)에, worktree의 `.git` 파일·특수 파일·다시 만들지 않는 링크는 `not_copied`에 적습니다(OQ4). 운영체제 메타
  파일은 복사 전후의 원본 비교에서도 빠지고, 이어 쓰는 목적지에서 계획에 없는 것은 무시해 남겨 둡니다(OQ16). `.gitattributes`와 옛 SDK
  이름을 쓴 스크립트의 바꾼 사본은 `proposals/`에 제안만 합니다.
- 목적지는 없거나 빈 폴더(`.DS_Store`와 AppleDouble 파일만 있어도 빈 것, init과 같은 판정)이거나 이어 쓸 전환의 목적지이고, 위쪽에 표식이나
  커밋하지 않은 전환 기록이 있으면 `destination_invalid(inside_project)`입니다(init과 같은 규칙, 위 "표식 판정과 쓰기"). AppleDouble은 macOS가 확장
  속성을 두지 못하는 볼륨(FAT·exFAT 등)에서 파일·폴더마다 옆에 만드는 것이라, 이 전환이 목적지에 만든 것(`.analytics`·잠금·사본) 옆에 생긴
  것도 항목으로 세지 않습니다(1단계와 잠금 뒤의 재판정, 이어 쓰기의 무시). 어디서나 `._<이름>`인 **일반 파일**(lstat)만이고, 그런 이름의 폴더·
  링크는 보통 항목입니다: 원본의 것은 복사하고, 목적지의 것은 빈 폴더 판정에서 항목이며 이어 쓰기에서 계획에 없으면
  `destination_mismatch(unaccounted)`입니다(2026-10-09 소유자 결정 [#13](https://github.com/handochan/aelix-analytics/issues/13#issuecomment-6070315072)과 같은 날의 보정 [#13](https://github.com/handochan/aelix-analytics/issues/13#issuecomment-6072183477),
  [ADR-0005](decisions/0005-names-first-storage-with-the-new-writer.md) 결정 5의 개정). 다만 목적지의 AppleDouble 일반 파일(루트와 `.analytics/`의
  것)이 복사가 원본의 항목을 놓을 경로 — 원본의 폴더·링크 `._x`나 `.lab/._d`가 갈 `.analytics/._d`, 또는 그 아래 — 이면 1단계·`--dry-run`·
  잠금 뒤의 재판정이 그 경로와 함께 `destination_invalid(not_empty)`로 거절합니다(복사가 그 자리에서 늘 `occupied`로 멈출 일을 쓰기 전에
  거절). 이름은 대소문자·정규화를 접는 파일 시스템처럼 비교합니다(목적지가 접는지는 2단계에서 알므로, 접지 않는 목적지에서 대소문자만 다른
  이름도 거절합니다). 원본의 링크는 목적지가 링크를 만들 수 있는지와 상관없이 그 경로를 차지하는 것으로 셉니다.
- 목적지에 만드는 파일은 모두 이름을 ledger(`progress.jsonl`)나 ledger가 sha256으로 묶은 계획에 먼저 적은 뒤 `O_EXCL`로 만들고(이 전환의
  디렉터리 안 파일, 곧 계획·매핑·보고서·제안은 교체로 다시 씀), 사본과 표식은 없을 때만 이름을 주는 원자 게시(`AtomicFiles.publish_new`: POSIX
  `os.link`+`unlink`, Windows `os.rename`)로 놓습니다. 임시 파일의 이름은 같은 디렉터리의 계획 이름과 겹치지 않게 고릅니다(`.gitignore` 변환과
  표식의 것 포함). 남이 만든 파일을 덮어쓰지 않고(`destination_mismatch(occupied)`), 지우는 것은 ledger가 이름을 적은 이 전환의 임시 파일·시험
  파일·직접 쓰기의 파일과 내용 없는 전환 디렉터리뿐입니다. 내용 없는 전환 디렉터리는 2단계에서 첫 ledger 줄이 끝나기 전에 끊긴 것(ledger가
  없거나 비었거나 첫 줄이 끊김)이고, 그 옆의 AppleDouble 일반 파일(FAT·exFAT에서 macOS가 ledger 옆에 쓰는 `._progress.jsonl`)은 내용이 아닙니다.
  그 디렉터리를 지우지 못하면(macOS의 `rmdir`은 남은 `._` 이름의 일반 파일과 링크를 함께 지우지만 다른 시스템은 남김, 또는 권한)
  `destination_write_failed`(`details.path`: 그 디렉터리)로 거절하고, hint가 그 폴더를 지운 뒤 다시 부르라고 알리며 이 호출이 지운 것(끊긴
  ledger, 그 앞의 내용 없는 전환 디렉터리, 없으면 없다고)을 적습니다(`details.removed`). 링크 `._x`가 있는 디렉터리는 판정이 내용이 있다고 보아
  지우지 않으므로 macOS의 `rmdir`이 링크를 지우는 것은 잠금 뒤의 판정과 `rmdir` 사이에 그 디렉터리에 생긴 링크뿐입니다(G). 이 전환이 `O_EXCL`로 만들려던 임시 이름에 이미 무언가 있었으면 그것은 이 전환의 것이
  아니므로(ledger의 `failed` 줄) 지우지 않고, 다시 부르면 그 이름에서 `occupied`입니다(남은 짧은 창은 G). 전환은 목적지 안에서만 쓰고
  그곳의 링크를 따라가지 않습니다: 기록을 두는 자리(`.analytics/`, `.analytics/migration/`, 전환 디렉터리와 그 ledger, `migration.lock`)가
  링크·junction이면 아무것도 쓰기 전에 `destination_invalid(managed_link)`이고, 이 전환의 파일을 만들 때는 그 이름의 링크를 따라가지 않으며
  지울 때도 링크를 링크로 지웁니다. 링크를 지원하지 않는 파일 시스템에서는 ledger에 `direct_intent`·`direct`(파일의 정체성)를 적는 직접
  쓰기입니다. 표식만은 제자리에 쓰지 않습니다(kit 0.8.0, 소유자 결정 2026-10-08): 링크가 없는 목적지에서는 포트의
  `AtomicFiles.rename_new`(이미 있는 이름을 바꾸지 않는 rename: Linux `renameat2(RENAME_NOREPLACE)`, macOS `renamex_np(RENAME_EXCL)`, Windows
  `os.rename`)로 임시 파일에 이름을 주므로 표식은 다 있거나 없습니다. 그런 rename도 없는 목적지는 2단계의 시험(전환 디렉터리의 시험 파일을
  `publish_new`, 안 되면 `rename_new`로 게시해 보고 ledger `probed`의 `publish`에 적음)에서, 아무것도 복사하기 전에 `destination_invalid`
  (`details.reason: no_exclusive_rename`)로 멈추고, 11단계도 표식 전에 같은 거절을 합니다(그 사이 디스크가 바뀐 경우, 표식의 임시 파일은 ledger가
  이름을 적은 채 남고 다음 호출이 지웁니다). 미리 보기는 목적지에 쓰지 않으므로 이것과 이름 접힘을 판정하지 않습니다(계획의
  `publication_judged`·`folding_judged`가 `false`). kit 0.7.0의 엔진은 링크가 없는 목적지에서 표식도 직접 썼습니다(그런 ledger 줄은 이제
  `destination_mismatch`).
- 원본의 `.lab`이 원본 안을 가리키는 링크이거나 파일이면(다시 만들거나 복사하면 `.analytics` 자리에 폴더가 아닌 것이 됨) 아무것도 쓰기 전에
  `destination_invalid(name_collision)`입니다(`pairs`: `[[".lab", ".analytics"]]`). 원본 밖의 폴더를 가리키는 `.lab`은 그 폴더를 `.lab/`처럼
  복사합니다. 두 바깥 링크가 같은 폴더에 닿으면 한 번만 복사하고, 다른 쪽 경로는 `not_copied`의 `copied_elsewhere`(`at`: 복사한 경로)입니다.
- 커밋 지점은 검증·보고서·매핑·내구 쓰기(`flush_handle`·`flush_dir`) 뒤의 `analytics.json` 게시 하나이고, 표식의 `migration`이 보고서를
  sha256으로 묶습니다. 원본 재확인(7단계)은 모든 파일의 바이트와 함께 목록 전체(디렉터리, 바깥 링크의 경로·글자·대상, 복사하지 않은 것)를
  계획과 비교해 다르면 `source_changed`이고, 사본 검증(8단계)은 `copied` 줄이 적은 사본과 마지막 계획의 폴더가 모두 있는지도 보아 사라진
  것이 있으면 `destination_mismatch(unaccounted)`(`details.missing`)입니다. 보고서를 다시 쓰지 않고 이을 때도 보고서가 묶은 파일(매핑·diff·제안·
  `report.md`)을 sha256으로 확인하고 다르면 다시 만듭니다. 그 뒤 목적지를 신뢰 목록에 더합니다(이 kit이 쓰는 목록, B). 끊긴 전환은 같은
  호출로 ledger가 정한 상태부터 잇고(원본 재확인 뒤면 원본 없이), 같은 원본의 커밋된 목적지에는 `already_migrated`입니다. 다만 표식의
  `migration`, 그것이 sha256으로 묶은 보고서, 보고서가 묶은 매핑이 한 전환의 것이 아니면(셋의 전환 id가 같고 보고서·매핑이 그 전환의
  디렉터리에 있어야 함, 읽기의 규칙과 같음: E "전환한 프로젝트의 매핑") 다시 부른 전환과 그 dry run은 아무것도 쓰지 않고
  `destination_mismatch(invalid)`입니다. 오류 코드와 사유는 [용어집](TERMINOLOGY-AND-LANGUAGE.md)
  §6의 "프로젝트 전환" 행, 기록의 형식은 [기록 schema](schemas/analytics-records.schema.json)의 `migration_1`과 `migration_progress_line`입니다.
- 프로세스가 강제로 끝나는 것(F1–F16)에 대한 보장이고, 전원 손실 뒤의 내구성은 목표입니다(G). 측정은
  [#13 전환 엔진 기록](verification/2026-10-08-issue-13-migration.md)에 있습니다.

**기록의 경로.** 기록이 담는 파일 경로(입력·출력·데이터셋·차트·스냅샷·로그)는 경로 정체성입니다(E): 프로젝트 안이면 이름 공간의
프로젝트 상대 POSIX 경로, 밖이면 그 기계의 절대 경로이고, URI는 받은 그대로입니다. 모든 구성 요소의 철자는 파일 시스템에 저장된
이름입니다(kit 0.5.0부터, F1). 예외는 kit이 관리하는 최상위 디렉터리 `runs`·`.venv`·`.analytics`·`workspace`(`lab.json` 프로젝트는
`runs`·`.venv`·`.lab`·`report`, kit 0.8.0 전에는 모든 프로젝트가 그것)입니다: 그 아래는 다른 대소문자로 저장됐거나(`Runs`) 링크여도 kit의 이름
아래 경로(`runs/<id>/…`)입니다(E). 사람의 디렉터리(`scripts`·`.git` 등)는 저장된 이름과 실제 위치 그대로입니다.

## C. 레코드

### C1. 이벤트 (`journal.jsonl`)

kit 0.8.0부터 이 kit이 쓰는 줄은 `analytics.event/2`([기록 schema](schemas/analytics-records.schema.json)의 `event_2`)이고, 모든 쓰기 진입점 —
kit CLI, SDK, 확장, init·데모, run·가져오기·맥락 동기화가 남기는 kit 자신의 기록 — 이 공통 writer(`writer.Writer`,
[설계](design/RECORD-WRITER-AND-MIGRATION.md) 4.4–4.9절)로 씁니다. 그 전의 kit이 쓴 `lab.event/1` 줄은 읽기만 합니다(아래 둘째 표).

| 필드 | 뜻 |
|---|---|
| `schema` | `analytics.event/2` |
| `seq`, `id` | 1부터 증가하는 번호와 `e<seq>`. 프로젝트 파일 잠금(`.analytics/lock`) 안에서 그때의 journal을 읽어 배정합니다: 파싱하거나 복구한 모든 줄(모르는 가족·버전·kind의 줄과 `lab.event/1` 줄 포함)의 가장 큰 seq 다음 값입니다(ADR-0006 6절). 끊긴 줄에 글자로 남은 seq는 세지 않습니다. 그 쓰기는 끝나지 않아 id를 돌려준 적이 없고, reader는 그 줄에서 id를 읽지 않습니다. 그래서 다음 기록이 그 번호를 받을 수 있지만 같은 id의 두 기록으로 읽히지는 않습니다. 읽히는 줄이 그 번호의 id를 이미 가지고 있으면(손으로 고친 줄: seq가 정수가 아니거나(`"3"`, `3.0`, `true`) id의 번호와 다름) 그 번호를 건너뛰고 다음 번호를 받습니다. kit 0.5.0의 #49 수정 전에는 읽히는 마지막 줄의 seq 다음 값이었습니다 |
| `recorded_at` | 로컬 시간대 ISO 8601(밀리초). `lab.event/1`의 `ts` |
| `kind` | kit 자신의 기록 `project` `import` `run` `context`와 사람·에이전트의 기록 `finding` `decision` `assumption` `question` `todo` `note` `workflow_feedback` `resolve`(`writer.RECORD_KINDS`). 기록하는 진입점에 준 `gap`은 쓰지 않고 `bad_kind`(`details.use: workflow_feedback`)입니다. kit 0.9.0은 `metric_definition`·`analysis_focus`·`metric_observation`도 구조화 details로 씁니다(C6). kit 0.10.0은 `asset_candidate`·`asset_check`·`asset_effect`를 받고 자산 응용 기능이 requested `asset_notification`·승격 `record_update`를 씁니다(C7). kit 0.12.0은 사람의 프로젝트 `asset_mode`·automatic `asset_notification`과 새 거절/보류 requirements snapshot을 응용 기능에서 씁니다(C8). kit 0.13.0은 사람의 session asset_mode와 Aelix context/status automatic asset_notification을 응용 기능에서 씁니다(C9). 게시 등 그 밖의 종류는 읽기만 합니다. 다만 kit 0.30.0은 게시 시도의 `publish_attempt`·`publish_receipt`를 `analytics publish`만 씁니다(D6). kit 0.32.1은 `observed_activity`를 확장의 bash 관찰만 씁니다(C22: `analytics record`·SDK·모델 도구에서는 `bad_kind`). |
| `actor`, `actor_basis`, `means` | 작성 출처(`Origin`): 작성 주체(`agent` `human` `system` 등), 진입점이 그것을 알거나 선언받았는지(`declared`) 선언이 없어 `human`으로 본 것인지(`inferred`), 실행 수단(`cli` `sdk` `tool` `command` `hook`). 진입점마다의 값은 아래 "작성 출처"와 A |
| `session` | aelix 세션 파일 경로(있을 때) |
| `request_id` | 부른 쪽이 요청 id를 넘긴 쓰기에만 있습니다. 공개 진입점은 그 입력을 열지 않았으므로(#19) 지금은 쓰기의 응답에만 있습니다(D) |
| `text` | 앞뒤 공백을 지운 본문(비어 있으면 `empty_note`). UTF-8로 32 KiB(32,768 bytes, `writer.TEXT_LIMIT`)를 넘거나 쓸 줄(LF 포함)이 50 KiB(51,200 bytes, `writer.LINE_LIMIT`) 미만이 아니면 아무것도 쓰지 않고 `text_too_long`입니다. 자르지 않습니다. 잠금 밖에서 알 수 있는 거절(이 둘, 없는 `--resolves` 대상의 `unknown_event`, `resolve_needs_target`, `bad_kind`)은 kit CLI `record`와 `analytics_record`가 그 전에 하는 맥락 동기화보다 먼저 판정해, 거절된 기록은 `context` 이벤트·버전도 남기지 않습니다(`core.check_record`; 줄은 동기화가 쓸 `context` 이벤트 다음의 seq로 잽니다). SDK가 run 안에서 만든 기록은 run이 끝날 때 쓰므로 그 줄은 부를 때 가장 넓은 seq(12자리, `writer.SEQ_BOUND`)로 판정하고, 넘으면 그 호출의 예외입니다. seq는 줄에 두 번(`seq`·`id`) 들어가므로 판정한 줄은 실제로 쓸 줄보다 2 × (12 − 실제 seq의 자릿수) bytes, 많아야 22 bytes 깁니다. 그래서 그만큼 상한에 가까운 줄은 run 밖에서는 쓰일 기록도 거절합니다. kit이 만드는 본문 — 가져오기의 `import`, run의 완료 `run`, init의 `project` 기록 — 은 다른 곳에 통째로 남는 필드(가져오기 기록의 `description`, `run.json`의 `title`, 표식의 `title`)를 앞 4,000자까지 인용하고 더 길면 `…`로 줄입니다(`writer.excerpt`, kit 0.8.0 전에 모든 본문을 자르던 길이). run의 오류 요약은 예외든 `SystemExit`이든 300자이고 메시지 전체는 `run.json`의 `error.message`에 있습니다. 그래서 그런 필드가 길어도 그 기록이 거절되지 않습니다 |
| `refs` | 참조의 목록(기록 schema의 `reference`): `type`·`relation`·`basis`·`version_binding`(`author`·`inferred`·`none`)과 대상의 키(`event_id`·`run_id`·`visualization_id`·`key`·`path`·`version`), 결박한 바이트의 `digest`, 입력한 글자 `token`. 개수의 상한은 없고 줄의 상한이 제한합니다(설계 4.7절의 이벤트당 24개 상한 `MAX_EVENT_REFS`는 두지 않았습니다: kit 0.8.0 전에도 run 완료 이벤트의 데이터 참조에만 있었고 지금 그 이벤트는 run 참조 하나입니다. 설계와의 차이로 측정 기록과 설계 19절에 적음) |
| `details` | kind의 부가 정보(예: `project`의 `project_id`) |

- **참조의 결박**([설계](design/RECORD-WRITER-AND-MIGRATION.md) 4.7절). 기록하는 진입점(kit CLI의 `--ref`, 확장 도구의 `refs`)에 준 이름은 쓰는
  때 읽기 모델로 결박해 `relation: cites`·`basis: declared`로 씁니다: run id와 `e<seq>`는 그 기록(`author`), CONTEXT 버전 파일명은 그 버전과 바이트의
  sha256(`author`), `script.py::id`는 같은 요청의 run의 Visualization(`author`), 아니면 그 키의 최신 성공 버전(`inferred`), 아니면 키만(`none`)이고,
  Visualization id만 준 것은 그 id의 키가 하나일 때 같은 규칙이며 여럿이면 `none`과 후보, 데이터셋 이름·parquet 경로는 가져오기 기록이나 그것을
  출력한 최신 성공 run(`inferred`), 그 밖의 글자는 `token`만(`none`)입니다. 이름은 잠금 밖에서 결박하고, 잠금 안에서 journal이 자랐으면 다시
  결박합니다. kit CLI의 `--resolves`(확장 도구의 `resolves`)는 `relation: resolves`의 이벤트 참조이고, 대상이 journal에 없으면 `unknown_event`,
  `resolve`에 대상이 없으면 `resolve_needs_target`입니다. 이미 닫힌 대상을 다시 닫는 기록도 씁니다(응답의 `targets`, D). run·가져오기·맥락 버전의
  완료 기록은 그 대상을 `relation: about`·`basis: observed`·`author`로 가리킵니다(run의 완료 기록은 run id 하나). kit 0.9.0의 SDK `analytics.record`는 이름·typed 참조와 details를 받으며, run 안의 기록은 그 run도 가리킵니다.
- **줄여 쓴 run ID**(kit 0.32.1, #158). run id는 `YYYYMMDD-HHMMSS-<스크립트 이름>`이라, 사람과 모델은 날짜·시각과 이름의 첫 부분까지
  (`20261104-012254-01-eda-distributions`의 `20261104-012254-01`)만 쓰곤 합니다. run id 모양(날짜·시각·이름의 한 부분 이상)인 이름이 run
  디렉터리가 아니고 하이픈 경계에서 한 run의 id의 앞부분이면 그 run입니다(`relations.runs_named`·`runs_started`, 평가 채점기도 같은 함수). 부분 안에서 자른 것(`…-0`, `…-01-ed`)은
  아닙니다. 둘 이상의 run(읽지 못한 run 디렉터리 포함)의 앞부분이면 어느 것도 고르지 않고 `ambiguous_id`(`details`: `id`, 후보 `candidates`)이고,
  아무것도 쓰지 않습니다(재실행은 맥락 동기화 전에, 확장의 `analytics_run`은 kit을 부르기 전에 거절). 어느 run의 앞부분도 아니면 전처럼 준 글자 그대로입니다. 받는 곳은 기록하는 이름(kit CLI `--ref`, 확장 도구의 `refs`,
  SDK의 이름 참조), 한 기록·관계·출처 경로의 읽기(A2), 재실행의 대상(kit CLI `run --rerun-of`, 확장 `analytics_run`의 `rerun_of`)입니다.
  기록에는 run의 전체 id를 씁니다: 이름 참조는 `{type: run, run_id: <전체 id>, token: <준 글자>}`이고 kit이 이름으로 run을 고른 것이므로
  `version_binding: inferred`(ADR-0006 3: Visualization id의 최신 버전과 같은 결박, 확정 연결이 아님)이며, 응답의 `bindings`도 그렇습니다. 전체 id를
  준 참조는 전처럼 `author`입니다. 재실행 run의 `rerun_of`와 `reproduction.of`도 전체 id입니다. 그래서 나중에 같은 앞부분의 run이 생겨도 기록이
  가리키는 run은 바뀌지 않습니다. 저장된 참조는 읽을 때 다시 풀지 않습니다: 0.32.1 전의 kit이 줄인 글자 그대로 쓴 `author` 참조는 지금도
  `missing`이고, 그 글자로 읽으면(A2) 그 기록이 보입니다. typed 참조(`{type: run, run_id: …}`)의 `run_id`도 정확한 id로 보고 풀지 않습니다.
- **작성 출처**([설계](design/RECORD-WRITER-AND-MIGRATION.md) 4.2절). kit CLI는 `AELIX_ANALYTICS_ACTOR`가 있으면 그 값(`declared`), 없으면
  `human`(`inferred`)이고, 실행 수단은 `AELIX_ANALYTICS_MEANS`(없으면 `cli`, D)입니다. 런처·`bin/analytics`는 kit 0.8.0부터 `AELIX_ANALYTICS_ACTOR`를
  채워 넘기지 않습니다. SDK는 run 밖에서 `AELIX_ANALYTICS_ACTOR`의 값이나 `human`(`inferred`), `sdk`, `AELIX_ANALYTICS_SESSION`이고(kit 0.8.0 전에는
  `script`), run 안에서는 그 run의 작성 주체·근거·세션과 `sdk`입니다. 데모의 자식 run은 부른 쪽의 값 그대로이고, 확장은 A입니다. aelix
  에이전트가 bash 도구로 부른 CLI는 확장이 aelix 프로세스의 환경에 넣은 `agent`와 세션을, 사람이 aelix의 `!`로 부른 kit 명령은 `human`을
  기록합니다(A "aelix 안의 작성 주체"). 출처는 기록한 쪽의 말이지 인증이 아닙니다.
- **핵심 정보** = `finding`·`decision`·`assumption` 중 다른 이벤트의 `resolves` 참조가 가리키지 않는 것.
- **열린 항목** = `question`·`todo` 중 같은 조건. `resolve` 종류는 `resolves`가 필수입니다.
- **덧붙이기**: 모든 이벤트(노트·가져오기·run·맥락 버전·init)는 JSON 한 줄과 LF로 한 번에 덧붙입니다(`writer.append_line`). journal의 마지막 바이트가 LF가
  아니면(쓰다 끊긴 줄, 줄 끝 없이 남은 기록, CRLF의 CR만 남은 줄) LF를 먼저 써서 새 기록이 따로 한 줄이 됩니다(ADR-0006 6절, #49).
  이미 있는 바이트는 고쳐 쓰지 않습니다. 끊긴 줄은 `damaged`로 보이고, 줄 끝만 없던 기록과 CR만 남은 줄은 그대로 읽힙니다. CRLF 줄은
  CRLF로 남고 새 줄은 LF입니다(ADR-0007 결정 6). 이 수정 전의 kit이 끊긴 줄 뒤에 붙여 쓴 기록과 같은 seq를 다시 받은 줄은 아래
  읽기 규칙대로 읽습니다.
- **`analytics.event/2` 줄의 표시**(kit 0.7.0): 목록·맥락 블록·Workspace는 `lab.event/1`과 `analytics.event/2` 줄을 함께 seq 순서로(같은 seq는
  줄 순서, seq 없는 줄은 끝) 보입니다(그 전에는 `/1` 줄만 줄 순서로 보이고 `/2` 줄은 `not_listed`로 셌습니다). `/2` 줄의 참조는 화면에서만
  `/1`의 `refs` 모양(`runs`·`events`·`charts`·`data`·`context`·`resolves`·`other`)으로 보이고, 판정은 E의 참조 판정입니다. `/2` 기록이 핵심
  정보·열린 항목인지는 위 규칙에 더해 상태 재생(ADR-0006 6절)으로 정합니다: 철회·정정·충돌한 내용 기록(`withdrawn`·`superseded`·`conflict`)과
  닫힌 질문·할 일은 빠집니다. `workflow_feedback`은 `gap`과 같은 Workflow feedback이고, tag 없는 지표·분석 자산·게시 kind는 타임라인에 보입니다. kit 0.9.0의 구조화 지표는 C6의 기본 조회도 제공합니다.
- **참조의 읽기**: 화면(`analytics_status`·`/analytics status`·kit의 `status`, Workspace)은 `refs`를 고쳐 쓰지 않고 E의 참조 판정으로 보입니다. journal은 바이트로 읽어 LF로 나누고, 파싱하지 못한 줄은 `damaged`, 그 줄 뒤에 붙은 기록은 복구해 읽습니다. 같은 id의 줄이 여럿이면 줄마다 하나의 기록(`journal:<줄>`)입니다. 모르는 가족·버전·kind의 줄은 `unsupported`로 위치와 함께 셉니다(G).

`lab.event/1`(kit 0.8.0 전의 kit이 쓴 줄, 읽기만):

| 필드 | 뜻 |
|---|---|
| `seq`, `id`, `session` | 위와 같습니다(그 kit의 잠금은 `.lab/lock`) |
| `ts` | 로컬 시간대 ISO 8601 (밀리초) |
| `kind` | `project` `import` `run` `context` · `finding` `decision` `assumption` `question` `todo` `note` `gap` `resolve`. `gap`은 `workflow_feedback`과 같은 Workflow feedback입니다 |
| `actor` | `agent` `human` `system` `script` `test` 등. kit 0.7.0에서는 쓰는 진입점이 넘긴 작성 출처의 `actor`였습니다: kit CLI는 `AELIX_ANALYTICS_ACTOR`(없으면 `human`), 확장의 도구 `agent`, `/analytics` `human`, hook과 kit이 스스로 하는 맥락 동기화 `system`, run 밖 SDK `script` |
| `text` | 그 writer는 4,000자 뒤를 기록하지 않았습니다. 이를 알린 것은 모델 도구(`analytics_record`)와 `/analytics record`의 응답뿐이었습니다. kit 0.32.1부터 한 기록의 읽기(A2)가 글자 수 `text_chars`와, 꼭 4,000자인 글에 `text_truncated`의 `possibly`를 줍니다 |
| `refs` | `runs[]` `charts[]`(`script::chart-id`) `data[]` `events[]` `other[]` `context`(버전 파일명) `resolves`(이벤트 id). 그 writer는 짧은 차트 id(`region-revenue`)를 최근 버전의 `script.py::id`로 해석하고 나머지 미해석 이름을 `other[]`에 남겼으며, 목록을 이벤트당 24개(`MAX_EVENT_REFS`)로 잘랐습니다(전체 목록은 `run.json`) |

### C2. run (`runs/<id>/run.json`)

kit 0.8.0부터 이 kit이 쓰는 run 기록은 `analytics.run/2`([기록 schema](schemas/analytics-records.schema.json)의 `run_2`)이고, 그 전의
`lab.run/1`은 읽기만 합니다. 두 형식의 차이는 표 뒤에 있습니다.

| 필드 | 뜻 |
|---|---|
| `status` | `running` → `ok` `error` `timeout` `cancelled`. 기록 중 프로세스가 사라지면 읽을 때 `incomplete`로 보임 |
| `title`, `actor`, `actor_basis`, `means`, `session`, `started_at`, `ended_at`, `duration_s` | 작성 출처는 run을 시작한 진입점의 것(C1 "작성 출처") |
| `request_id` | 부른 쪽이 요청 id를 넘긴 run에만 있습니다. run의 응답(D)에는 늘 있습니다(넘긴 것, 없으면 kit이 만든 것) |
| `script` | `{path, sha256, snapshot}` — 실행한 바이트의 sha256과 스냅샷 경로 |
| `modules[]` | 실행 중 import된 프로젝트 안 `.py`의 `{path, sha256, snapshot}` |
| `inputs[]` | `{path, sha256, bytes, via[], external}` — `path`는 경로 정체성(E). sha256은 런타임 읽기면 **읽은 시점**, 정적 스캔·선언이면 run 시작 시점의 내용. `via`: `polars.*` `duckdb.*` `analytics.read` `analytics.scan` `analytics.sql` `scan` `declared`. `external`은 정체성이 프로젝트 밖(절대 경로)일 때만 참입니다: 밖을 가리키는 링크 아래의 파일과 밖을 가리키는 파일 링크는 거짓 |
| `outputs[]` | `{path, change: created/modified/deleted, bytes, sha256, rows?, schema?, via: analytics.save/diff, outside_data?}` — `path`는 경로 정체성, `outside_data`는 그것이 `data/`로 시작하지 않을 때. 실행 전후 상태의 비교는 관찰된 활동과 같은 `tree_state.py`이며(C22), kit 0.32.1(#171)부터 크기·mtime이 같고 정체성(`st_ino`)만 바뀐 파일도 `modified`로 바이트를 다시 읽어 해시하고(해시 캐시는 크기·mtime만 보아 바뀌기 전 바이트를 줄 수 있음), 뒤 walk가 나열했지만 stat하지 못한 파일은 지운 것으로 적지 않고 뺍니다. 정체성이 호출마다 달라지는 파일 시스템(일부 FUSE·네트워크 마운트)에서는 바뀌지 않은 파일도 출력으로 보입니다(한계) |
| `visualizations[]` | C3 |
| `error` | `{type, message, line, summary}` — `line`은 스크립트 안의 마지막 traceback 줄 |
| `finalize_errors` | 기록 단계(출력 수집·모듈 스냅샷·환경·journal·note·run 기록 등)에서 실패한 항목. run의 응답에 있고, 마지막 run 기록을 쓸 수 있으면 거기에도 있습니다 |
| `stdout`, `stderr` | 로그 파일 경로 |
| `env` | `{python, executable, platform, packages{}, uv_lock_sha256, kit_version, kit_sha256}` |
| `rerun_of`, `reproduction` | 재실행일 때. `reproduction = {of, verdict, inputs_same, visualizations{}, outputs{}}`. `rerun_of`·`of`는 다시 실행한 run의 전체 id입니다(줄여 쓴 run ID로 부른 재실행도, C1) |
| `warnings[]` | 기록 품질 경고 |

**두 형식**(kit 0.7.0부터 둘 다 읽고 kit 0.8.0부터 `/2`를 씀, [설계](design/RECORD-WRITER-AND-MIGRATION.md) 2.6절): `lab.run/1`과 다른 것은
Visualization이 `visualizations[]`(`/1`은 `charts[]`, C3), 재실행 비교가 `reproduction.visualizations`(`/1`은 `reproduction.charts`), `via`의 접두가
`analytics.`(`analytics.visualize`·`analytics.read`·`analytics.scan`·`analytics.sql`·`analytics.save`, `/1`은 `lab.chart`·`lab.read`·`lab.scan`·
`lab.sql`·`lab.save`)인 것과 필드 `actor_basis`·`means`·`request_id`입니다. 모든 소비자 — 읽기 모델, `status`, Visualization 목록, 재실행 비교,
Workspace, 확장의 run 응답과 PNG 첨부, 저장소 도구 — 는 두 형식을 `relations.run_visualizations`·`run_reproduction`의 같은 보기로 읽으므로, 한
프로젝트에 두 형식의 run이 섞여도(전환한 프로젝트에서 새로 한 run 등) 같은 Visualization 키의 버전이고, 재실행 비교는 두 형식 사이에서도 같은
id끼리 비교합니다. run 기록은 공통 writer(`Writer.write_run`)가 쓸 때마다 표식이 `analytics.project/2`인지 보고 아니면 쓰지 않습니다(D "표식 판정").

입력에서 제외: 정체성이 이 run 디렉터리(`runs/<id>/`)·`.venv/`·`.analytics/`(kit 0.8.0 전에는 `.lab/`) 아래인 파일(그 디렉터리가 링크이거나 다른 대소문자로 저장됐어도, E), 그리고 `via`가 `scan`뿐인데 이 run이 만들거나 바꾼 파일.

기록 상태(`recording_status`)는 실행 상태와 따로 읽습니다(ADR-0006 6): run.json이 아직 `running`이거나(`not_final`), journal에 완료 이벤트(그 run을 `refs.runs`에 담은 `kind=run` 이벤트)가 없거나(`no_completion_event`), `finalize_errors`가 있으면 `incomplete`와 사유입니다. `status`의 run 행과 텍스트(`recording incomplete (…)`), run 페이지의 안내가 보입니다. run.json이 없거나 파싱되지 않는 run은 지금처럼 `(run.json missing)` 행이고, 모르는 가족·버전의 run.json은 목록에 없이 `unsupported`로 셉니다.

### C3. Visualization 레코드 (run의 `visualizations[]`)

| 필드 | 뜻 |
|---|---|
| `visualization_id` | run 안에서 유일. 지정 id·제목의 ASCII slug, 알파벳이 없으면 `chart-<n>`(`lab.run/1`의 `charts[].id`) |
| `kind` | `matplotlib` `plotly` `altair` `html` `file` |
| `via` | `analytics.visualize`(`lab.run/1`은 `lab.chart`) `plt.show` `fig.show` `auto`(실행 끝에 열려 있던 그림) `file`(run 디렉터리에 직접 쓴 이미지·HTML) |
| `title`, `caption` | 제목이 없으면 그림에서 읽고, 그래도 없으면 id |
| `files` | `{png}` 또는 `{plotly}`(figure JSON) 또는 `{html}` 등, 프로젝트 상대 경로. kit이 쓰는 파일은 `runs/<id>/visualizations/`(`lab.run/1`은 `runs/<id>/charts/`) |
| `sha256` | 그림 파일의 sha256: kit이 저장한 파일, `file`이면 스크립트가 쓴 그 파일(`lab.run/1`에는 없음) |
| `data`, `data_rows`, `data_columns`, `data_sha256` | `analytics.visualize(data=…)`(kit 0.3.0 전 `chart`)로 저장한 플롯 데이터 parquet과 그 sha256(`data_sha256`은 `/2`만) |
| `line` | 스크립트에서 Visualization을 기록한 줄 |

Visualization의 정체성은 `run.script.path::visualization_id`(`lab.run/1`은 `::chart.id`, 같은 값이고 정체성도 같음, C2)입니다.

### C4. 가져오기 기록 (`data/imported/<name>.meta.json`)

`name, path, sha256, bytes, rows, columns[{name, dtype}], description, imported_at,
source{path, sha256, bytes, format, modified_at}`. `path`는 경로 정체성(E)이고, `source.path`는 원본의 실제 절대 경로입니다(kit 0.5.0부터
저장된 철자).

kit 0.8.0부터 이 kit이 쓰는 가져오기 기록은 `analytics.dataset/1`([기록 schema](schemas/analytics-records.schema.json)의 `dataset_1`,
`data/imported/<name>.meta.json`, `path`는 `data/imported/…`)이고 공통 writer(`Writer.write_dataset`)가 parquet 뒤, `import` 이벤트 앞에 씁니다.
그 전의 `lab.dataset/1`(`data/raw/<name>.meta.json`, 같은 필드)은 읽기만 합니다(kit 0.7.0부터 둘 다 읽음). 가족은 자리마다 하나라, `data/raw/`의 `analytics.dataset/1`과 `data/imported/`의 `lab.dataset/1`은
`unsupported`(`unknown_kind`)입니다. 데이터셋 목록의 디렉터리는 표식이 고릅니다([설계](design/RECORD-WRITER-AND-MIGRATION.md) 2.3절):
`analytics.json` 프로젝트는 `data/imported`(종류 `imported`) → `data/raw` → `data/derived` 순이고, 같은 이름이 `data/imported`와 `data/raw`에
있으면 view 이름은 `data/imported`가 먼저 받고 `status`가 그 사실을 적습니다(E "view 이름"). `lab.json` 프로젝트는 kit 0.7.0 전처럼 `data/raw`
→ `data/derived`이고, 거기의 `data/imported/`는 사람의 디렉터리라 데이터셋도 view도 되지 않습니다. 가져오기 기록의 읽기(기록 상태,
`source_revision`, run 뒤 경고의 가져온 원본)는 두 자리를 다 봅니다([설계](design/RECORD-WRITER-AND-MIGRATION.md) 5.3절). 그래서 `lab.json`
프로젝트의 `data/imported/`에 사람이 둔 `*.meta.json`도 기록으로 읽혀, `status`와 Workspace가 그것을 `unsupported`(가져오기 기록이 아닌 JSON,
예: `unknown_family`)나 `damaged`(JSON이 아닌 것, `unparsable`)로 적습니다(kit 0.7.0 전에는 읽지 않았습니다). 데이터셋 목록·view와 쓰기는
그 파일로 바뀌지 않습니다.

### C5. 보조 로그

보조 로그는 `.analytics/` 아래에 있습니다(kit 0.8.0 전과 `lab.json` 프로젝트는 `.lab/`. 화면은 두 곳을 함께 읽습니다).

- `.analytics/telemetry.jsonl`: `{ts, tool, ms, error, summary, flags[], session}` — `summary`는 bash 명령 앞 300자,
  write·edit·read 경로, `analytics_*` 주요 인자. `flags`: `python_via_bash`, `wrote_managed_path`. kit 0.32.1부터(#171, ADR-0015 OQ6) bash 명령은
  관찰된 활동과 같은 가림 규칙(C22)을 명령 전체에 적용한 뒤 앞 300자를 남깁니다(값의 닫는 따옴표가 어디에 있든). 256 KiB를 넘는 명령은
  요약 대신 `[not kept: N characters]`만 남깁니다. 그 전에 쓴 줄은
  고쳐 쓰지 않습니다(append-only). 새 템플릿의 `.gitignore`는 이 파일을 빼지 않으므로 그 전의 가리지 않은 명령은 git에 남아 있을 수 있습니다.
  bash 호출의 관찰을 건너뛰었거나 그 기록을 쓰지 못했으면 그 줄에 `observation_skipped`(사유: `busy` 등, C22)가 있습니다.
  `python_via_bash`는 Python(`python`·`uv run`·`pip`·`ipython`·`jupyter`)을 부르고 kit이 아닌 bash 명령입니다. kit 0.32.1부터(#170) 확장은 명령을
  POSIX 셸처럼 단순 명령으로 나눠(`;`·`&`·`|`·`(`·`)`·새 줄, 따옴표·이스케이프, 주석, here-document의 본문은 그것을 연 명령의 것, 리디렉션과
  그 대상은 낱말이 아님) kit 진입점을 부르는 단순 명령 — 프로그램 `analytics`(`bin/analytics` 등 경로 포함, 변수 대입·`env` 등과 `uv run`의 알려진
  옵션·`--` 뒤 포함), `python -m aelix_analytics`, `aelix_analytics`를 import하는 `python -c` — 을 빼고, 남은 글을 전처럼 글자로 판정합니다: 낱말
  `python` 등이 있고, `-m aelix_analytics`·문장 처음의 `import aelix_analytics`(F1, here-document 본문 포함)·`bin/analytics`가 없으면 붙습니다.
  그래서 `uv run analytics run …`, `uv run --project 'my project' analytics …`, `--title`에 `python`이 든 `analytics run`은 붙지 않고,
  `python a.py && analytics status`, `cd ~/analytics && python x.py`, 코드·주석·문자열·인자에 `analytics`가 든 Python에는 붙습니다.
  한계: 글자로 읽으므로 경로로 부른 Python(`.venv/bin/python x.py`)에는 붙지 않고, 인자 속 낱말 `python`(`echo python`, `grep -rn python src`,
  `which python`)과 `pip install`에는 붙습니다. 나누어 읽지 않고 명령 전체를 글자로 판정하는 경우 — 명령·프로세스 치환(`$(…)`, 백틱, `<(…)`),
  닫히지 않은 따옴표, 끝 줄이 없는 here-document, 32,768자를 넘는 명령 — 에는 kit 명령도 빼지 않으므로 kit 명령 안의 낱말 `python`에 붙을 수
  있습니다. `uv run`의 옵션 가운데 확장이 모르는 것(새 uv 옵션) 뒤의 `analytics`, `uvx`, 셸 함수·별칭으로 부른 kit은 kit으로 보지 않고,
  PowerShell 줄도 POSIX 셸처럼 읽습니다. 같은 판정이 bash 결과 끝의 안내를 정합니다(A의 `on("tool_result")`).
  `tool`은 실제로 불린 도구의 이름입니다(호스트 도구 `bash`·`read` 등 포함). 기록 종류처럼 닫힌 enum이 아니라 관측한 값이어서
  [ADR-0005](decisions/0005-names-first-storage-with-the-new-writer.md) 결정 2가 동결한 이름이 아닙니다. 그래서 kit 0.3.0부터 새 줄은
  `analytics_*`이고, 이전 세션의 줄은 `lab_*` 그대로 남습니다. 리포트의 도구 사용표는 두 이름을 각각 셉니다. 둘을 같은 도구로
  묶을지는 읽기 모델(#12)이 정합니다.
- `.analytics/queries.jsonl`: `{ts, sql, rows, truncated, tables[], error?}`.
- `.analytics/context/<YYYYMMDD-HHMMSS-ffffff>_<sha256 12자>.md`: CONTEXT.md 전체 사본(바이트 그대로). 새 버전마다 `context` 이벤트를 남기며 그
  글은 첫 버전이 `CONTEXT.md recorded`, 줄 끝만 바뀐 버전이 `CONTEXT.md line endings changed`(kit 0.4.0부터: 직전 버전 바이트의 sha256이 새
  바이트의 줄 끝 변형 — E의 `line_endings_only`와 같은 규칙 — 중 하나와 같을 때), 그 밖에는 `CONTEXT.md updated (+추가 -삭제 lines)`입니다.
  kit 0.8.0부터 그 이벤트는 버전을 `context_version` 참조(`about`·`observed`·`author`, 바이트의 sha256)로 가리키고, 버전과 이벤트를 같은 journal
  잠금 안에서 씁니다. 직전 버전은 `.analytics/context/`와 `.lab/context/`의 마지막 것이라, 전환 직후 같은 CONTEXT.md는 새 버전이 되지 않습니다.

### C6. 지표 정의·현재 초점·명시적 관측 (kit 0.9.0)

[ADR-0011](decisions/0011-metric-focus-and-observation-contract.md)의 M0·최소 M1입니다. 세 kind는 기존 `analytics.event/2`의
`details.contract`로 `metric_definition/1`·`analysis_focus/1`·`metric_observation/1`을 구별합니다. 각각의 입력 필드는 ADR 4–6절,
기계 스키마는 `metric_definition_details`·`analysis_focus_details`·`metric_observation_details`입니다. 새 기록 전에는 잠금 안에서
`min_writer_version`을 0.9.0으로 올립니다. 기존 /1·tag 없는 /2를 고쳐 쓰거나 구조화 기록으로 추정하지 않습니다.

- 정의는 Unicode metric ID와 정확한 이벤트 버전을 구별합니다. draft·빈 정의·여러 지표·역할을 허용하며 자유 실행에는 등록이 필요하지 않습니다.
  수정은 같은 ID의 current `previous_definition`에, 파생은 다른 ID의 정확한 이전 정의들에 연결합니다. 부모가 나중에 바뀌어도 과거 파생과 관측은 원래 버전입니다.
- 초점은 목적·질문·작업 의도·다음 확인·미정 사항·변경 이유와 정확한 정의/역할 묶음입니다. 변경은 current `previous_focus`를 명시합니다.
  run은 시작할 때의 초점·조회 기준 seq를 `analysis_focus`에 보존합니다. 실행 중 초점이 바뀌어도 다시 결박하지 않습니다. 없거나 모호하면 실행은 계속되고 상태를 남깁니다.
- 관측은 정확한 정의·run·scope·JSON result(큰 결과는 null과 output/Visualization `result_ref`)·재계산 이유를 명시합니다. `recomputed_from`은 같은 정의의 이전 관측입니다.
  result_ref의 경로/Visualization과 선택적으로 준 digest는 실제 append에서 기록된 run 버전과 일치해야 합니다. 현재 파일 변경 판정과 구별합니다.
  코드 스냅샷과 기록된 입력 참조를 연결하고 capture의 observed/declared/inferred 근거를 구별합니다. 이는 run 전체와 결과 선언의 연결이며 함수 수준 데이터 계보를 보장하지 않습니다.
  읽기는 `execution_status`·`recording_status`·`calculation_check=unverified`를 따로 제공합니다. 실패·취소 run에서 선언한 값을 실행 성공이나 수학적 검증으로 올리지 않습니다.
- 구조화 details가 상태 변경 관계의 정본입니다. caller가 추가한 supersedes/updates/resolves를 거절하며, 잘못된 payload는 `bad_metric_record`,
  누락·중복·wrong-kind/ID·장래 대상은 `metric_reference`, 이미 바뀐 수정 대상은 `state_conflict`입니다. 부수 효과 전과 잠금 안에서 확인합니다.
  읽기의 상태 재생도 malformed/미지원 tag·details와 일치하지 않는 상태 변경 관계를 적용하지 않고 invalid로 남깁니다. 기존 tag 없는 기록의 재생은 그대로입니다.
- `core.metric_records(project)`는 모든 원래 정의/초점/관측 버전과 상태·참조 판정을 재구성합니다. status JSON은 각 목록의 최근 16개(기본 limit 8),
  전체 counts/omitted/read_more를 제공하며 현재 초점은 별도로 유지합니다. status/context의 초점 텍스트는 필드당 240자·지표 8개·미정 4개까지이며 전체는 journal에서 읽습니다.
  CONTEXT.md를 자동으로 수정하지 않습니다. 상세 검색/checkpoint/관계 UI는 #15·#16·#18의 범위입니다.

SDK `analytics.record(kind, text, *, refs=(), details=None)`는 run 밖에서 작성된 event/request ID를, run 안에서 `pending=true`와 run ID를 반환합니다.
run 안의 관측은 run_id를 생략하면 현재 run으로 채우고, payload·refs의 JSON 사본을 완료 이벤트 뒤에 씁니다. 최종 쓰기 오류는 run의 finalize_errors이며
관측이 성공했다는 응답이 아닙니다. 향후 결과 파일은 SDK의 명시적 pending precheck에서만 허용하고 최종 쓰기 때 membership/digest를 다시 검사합니다.
나중에 capture한 입력들이 관측 줄을 늘려 상한을 넘으면 최종 쓰기도 거절됩니다.
`/analytics record`의 JSON 옵션은 명시적으로 인용한 text 바로 뒤에 둡니다: `record <kind> 'quoted text' --details-json '<JSON>'`.
기존 자유 본문의 옵션 언급·따옴표·apostrophe는 그대로 저장합니다.
실제 계산식 검증·추가 모델 호출·외부 semantic engine은 구현하지 않았습니다.

### C7. 분석 자산의 후보·검사·명시적 등록 (kit 0.10.0, #17 B3-a)

Analysis asset는 계산 구현 또는 사용 절차이며 Asset candidate는 그 정확한 후보 버전, Asset suggestion은 정책 판정/요청으로 돌려준 안내입니다.
과거 `reuse_proposal`·`reuse_notification`·`reuse_mode`와 `proposal_id`는 원래 바이트·종류·키·참조 그대로 읽습니다.
새 입력 별칭으로 받지 않으며 새 이름을 안내합니다. 새 기록의 logical ID는 `asset_id`, 버전은 후보 이벤트 ID이고 typed ref는
`asset_candidate` + `asset_id` + `event_id`입니다. 후보 파일·코드를 기록하기 전에 kit floor를 0.10.0으로 올립니다.

- 공개 기록은 `asset_candidate`·`asset_check`·`asset_effect`, `details.contract=analysis_asset/1`입니다.
  공통 Writer가 값·정확한 대상·생성된 관계를 첫 부수 효과 전과 잠금 안에서 확인합니다. caller의 `supersedes`·`updates`·`resolves`와
  예약 `about`·`uses`는 거절합니다. `previous_event_id`·검사 run/code·후보 대상에서 Writer가 관계를 만듭니다.
  새 후보 버전은 proposed부터 시작하며 이전 버전의 검사·등록을 옮겨 붙이지 않습니다. malformed/unknown-tag 자산 줄은 보존하지만 상태 전이·점수 근거에서 제외합니다.
- module/function은 보존 code snapshot 한 파일, package는 코드 entry를 포함하는 명시적 files bundle, skill은 SKILL.md를 포함한 bundle입니다.
  skill-only 후보에 Python 구현을 요구하지 않습니다. 검사 스크립트 `check_code`는 산출물과 별개이며 실제 검사 run의 보존 snapshot입니다.
  산출물 버전 digest, 검사 run이 관측한 각 파일 버전, result=passed/failed, 별도 입력·경계 표시는 각각 보존합니다. run의 ok만으로 검사를 통과하지 않습니다.
- proposed → trial에는 확인 가능한 산출물, 입력·출력 계약·다음 검사가 필요합니다. trial → validated에는 같은 후보/bundle의 성공 사례,
  다른 입력 집합, boundary=true의 통과 검사가 필요합니다. 한 검사가 여러 요건을 충족할 수 있습니다. 결과 선언은 출처 기록이며 진실성 인증이 아닙니다.
- `assets update`·SDK `update_asset`은 상태와 demand/identity/reason_items를 공통 경로로 씁니다. generic Writer.update의 자산 전이는
  `asset_update_required`(registered는 `registration_required`)이며 승격 근거·거절 시점의 점수·근거·읽기 기준을 건너뛰지 못합니다.
- `assets register EVENT --name NAME`·SDK `register_asset`은 validated 버전만 선택적으로 복사합니다. 후보 바이트는
  `assets/candidates/<asset_id>/<event_id>/`에 보존하고 목적지는 module/function의 `lib/<name>.py`, package의 `lib/<name>/`,
  skill의 **프로젝트** `.aelix/skills/<name>/`입니다. 전역·프로젝트 밖·link/junction·특수 파일은 받지 않습니다. 목적지는 덮어쓰지 않습니다.
  등록 이벤트는 원본·목적지·파일별 hash·검사 이벤트·loader 범위를 담으며 등록은 실행·함수 호출 계보의 인증이 아닙니다.
- copy와 journal은 하나의 파일시스템 transaction이 아닙니다. `.analytics/asset-registrations/<registration_id>/receipt.json`은 내부 복구 형식
  `analytics.asset_registration/1`이며 prepared → published → recorded로 진행합니다. **배타적 게시 뒤** 쓴 published receipt와
  대상/후보/파일 hash가 일치할 때만 미기록 등록을 이어 씁니다. receipt 없는 동일 바이트 목적지는 registration_exists입니다.
  게시 직후 receipt 쓰기 전에 종료한 경우는 자동 복구하지 않습니다. journal 실패는 registration_incomplete·recorded=false이고
  canonical journal 성공 뒤 private receipt 갱신만 실패하면 registered=true와 경고입니다.
- stdlib CLI/SDK는 loader_discovery=not_run을 그대로 보입니다. host가 explicit project-dir loader port를 제공해 발견했을 때만 pass이며,
  이는 실제 파일 등록·계산 실행과 별개입니다. Aelix를 stdlib 응용 기능의 필수 의존성으로 더하지 않았습니다.
- `assets list/show`는 모델·이벤트·등록 없이 읽습니다. show는 후보 버전·검사·효과·상태·등록 이력과 source refs를 함께 제공합니다.
  `assets review [ID]`·SDK `review_assets`는 명시적 요청이며 모델을 호출하지 않고 returned 후보의 requested 알림을 kit이 씁니다.
  알림·거절·보류의 기준은 as_of_seq와 context_version(미확인 null)입니다. 기본 맥락 블록에 후보 목록이나 검토 지침을 넣지 않습니다.

점수는 [구현 계약](design/ANALYSIS-ASSETS.md) §4의 결정적 술어이며 ProposalPolicy를 교체해도 같은 항목별 값을 내야 합니다.
검사·코드·관측 참조는 확정 연결만 씁니다. 사람의 반복 필요 표시는 actor=human만 셈하며, 출처 표시는 신원 인증이 아닙니다.
명시적인 사용 run은 선택 `used_in`의 정확한 run refs로 `uses`를 생성합니다. 출처의 단순 인용·산출물 생성만으로 사용을 세지 않습니다.
독립 사용은 실제 script/module 경로·hash 관측 또는 이 uses 연결, ok, rerun이 아닌 서로 다른(script,input hash집합)입니다.

C7의 최초 버전은 B3-a의 0.10.0입니다. 프로젝트 모드·자동 CLI 발행은 다음 C8, 세션·Aelix 맥락·Workspace 자산 상세·Q11은 B3-c 범위입니다.

### C8. 프로젝트 모드와 결정적 자동 제안 (kit 0.12.0, #17 B3-b)

`analytics assets mode on_demand|always_on`·SDK `set_asset_mode(mode)`는 human 출처만 받습니다. CLI는 프로젝트 범위만 지원합니다.
새 mode/automatic 기록과 거절·보류의 `suggestion_history=analysis_assets.suggestions/1` 요구조건 snapshot 전에 표식 floor를 0.12.0으로 올립니다.
후보·검사·효과·requested 알림의 최초 floor 0.10.0과 지표 floor 0.9.0은 바뀌지 않습니다.

`analytics.json.asset_suggestions`의 기본값은 다음과 같습니다. 없는 키는 이 값으로 읽으며 marker의 다른 필드는 보존합니다.

```json
{"mode":"on_demand","min_score":8,"cooldown_hours":24,
 "measurement_targets":{"input_tokens_per_review":1024,"output_tokens_per_review":256}}
```

min_score는 정수 0..10, cooldown_hours는 finite 숫자 24 이상, 측정 목표는 finite 비음수이며 bool은 숫자가 아닙니다.
측정 목표는 허용/절단 기준이 아닙니다. 잘못된 설정은 settings_errors로 보이며 자동 발행을 멈춥니다.
과거 reuse_proposals/skill_proposals 키는 legacy_asset_settings이며 새 키를 안내합니다. 키를 자동 변환하거나 삭제하지 않습니다.
모드 명령은 journal lock 안에서 human asset_mode와 원하는 설정 snapshot을 먼저 기록하고 marker를 갱신합니다.
marker 갱신 실패는 asset_mode_incomplete입니다. 상태가 event와 다르면 자동 발행하지 않으며 같은 명령을 다시 실행하면 중복 이벤트 없이 marker를 맞춥니다.

자동 발행 경계는 **사람의 일반 텍스트 overview**(`analytics --text status`)입니다. JSON status·SDK status·agent-origin CLI,
모든 records/relations/context 상세 페이지(사람 --text 포함)·context·목록·query/import/run/error에서는 발행하지 않습니다.
기본 on_demand와 끈 모드는 자동 점수 평가도 하지 않습니다. 읽기 상태의 pending은 이미 저장한 미응답 알림이며 읽어도 창을 소비하지 않습니다.
거절·보류·등록·deprecated 응답을 기록하면 해당 후보의 앞선 알림은 pending에서 빠집니다. 모드를 꺼도 이력과 pending은 남습니다.

발행 경계에서 journal lock으로 marker·후보·확정 근거·현재 파일 hash·선택 이력·시간을 다시 확인합니다.
같은 logical asset ID의 모든 버전, 확인된 duplicate_of/merged_into/derived_from만 같은 그룹으로 셉니다. 과거 proposal_id는 별도 namespace이고
명시적인 정확한 연결이 있을 때만 그룹을 합칩니다. 다른 프로젝트·모호한 대상·잘못된 링크는 그룹을 합치지 않습니다.
이전 알림보다 새 확정 근거가 있고 점수 항목 또는 알려진 source/identity 요구조건이 개선되어야 다시 알립니다.
거절·보류는 기록한 사유 항목도 개선되어야 하며 사유 항목이 없으면 요청 검토로만 보입니다. 과거 snapshot에 없는 boolean 요구조건은 개선으로 추정하지 않습니다.
문구 변경·같은 근거 재인용·다른 후보 버전 검사·단순 rerun은 새 점수 근거가 아닙니다.
다른 그룹의 앞선 알림/선택 근거에 전부 포함된 후보는 duplicate_suspicion으로 억제하며 명시적 review에서 이를 표시합니다.

최고 점수 1개를 고르고 동점이면 처음 실제 문턱을 넘은 seq, asset_id 순서입니다. prefix 판정은 Journal.through/ReadModel.through를 써
뒤에 완료한 run·검사·효과를 과거 문턱에 붙이지 않습니다. 보존 파일의 존재/hash는 지금 검사하며 과거 파일 snapshot을 주장하지 않습니다.
판정은 발행 경계에서 원본을 다시 계산합니다. 별도 지속 cache가 없고 cache 삭제·새 프로세스로 이력/창을 초기화할 수 없습니다.
전체 관련 prefix를 읽는 비용은 기록 크기와 후보 수에 따라 늘며 큰 프로젝트의 증분 사전 판정 최적화는 별도 성능 범위입니다.

같은 프로젝트의 마지막 automatic asset/reuse_notification 시각부터 최소 cooldown_hours가 지나야 다음 1개를 발행합니다.
요청 알림은 이 창을 소비하지 않습니다. aware timestamp를 UTC로 비교하고 과거 자동 이력이 잘못된 시각이면 malformed_automatic_history,
현재 시각이 마지막 자동 이벤트보다 이르면 clock_backwards로 멈춥니다. 창 만료 뒤에는 새 seq가 없어도 대기 후보를 다시 판정합니다.
후보·모드·알림·자산 상태/정체성 이력의 ID/seq를 확정할 수 없거나 ID가 여러 줄에 겹치면 ambiguous_asset_history로 자동 판정을 멈춥니다.
어느 발생분도 임의로 선택하지 않으며 원본 줄을 그대로 보존합니다. 창 만료나 새 프로세스로 불확실한 이력을 초기화하지 않습니다.
automatic 이벤트 append가 성공한 뒤 새 제안 출력을 반환합니다. 두 프로세스가 동시에 진입해도 새 이벤트/발행 출력은 하나이며,
출력 실패도 창을 소비하고 저장된 알림은 pending에서 조회합니다. pending의 반복 조회는 새 발행이 아닙니다.

Aelix 세션과 맥락 발행은 C9에서 추가합니다. C8의 CLI/project mode 최초 floor는 0.12.0으로 유지합니다.

### C9. Aelix 세션·맥락과 Workspace 분석 자산 (kit 0.13.0, #17 B3-c)

사람의 `/analytics assets mode MODE --scope session`은 현재 command context가 준 세션 파일을 필요로 합니다.
현재 파일을 얻지 못하면 `asset_session_required`이며 이전 STATE의 세션으로 쓰지 않습니다. 현재 세션의 마지막 유효 human·command
asset_mode가 프로젝트 설정에 우선합니다. mode·scope·details.session과 최상위 session이 함께 일치해야 적용합니다.
reload/resume은 같은 파일의 기록을 읽고, 새 파일의 new/fork은 프로젝트 모드를 따릅니다. CLI·SDK 모드 선택은 project 범위입니다.
현재 세션 조회가 실패하면 프로젝트 모드를 자동 허가로 대신 쓰지 않습니다. 호스트의 사전 판정·자동 발행을 건너뛰고 기존 맥락/상태 읽기는 유지합니다.
각 hook/사람 상태 callback은 진입 시 얻은 작성 출처·세션을 그 호출의 sync/publication에 전달하며 await 뒤의 전역 STATE로 바꾸지 않습니다.
session 모드 이벤트와 Aelix context/status automatic 이벤트는 최초 floor 0.13.0입니다. 기존 C6/C7/C8 floor를 올리지 않습니다.

`/analytics assets list|show|review|update|register`는 공통 자산 응용 기능을 씁니다. review는 requested 기록이며 자동 창을 소비하지 않습니다.
update는 `EVENT --expected STATE --to STATE --reason TEXT [--details-json JSON]`, register는 `EVENT --name NAME`입니다.
등록은 명시적 사람 선택이며 Aelix의 loader 발견 확인도 프로젝트 목적지 하나만 검사합니다.

before_agent_start는 현재 세션을 새로 얻고 맥락 읽기에 성공한 뒤에만 자동 발행합니다. on_demand는 기존 맥락 블록과 같고 후보 목록·
SKILL 본문·검토 지침을 더하지 않습니다. always_on의 새 알림은 짧은 제목·사유·근거 ID와
`Relay this suggestion; review only when the user requests it.`를 더합니다. 저장 surface는 aelix_context이며 사람이 봤다는 기록이 아닙니다.
일반 사람 `/analytics status`의 surface는 aelix_command_status입니다. CLI와 같은 journal 잠금·프로젝트 롤링 창을 쓰므로 함께 하나만
발행할 수 있습니다. 맥락/overview 읽기 오류·잘못된 상세 인자는 발행 전에 거절합니다. 출력 실패는 기록된 창을 소비하며 pending에 남습니다.
모델 도구·JSON·agent CLI·상세 status·Workspace는 자동 발행하지 않습니다. 추가 model tool 수는 0입니다.

agent_end는 현재 세션의 유효 상시 모드에서 사전 판정만 합니다. `.analytics/cache/asset-progress.json`은 source_revision·as_of_seq·
설정·세션 기준과 eligible/suppressed 통계, window_allowed만 보존합니다. 후보 본문·등록 명령을 저장하지 않고 발행 허가로 쓰지 않습니다.
같은 기준은 재사용하고, 원본/완료 run/설정·세션이 달라지거나 창이 닫혔다가 만료되면 다시 계산합니다. cache 삭제/새 프로세스도 이력과 창을
초기화하지 않습니다. 판정과 prefix replay의 비용은 데이터 크기에 따라 늘며 hook 지연 상한은 측정하지 않았습니다.
hook은 새 턴·모델·send_message·UI notify를 시작하지 않습니다. 기존 Workspace 렌더 예약은 유지합니다.

Workspace Analysis assets 탭은 같은 read basis에서 후보 버전·현재 상태·저장된 score snapshot·미응답 알림과 canonical journal 참조를
보입니다. 새 판정·실행·등록·발행을 시작하지 않습니다. 과거 reuse_* kind/proposal_id와 authored 내용은 raw 필드와 발생분 링크로 보존합니다.
저장 score 선택은 보통의 append 순서에서 최신 snapshot입니다. 외부에서 유효한 journal 줄의 물리 순서를 바꾸면 이전 score snapshot을 선택할 수
있습니다(P3 기록된 한계). 원본/전체 timeline은 보존되며 여기서 원본을 다시 쓰거나 점수를 재판정하지 않습니다.
Q11은 `tools/asset_host_eval.py`가 실제 여섯 도구 정의/description/schema와 합성 skill 후보의 요청 시/상시/다음 턴 맥락을 비교합니다.
UTF-8 bytes와 등록된 파일 hash가 일치하는 tokenizer tokens만 계측하며 목표 초과·not_measured를 그대로 보고합니다.
실제 모델의 review 비용·출력·지연, provider framing, 사람이 본 여부는 이 model-free 검증에서 측정하지 않습니다.

### C10. 분석 checkpoint와 결정적 인계 (kit 0.14.0, #16)

공통 writer는 `analytics.event/2`, `kind=checkpoint`, `details.contract=analysis_checkpoint/1`을 씁니다.
최초 쓰기 전 journal 잠금 안에서 floor를 0.14.0으로 올립니다. 지표0.9·기본 자산0.10·automatic0.12·호스트0.13 floor는 그대로입니다.
`text`는 authored 원문 또는 kit의 결정적 ID/종류/당시 상태 표현이고, 작성 방식은 Origin의 actor/actor_basis/means/session과 별개입니다.
`details`에는 `as_of_seq`, 정확한 `context_version` 또는 명시적 null, `from_seq`, `summary_source`, 구조화 `summary`,
`omitted`, `journal_basis`(reader_format·포함 구간의 원래 줄/바이트 prefix_revision)을 남깁니다. 전체 schema는
[기록 schema](schemas/analytics-records.schema.json)의 analysis_checkpoint_details이고 채택 근거는 [ADR-0012](decisions/0012-checkpoint-and-handoff.md)입니다.

summary의 goal/초점/지표/발견/변경/열린 question·todo/명시적 next_actions는 선택된 범위입니다. 미래·잘못된 종류·공유 ID·
닫힌 질문/todo·CONTEXT/완료 근거가 기준 뒤인 참조는 거절합니다. checkpoint는 다른 기록을 supersedes/updates/resolves하지 않습니다.
현재 요청만 CONTEXT를 기존 경로로 동기화하고 정확한 버전/digest를 결박합니다. 역사 요청은 당시 context_version 또는 명시적 null을
함께 받고 현재 CONTEXT를 빌리지 않습니다. 잠금 안에서 prefix/선택/참조/표식을 다시 판정하며 이전 구간 편집은 checkpoint_basis_changed입니다.
뒤의 append는 원래 basis를 유지합니다. context 동기화와 checkpoint는 여러 파일의 transaction이 아니므로 동기화 뒤 실패의 context_synced 부분 효과를 답합니다.
본문/한 줄은 C1의 전체 저장 또는 거절이며 목록은 기본8·1–100개를 선택하고 omitted/count/reason/read_more를 남깁니다.

`analytics status --part context`·같은 SDK/tool part와 context 블록은 가장 최근 checkpoint의 ID/basis/평가/후속 위치를 보입니다.
확인 필요·generic·invalid·미지원인 최신 checkpoint를 오래된 것으로 조용히 대체하지 않습니다. `--part records --id eN`은 원문/details의 전체 필드를,
`--part context --id eN`은 checkpoint의 기준 뒤 후속 기록 페이지를 읽습니다. 후속 cursor/read_more는 현재 읽기의 포함 상한과 prefix에 결박되며
그 as_of_seq로 이어 읽으면 append 뒤에도 같은 페이지를 잇고, 보존 구간 편집은 stale_cursor입니다. 읽는 중 변화는 A2의 retry/updating입니다.
읽기는 CONTEXT를 동기화하거나 journal/제안 창을 바꾸지 않으며 저장되지 않은 CONTEXT 편집은 context_pending으로 구별합니다.

needs_review는 선택한 판단의 적용된 정정/철회/복원·question/todo 닫힘/재개·정의/초점 교체, 참조의 missing/changed/미확인과 prefix 변경을 나타냅니다.
닫힘→재개처럼 최종 상태가 같아도 중간 변화 ID/이유를 유지하며, 무관한 todo 갱신은 updates_available만입니다.
updates_available은 checkpoint 자체를 뺀 basis 뒤 기록입니다. 무관한 append는 false/true, 선택 정정은 true/true, append 없이 근거 유실은 true/false입니다.
평가할 수 없는 값은 null과 qualification이며 false로 바꾸지 않습니다. generic 기존 checkpoint·미래 태그·손상/미지원 원장은 원문을 보존합니다.
현재 보존 파일의 가용성/해시는 지금의 판정이고 과거 journal/완료 판단과 별개입니다. needs_review=false는 선택한 기계적 변화 없음이며
자유 문장의 진실·통계적 검사·결론 검토가 끝났다는 뜻이 아닙니다.

현재 편의 작성에 이미 기록된 CONTEXT 파일 이름을 추가 ref로 주는 경우 preflight의 null-context 기준으로 거절되는 입력 경계가 있습니다.
정확한 context refs는 완전한 tagged payload 또는 as_of_seq/context_version을 함께 지정한 역사 경로로 작성합니다(비차단 후속 관찰).

SDK의 진행 중 checkpoint는 call-time basis/refs/details를 복사한 private pending payload이고 성공 append가 아닙니다.
checkpoint에만 암묵적 진행 run 근거를 붙이지 않으며 Origin과 private/응답 run_id는 유지합니다. 명시한 미완료/기준 뒤 run 근거는
완료 시 checkpoint_reference로 거절하고 finalize_errors에 남깁니다. 그 run의 나중 완료를 당시 요약의 근거로 올리지 않습니다.
기본 읽기/결정적 생성에는 모델 호출이 없고 model tool은 기존6개 그대로입니다. 합성 Origin 교대·설치/host 검증은 실제 모델/사람 Q17 성공이 아닙니다.

### C11. 선택 버전 관계와 Workspace 복귀 (kit 0.15.0, #18)

Workspace의 `Insights`는 발견·결정·가정을 구별하고, Analysis assets는 기존의 저장된 후보·판정·제안만 읽습니다.
각 항목의 관계 링크 하나(`Relations N`, 관계가 없는 기록은 `Open`. kit 0.15.0의 `Evidence`·`Related items`·`History`를 kit 0.17.0에서 합침, C13)는 정확한 선택 정체성의 정적 관계 페이지로 연결됩니다.
관계 행은 `ReadModel.reference_neighborhood`에서 CLI·SDK 제한 조회와 함께 선택하며, 같은 `source_revision`·`as_of_seq`·참조 판단을 사용합니다.
버전 없는 이름·누락·변경·복수 후보·미확인은 그대로 표시하고 최신 버전으로 결박하지 않습니다. `View latest version`이나
`View current data`는 별도 선택입니다. 데이터 관측의 query identity도 현재 제한 조회의 정체성을 따르며 세부 role/path/hash는
관계 판단 원문에 있습니다. run 수준의 참조·첨부 표는 행·함수 수준 계보나 결론 검증으로 승격하지 않습니다.

선택 항목의 1-hop 참조를 incoming/selected/outgoing DOM 상자와 보조 SVG 선으로 보여 주고, 텍스트 목록에 방향·종류·basis·
state·version_binding·confirmed·원본 위치와 판단 원문을 함께 적습니다(kit 0.17.0부터 방향별 묶음과 관계마다의 Details, C13). 관계 페이지 하나는 18개 관계와 선택 상자를 표시합니다.
전체 수·페이지 밖 수·다음/이전 링크를 유지하며 방향 필터는 해당 페이지의 범위입니다. 참조가 없다는 것이 관계가 없다는 증명은 아닙니다.
첫 index의 Timeline·Insights·Runs·Data·Workflow feedback은 최대 50개, Visualization gallery는 20개이며 나머지는 정적 목록 페이지로 연결됩니다.
현재 CONTEXT·Analysis assets의 기존 전체 표시와 개별 기록의 원문은 이 목록 상한과 구별합니다. 재생성은 전체 기록을 읽고 정적 페이지를 만듭니다.

JavaScript는 URL의 작은 `ws` 상태에 section·관계 페이지의 방향 필터·retired 선택·선택 정체성·원래 카드/상대 스크롤 위치·읽기 기준을 저장합니다.
목록의 종류 필터는 kit 0.17.0부터 종류별 목록 페이지로 가는 링크입니다(C13).
브라우저 history와 storage는 보조 수단입니다. 상세의 돌아가기 링크(kit 0.17.0부터 돌아갈 곳의 이름, C13)와 Back/Forward가 같은 원점 상태를 사용합니다.
복귀 대상은 생성된 Workspace HTML 경로로 제한하고, 잘못된 상태·원래 카드 소멸·바뀐 source 기준은 알림으로 표시합니다.
이 상태는 새 기록을 쓰거나 모델을 부르지 않습니다. JavaScript가 없어도 링크·관계 목록·페이지 연결로 내용을 읽습니다.
필터·관계 탐색에 fetch·CDN·로컬 서버를 요구하지 않습니다. 기존 auto-reload는 로컬 `assets/build.js`를 script로 읽습니다.

관계 페이지는 모든 화면 폭에서 선택 버전·텍스트 관계 목록을 긴 기록 원문보다 먼저 두며, 구역의 화면 순서와 DOM·focus 순서가 같습니다.
넓은 그래프는 열이 들어가는 화면에서만 스크립트가 펼치고, 작은 화면과 JavaScript가 없을 때는 접힌 disclosure입니다.
상태 알림은 닫기 버튼이나 Escape로 닫을 때까지 화면에 남고, anchor 대상은 고정 상단 막대 아래에 놓입니다. native scroll·링크·disclosure·
가시적인 focus·Escape 복귀·reset과 reduced-motion 경로를 제공하며 essential 값을 hover/color만으로 표현하지 않습니다.
[소유자 화면 QA](design/WORKSPACE-HUMAN-QA.md)는 실제 file URL·키보드·모바일·기록 규모 확인을 요구합니다.
생성 HTML·Node의 mock DOM/history 시험은 실제 화면 QA가 아니며, 미실행은 `not_run`입니다. Q6/Q9 출시 통과를 여기서 선언하지 않습니다.
기록 형식·Report 저장·새 도구·등록·게시 계약은 바꾸지 않습니다.

From an index or continuation list, selecting a card creates a new origin at that actual page/card/filter. Detail descendants retain the single origin without recursive state. Chart continuation pages retain the retired control/state and reveal an explicitly selected retired card. A saved state for another page is qualified and discarded while the current page initializes a usable fallback. Every Data detail is generated/refreshed beyond the initial list limit; old Overview items link to an emitted exact record target.

### C12. Workspace 화면 언어 (kit 0.16.0, #96)

Workspace의 kit 문구(탭·제목·배지·버튼·빈 화면·안내·tooltip·aria-label·알림·문서 제목의 kit 부분)는 message key 카탈로그에서 옵니다.
`src/aelix_analytics/assets/i18n/en.json`이 원본이고 `ko.json`이 한국어입니다. 한국어에 없는 key는 영어로 보이고 그 요소에 `lang="en"`이 붙습니다.
속성(title·aria-label·placeholder)은 언어를 따로 적을 수 없으므로, 속성에 쓰는 key는 모두 번역합니다(시험으로 확인).

- **생성 HTML**: 지금처럼 영어이고 `<html lang="en">`입니다. 바꿀 수 있는 문구는 `<k-w>` 요소입니다. HTML이 모르는 요소라 스타일이 없는
  inline 요소이고, 스크립트가 없어도 같은 글로 읽힙니다.
  - 값이 없고 영어 글로 번역 하나를 가리키는 문구는 key 없이 `<k-w>Evidence</k-w>`로 쓰고, 스크립트가 영어 글로 key를 찾습니다.
  - 그 밖의 문구는 `k`(key)와 `a`(수와 kit의 값, 작은따옴표 안의 JSON)를 가집니다: `<k-w k="…" a='{"n":3}'>`.
  - 속성은 `data-i18n-title`·`data-i18n-aria-label`·`data-i18n-placeholder`를 가집니다. 문구와 같은 규칙으로 값 없이 표시만 하거나 key(와 `…-args`)를 적습니다.
    스크립트가 넣는 문구는 `data-i18n`을 가집니다.
  - 생성기는 두 카탈로그와 runtime을
  `workspace/assets/i18n.js`(전역 `AnalyticsI18n`) 하나로 쓰고, 페이지는 `<head>`에서 그것을 `<script src>`로 읽습니다. fetch·서버가 없어도 `file://`에서 동작합니다.
  카탈로그가 바뀌면 Workspace 지문이 바뀌어 다시 그립니다.
- **언어 선택**: 상단 막대의 메뉴(`Language · 화면 언어`, 선택지 `English`·`한국어`)는 스크립트가 만듭니다. JavaScript가 없으면 메뉴가 없고 모든 화면이 영어입니다.
  보이는 언어는 동작하는 브라우저 저장소의 선택(localStorage `analytics-language`), 없으면 URL `ws` 상태의 `lang`, 둘 다 없으면 `en`입니다.
  URL 상태는 `en`이 아닐 때만 `lang`을 싣고, 링크·돌아가기 링크·Escape·`Reset view`가 지금 언어를 이어 갑니다. back-forward cache에서 다시
  보이거나 다른 탭에서 언어를 바꾸면 저장된 선택을 따릅니다. 저장소가 막힌 페이지의 브라우저 Back은 그 history 항목의 언어로 보입니다.
- **바뀌지 않는 것**: 사람·에이전트·스크립트가 쓴 글(`lang=""` 요소, 메시지 값으로 넘기지 않음), 화면에 원문으로 적는 저장 값(관계 페이지의
  기록 종류, 관계 판정의 JSON과 저장된 기록 JSON), 경로·ID·URL·anchor, 코드, CLI·SDK·모델 도구의 출력, 기록 형식.
  프로젝트 기본 언어는 영어이고 프로젝트별 설정은 없습니다(2026-10-15 소유자 결정, #95).
- **이름표로 보이는 저장 값**: 기록 종류·run 상태·재실행 판정·참조 상태·입력과 출력의 상태·변경·작성자·데이터 종류와, kit 0.17.0(C13)부터
  기록의 바뀐 상태(정정·철회·열림)와 관계의 relation·basis·version_binding은 화면에 이름표로 보이고, 그 이름표가 화면 언어를 따릅니다.
  원래 값은 기록 원문과 관계의 Details에 있는 판정 JSON에 그대로 있습니다.
- **시각**: 기록의 offset 그대로의 벽시계 시각이며 읽는 사람의 시간대로 바꾸지 않습니다. 날짜는 화면 언어로 `Aug 3, 2026 09:10`·`2026년 8월 3일 09:10`처럼 보이고,
  날짜가 있는 시각은 `<time datetime>`에 기록의 원래 값(offset 포함)을 두며 스크립트가 그 값으로 다시 씁니다. 날짜 제목 아래의 시각(`09:10`)은 언어마다 같습니다.
- **첫 그림**: `<head>`의 스크립트가 `<html lang>`과 문서 제목을 먼저 정합니다. 영어가 아니면 파서가 요소를 넣는 대로 문구를 바꿉니다(요소 뒤에 다음 노드가
  들어온 뒤). 본문 끝의 스크립트는 페이지 전체를 다시 적용합니다. 그래서 파서가 한 번에 읽은 범위의 끝에 있는 단어 몇 개는 그때까지 영어로 보일 수 있습니다.
  측정은 [PR #102](https://github.com/handochan/aelix-analytics/pull/102)의 검증 표에 있습니다(첫 프레임에 영어 단어 5개, 480여 개 중).

### C13. 목록·관계 표현, 종류별 목록, 좁은 화면 (kit 0.17.0, #97)

[설계](design/WORKSPACE-READABILITY.md) §8의 구현입니다. 기록 형식·ReadModel 판정·CLI·SDK·도구·게시본은 바꾸지 않습니다.

**기록 한 줄 행.** Workspace의 기록 목록(Insights, Timeline, 이어 보기 목록, 종류별 목록, Overview의 목록, Workflow feedback, run 페이지의 journal)은 기록마다 한 행입니다.
- 순서: 종류(점과 이름), 사람이 쓴 글(`lang=""`, 자르지 않음. Overview의 두 목록만 긴 글의 앞부분을 보이고 접습니다: 아래 '처음부터 접힌 것'), 바뀐 상태의 배지, id·시각·작성자, 참조 판정 배지, 관계 페이지로 가는 링크 하나.
- 관계 링크: `Relations N`. N은 그 관계 페이지가 적는 1-hop 관계 수입니다. 관계가 없는 기록은 `Open`이며 그 기록의 자리(`#record`)로 갑니다.
  차트 카드, run·데이터셋 페이지, 맥락 버전, 목록 페이지의 run·데이터도 같은 링크 하나입니다(전의 `Evidence`·`Related items`·`History` 세 링크).
- 상태 배지는 기록이 만든 때와 다를 때만 붙습니다(ADR-0006 6). `current`에는 없습니다(전의 `State: current` 줄은 없앴습니다).
  닫힌 발견·결정·가정이 정정·철회되기도 했으면 두 배지가 함께 붙습니다.
  - 정정된 기록 `↺ Superseded by e3`(정정한 기록으로 링크), 정정이 갈린 기록 `⚠ Corrected by N records`, 철회 `⊘ Withdrawn`
  - 질문·다음 할 일의 `● Open`과 C1의 닫힘 배지(`✓ Resolved by e3`, 아니면 `closed by e3 · <판정>`)
- 참조 판정 배지는 표시와 글자로 판정을 말합니다. 색만으로 구별하지 않습니다. 저장 값은 관계 페이지의 Details에 원문 그대로 있습니다.

| 판정(`state`·`reason`) | 배지 |
|---|---|
| `resolved` | 찾은 대상의 종류와 id(`✓ Run …`, `✓ Question e3`), 버전이 있는 대상은 `✓ Exact version · 이름`. 정정·닫는 관계는 `→ Corrects e3`·`→ Resolves e3` |
| `version_unbound` | `⚠ Version not named · 이름`. 링크는 최신 버전이고, 배지의 title이 인용한 버전이 아님을 말합니다. 후보 버전 수를 함께 적습니다 |
| `ambiguous` | `⚠ Several matches`와 후보 수 |
| `unknown` | `⚠ Unknown name`(`unresolved_name`), `⚠ No hash recorded`(`no_digest`) |
| `missing` | `⊗ Not found when cited`(`record_absent`. 같은 id의 기록이 인용한 기록 뒤에 하나 있으면 `recorded later: e3`), `⊗ File missing now`(`file_absent`), `⊗ Cited bytes differ`(`digest_mismatch`) |
| `content_changed` | `⊗ Changed since cited` |
| `unsupported` | `– Not supported` |

- 행은 참조 배지를 4개까지 보이고 나머지 수를 적습니다. 관계 페이지가 모두 적습니다. 인용이 없는 발견·결정·가정은 `No references recorded`라고 적습니다.
- 논리 키(`script::chart`)는 차트 id를 보이고 키 전체를 title로 둡니다.

**종류별 목록(필터 A안, 소유자 결정 2026-10-14).**
- `lists/kind-<kind>-<n>.html`: journal에 있는 종류마다, 한 페이지 50개, 최신 먼저입니다. 저장된 kind가 `[a-z][a-z0-9_]{0,47}`가 아니면 `<kind>` 자리는 `x-`와 그 값의 해시입니다.
  화면 이름이 같은 종류(`gap`과 `workflow_feedback`, `reuse_proposal`과 `asset_candidate` 등)는 한 목록을 함께 씁니다.
- Timeline과 Insights(발견·결정·가정)의 종류 필터는 이 페이지로 가는 링크입니다. 개수는 journal 전체 기준이고 JavaScript 없이 동작합니다.
  같은 필터가 이어 보기 목록과 종류별 목록에도 있고, 지금 페이지의 종류는 `aria-current="page"`입니다. 'Filters apply to this page' 문구는 없앴습니다.
- 종류별 목록은 C11의 목록 페이지처럼 원점이 됩니다. 늘어난 페이지 수는 kind마다 `ceil(기록 수 / 50)`입니다.

**관계 페이지.**
- 머리: 종류·상태 배지, 기록의 글을 제목으로(200자를 넘으면 종류·id 제목 아래 글), id·기록 시각·작성자·journal 줄. 기록이 아닌 정체성은 그 이름(run·시각화의 제목, 데이터셋 이름)입니다.
- 정정·갈린 정정·철회는 머리 아래 안내(`role="note"`)가 말하고 정정한 기록으로 잇습니다. 원래 글과 근거는 기록된 그대로입니다.
- 관계는 "This record cites"(나가는 참조)와 "Cited by"(들어오는 참조)로 묶습니다. 관계마다 대상의 종류와 관계 이름, 사람이 쓴 이름, 판정 배지, 열기 링크(정확한 내용이 있을 때)와 그 대상의 관계 페이지, Details(관계·basis·version_binding·판정의 글과 저장 값, 확정 연결, 기록 위치, 판정 JSON)가 있습니다.
- 방향 필터(All·Cites·Cited by)는 C11대로 이 페이지의 관계 범위입니다. 방향 그림은 목록 뒤의 disclosure입니다(C11).
- 마지막의 접힌 기술 세부: 저장된 kind와 시각, 상태 replay(`state_of`), 저장된 기록 전체.

**돌아가기.** index가 아닌 페이지는 돌아갈 곳의 이름을 단 링크로 시작합니다(`← Back to Insights`).
- 정적 기본값은 그 페이지 종류가 목록에 있는 index 구역입니다: run → Runs, 데이터셋 → Data, 관계 → Insights, 맥락 → Context, 목록 → 그 목록의 구역(Workflow feedback → Evaluation), 종류별 목록 → Timeline.
- 스크립트는 C11의 원점 상태로 href와 이름을 함께 바꿉니다(index 구역의 이름, 목록의 이름, 종류별 목록은 `Back to the list`).
  직접 연 상세 페이지는 원점이 없어 그 페이지가 다음 페이지의 원점이 되며, 그때 이름은 `Back to the run`·`Back to the dataset`·
  `Back to the relations`·`Back to Context history`입니다. 이름은 화면 언어를 따릅니다.

**좁은 화면과 접근성.**
- 글자 크기는 rem, 화면 나눔은 em입니다. 그래서 브라우저의 글자 크기 설정을 따르고, 넘치지 않고 줄을 바꿉니다.
- 40em 아래에서 스크립트는 상단 막대를 한 줄로 두고, 생성 시각·화면 언어·자동 새로고침을 메뉴 단추 뒤에 둡니다. Escape는 열린 메뉴를 먼저 닫습니다. JavaScript가 없으면 상단 막대가 줄을 바꿉니다.
- 구역 탭은 상단 막대 아래에 고정되고, 넘치는 쪽 가장자리를 흐리게 해 더 있음을 보입니다(run 페이지의 구역 이동 막대도 같음). 지금 구역은 보이는 자리로 스크롤됩니다.
- 주요 컨트롤(탭, 종류 필터, 행의 관계 링크, 돌아가기, 관계 필터·열기, 접기 요약, 메뉴, 체크박스의 라벨)은 44px 이상입니다. 문장과 배지 안의 링크는 글의 일부라 제외합니다.
- plotly: 그림이 있는 페이지는 `<html data-plotly>`에 `assets/plotly.min.js`의 경로만 적습니다. 스크립트가 첫 그림이 보일 때 한 번 읽고, 그 전에 페이지를 막지 않습니다. 읽지 못하면 지금처럼 그 그림 자리에 kit 문구로 알립니다. 40em 아래에서는 도구 막대 없이 그립니다.
- Data·Runs 표의 행은 `data-<view>`·`run-<id>` id를 가져, C11의 원점 복귀가 그 행으로 돌아옵니다.

**길어지는 목록의 접기(kit 0.32.1, #172).** [설계](design/WORKSPACE-READABILITY.md) §8.4의 구현이며 소유자 결정(2026-11-09)입니다. 기록 형식·판정·CLI·SDK·도구·게시본은 바꾸지 않습니다.
- 길어질 수 있는 목록은 한 helper(`workspace.fold`)로 그립니다. 앞의 20개(`FOLD_SHOWN`)를 그 자리에 보이고, 그다음부터 상한까지는 목록 바로 뒤의
  `<details class="more">` 하나에 같은 표·목록으로 접습니다. 요약은 접은 수와 전체 수를 말합니다(`Show 80 more (250 in all)`). 버전 이력은 행이
  버전이 아니라(묶음·실패한 run도 한 행) 행 수만 말하고(`Show 10 more rows`) 버전 수는 이력의 머리가 말합니다. 스크립트 없이 열립니다.
- 상한을 넘는 항목은 페이지에 만들지 않고, 그 수와 모두 있는 곳을 적습니다(`50 more are not on this page. All of them: run.json`).
  상한은 상세 페이지 100(`FOLD_CAP`), index의 목록 50(`INDEX_LIMIT`)입니다. run의 입력은 100과 바뀐 입력 수 중 큰 쪽이라 바뀐 입력은 모두
  페이지에 있습니다(`run.json`은 지금 상태를 담지 않음). 모두를 담는 다른 곳이 없는 목록 — 버전 이력(C15의 100행 창은 그대로)과 데이터셋
  페이지의 run·시각화 — 은 상한 없이 접기만 합니다. 지금 형식의 run 완료 기록은 `run:<id>`만 참조해, 경로의 관계 페이지가 그 경로를
  읽거나 쓴 run을 적지 않기 때문입니다.
- 순서와 수는 그대로입니다. run의 입력은 전처럼 바뀐(지금 파일과 다르거나 없거나 알 수 없는) 입력이 먼저이고, 제목이 전체 수를 말합니다.
  버전 이력의 보고 있는 버전·최신 버전과 CONTEXT.md·Report 이력의 첫 버전은 접지 않습니다(그 앞뒤가 따로 접힘).
- 접힌 항목도 자기 id(`data-v<n>`, Report 구성원의 `m-<revision>-<n>`, 자산 버전의 `asset-<id>`, 기록 행 등)를 지킵니다. 주소가 접힌 항목을
  가리키면 workspace.js가 그 항목을 감싼 접기를 모두 엽니다(페이지를 열 때와 주소가 바뀔 때). 잰 Chromium 156·Firefox 157·WebKit 27.2는
  스크립트 없이도 엽니다.

| 페이지 | 목록(상한 너머에서 모두 있는 곳) |
|---|---|
| run | 입력 데이터(상한은 100과 바뀐 입력 수 중 큰 쪽)·출력·기록 경고·재실행 비교의 시각화와 출력·환경(`run.json`), 이 실행의 journal 기록(run의 관계 페이지), 시각화 버전 이력(상한 없음) |
| 데이터셋 | 스키마와 통계의 열(데이터 파일), 출력을 기록한 run·읽은 run·만든 시각화(상한 없음), 데이터 버전 이력(상한 없음) |
| 스크립트·Context | 코드 이력, CONTEXT.md 버전 이력(상한 없음) |
| Report | 버전 이력(상한 없음), 근거(그 버전의 관계 페이지), 묶음 구성원(접은 구성원 표 안에서, 그 버전의 `content/_analytics/metadata.json`), 파일(그 버전의 `manifest.json`) |
| index | Tool usage·Possible workarounds(읽은 도구 로그 모두: `.analytics/telemetry.jsonl`, 옛 kit의 `.lab/telemetry.jsonl`), 분석 자산·자산의 버전·대기 중인 제안(`analytics assets list`·`analytics assets show ID`·`journal.jsonl`) |

- 규칙을 따로 두지 않는 것: index의 목록 탭과 `lists/` 페이지(한 쪽 50, 그 자체가 목록 페이지), 관계 페이지(한 쪽 18), 출처 경로(노드 20, C18),
  정정 이력(앞뒤 10, C15), Overview의 패널, 분석 지도의 나머지 흐름([#110](https://github.com/handochan/aelix-analytics/issues/110)), run의 시각화 카드,
  항목마다 이미 접힌 것(로컬 모듈, 버전별 diff, Report 버전 구역), 데이터셋 미리보기의 열, Report 저장 시도.
- 문장 안의 이름 목록은 처음 몇 개와 `and N more`입니다. run 페이지의 '입력이 지금 파일과 다름' 안내도 처음 20개와 나머지 수를 적습니다(전에는 모두).
- 한계: 열이 100개를 넘는 데이터셋은 101번째부터의 열과 그 통계가 페이지에 없습니다(데이터 파일로 잇지만 파일에는 통계가 없음.
  `analytics_query`의 `SUMMARIZE <view>`가 같은 통계를 줌).

**처음부터 접힌 것(kit 0.32.1, #184).** 소유자 결정(2026-11-10)입니다. 위의 길어지는 목록 규칙과 달리 첫 항목부터 접습니다. 기록 형식·판정·CLI·SDK·도구·게시본은 바꾸지 않습니다.
- 차트 카드의 입력 데이터(Overview의 최근 시각화, Visualizations 탭, `lists/charts-<n>.html`의 카드 — 한 카드 구성요소): 접힌 `<details>`의
  요약 한 줄이 입력 수와, `same`이 아닌 상태마다의 수를 표시와 글로 말합니다(`14 inputs · ⚠ 2 changed · ⚠ 1 missing · ? 1 unknown`,
  `입력 14개 · ⚠ 2개 바뀜 · ⚠ 1개 없음 · ? 1개 알 수 없음`). 모두 `same`이면 `3 inputs · ✓ all unchanged`(`입력 3개 · ✓ 바뀐 것 없음`, 한국어는
  수와 관계없이 한 꼴)입니다.
  펼치면 전처럼 모든 입력이 run 기록의 순서대로 경로·기록 sha·지금 상태와 함께 있고, 생산자 후보가 여럿인 입력의 `?`와 `Line endings only`
  배지도 그 목록 안에 있습니다. 상한은 없습니다(수와 순서는 그대로).
- 바뀌었거나(`changed`) 없어진(`missing`) 입력은 경고라서, 접혀 있는 동안 3개(`CARD_WARNINGS`)를 요약 아래에 상태의 글
  (`⚠ Changed`·`⚠ Missing`)과 경로로 보이고 나머지는 `and N more`입니다. 심한 것이 먼저입니다: 없어진 입력, 바이트가 바뀐 입력, 줄 끝만
  바뀐 입력(`Line endings only`) 순이고 같은 등급 안에서는 목록 순서입니다. 펼치면 목록이 그 입력을 담으므로 CSS가 이 줄들을 숨깁니다.
  입력이 없으면 전처럼 `No inputs detected`이고 접지 않습니다.
- run 페이지의 시각화 카드에는 입력 목록이 없어(run 페이지의 입력 표가 그 run의 입력) 바뀌지 않습니다. run 페이지의 입력 표와 다른 상세
  페이지의 목록은 위 규칙(앞 20개를 보이고 나머지를 접음) 그대로이고 처음부터 접지 않습니다(같은 날 소유자 정정).
- Overview의 Current insights·Open questions: 패널마다 6개와 `All … →` 링크는 그대로이고, 긴 글은 앞부분을 보입니다. 앞부분은 3줄
  (`OVERVIEW_TEXT_LINES`)의 42열(`OVERVIEW_LINE_COLUMNS`)을 브라우저처럼 낱말 단위로 채운 것이고, 마지막 줄은 `… Show more`의 10열
  (`OVERVIEW_MORE_COLUMNS`)을 남깁니다. 동아시아의 넓은 글자는 2열, 앞 글자와 함께 그려지는 글자는 0열로 세고, 줄바꿈은 그 줄을 끝냅니다.
  줄에 남은 자리에 들지 않는 낱말은 다음 줄에서 시작하고, 한 줄보다 긴 낱말(경로·URL)은 줄 끝에서 나뉩니다. 그래서 낱말은 한 줄보다 길 때만
  잘립니다. 자르는 자리는 앞 글자와 함께 그려지는 것을 떼지 않습니다: 결합 문자(`Mn`·`Mc`·`Me`), 형식 문자(이음 문자·변이 선택자),
  결합 자모, 태국·라오 문자의 사라 암, 피부색 수식 문자, 이음 문자(ZWJ)·비라마 뒤의 글자, 국기의 지역 표시 두 글자. 유니코드 문자소 묶음의
  근사이며 더 많이 묶는 쪽입니다(Python 표준 라이브러리에 분할기가 없음).
  그보다 긴 글만 네이티브 `<details>`로 접습니다: 요약은 앞부분과 `…`, `Show more`(`더 보기`)이고, 펼치면 글 전체가 쓴 그대로 있습니다. 앞부분은
  `<bdi>`라, 그 안에서 끝나지 않은 방향 제어 문자(U+202E 등)가 `Show more`를 뒤집지 않습니다(CSS 없이도). 스크립트 없이 열리며, 펼쳐 있는 동안
  CSS가 앞부분을 숨기고 `Show less`(`접기`)를 보입니다(이 글은 `hidden`이라 페이지의 CSS 없이는 `Show more`만 보임). 종류, 상태 배지, id·시각·작성자, 참조 배지,
  관계 링크는 접기 밖에 그대로 있습니다. 다른 목록(Insights 탭, 종류별·열린 항목 목록 페이지, Timeline 등)은 전처럼 글 전체입니다.
  줄 수가 아니라 글자 수로 자르는 것은, 브라우저·글꼴·폭과 관계없이(CSS가 없어도) 같은 앞부분이고 실제로 줄인 글에만 컨트롤을 두기 위해서입니다.
  CSS의 줄 제한(line clamp)은 무엇을 숨겼는지 페이지가 알 수 없어, 숨긴 것이 없는 컨트롤이나 컨트롤 없이 숨긴 글이 생깁니다.

### C14. Overview의 분석 상태와 분석 지도 (kit 0.18.0, #98)

[설계](design/WORKSPACE-READABILITY.md) §4·§7의 구현입니다. 기록 형식·ReadModel 판정·CLI·SDK·도구·게시본은 바꾸지 않습니다.
화면의 수는 모두 한 번의 읽기(E의 읽기 모델)가 내린 판정에서 셉니다.

**Overview.** 위에서부터:
- 머리: `Analysis overview · as of <생성 시각> · record <as_of_seq>`, 프로젝트 제목, Goal(CONTEXT.md에서 제목이 Goal·Objective·목표로 시작하는 첫 섹션을 쓴 그대로, 600자까지. 그런 섹션이 없으면 첫 줄을 Goal이라 부르지 않고 보임), 기록에서 센 수의 두 줄(run·가져온 데이터·시각화·파생 표·기록 기간, 인사이트와 종류별 수·정정·철회). 모델을 부르지 않습니다.
- 현재 방향: CONTEXT.md의 고정(`<!-- pin -->`, 옛 `<!-- always -->`·`<!-- 항상 -->`) 섹션을 쓴 그대로의 제목과 글로 보입니다. 머리에 있는 Goal 섹션 하나만 빼고, 섹션마다 600자까지 보인 뒤 맥락 탭으로 잇습니다. 제목은 쓴 그대로(표식만 뺌)이고, 표식뿐인 제목은 kit 문구 `Section N`입니다. #14의 현재 분석 초점(질문과 지표 id)이 있으면 함께, 없으면 정의된 지표 수나 `Metrics: none defined yet.`
- 분석 상태 6칸: 칸마다 따로이며 하나의 점수로 합치지 않습니다.

| 칸 | 세는 것 | 원천 |
|---|---|---|
| Evidence for insights | 현재 인사이트(C1의 핵심 정보: 닫히지 않고 `current`인 발견·결정·가정)를 가장 강한 인용 하나로 셉니다: 확정 연결 → 찾음(확정 아님) → 버전 미지정 → 인용 뒤 바뀜 → 그 밖의 판정(`missing`·`ambiguous`·`unknown`·`unsupported`) → 인용 없음. 상태를 바꾸는 참조(`supersedes`·`updates`·`resolves`)는 근거가 아닙니다 | 참조 판정(ADR-0006 4)과 `confirmed`(ADR-0006 3) |
| Runs | 성공 run 수와 그 밖의 상태별 수, 마지막 run | run `status` |
| Input changes | 지금 시각화 가운데 run의 입력이 직접 바뀐 것과, 생산자 후보만 stale인 것을 따로 | E의 입력 상태·stale |
| Open questions · next steps | 열린 질문과 다음 할 일(C1의 선택), 가장 최근 시각 | 기록 상태 |
| Rerun comparison | 비교 기록이 있는 run 수와 판정별 수. 없으면 `Not run` | run의 `reproduction` |
| Analysis checks · Conclusion review | 두 줄로 따로 `None recorded`. 집계 키·단위·분모·기간 검사와 결론 검토를 담는 기록 종류는 아직 없습니다 | 없음 |

- 분석 지도 요약: 가져온 데이터 → run → 시각화 → 인사이트의 네 칸이며, 종류마다 색·모양(run은 육각형)·종류 이름이 있습니다(설계 §4).
- 목록: 현재 인사이트와 열린 질문·다음 할 일을 6개씩 보이고(긴 글은 앞부분과 `Show more`, [C13](#c13-목록관계-표현-종류별-목록-좁은-화면-kit-0170-97)의 '처음부터 접힌 것'), 나머지는 Insights 탭과 `lists/open-<n>.html`(열린 항목의 목록 페이지, 50개씩)로 잇습니다. 최근 시각화 3개(펼침), 최근 활동과 기록 범위·작업 피드백(접힘)이 뒤에 옵니다. 읽지 못한 기록의 안내는 지금처럼 머리 아래에 보입니다. 두 목록의 행 id는 main처럼 `key-<id>`이고, 원점 복귀가 접힌 구역 안의 행으로 돌아오면 그 구역을 펼칩니다.
- 탭: 목록을 가진 구역은 `data-count`를 갖고, 스크립트가 탭 이름 뒤에 그 수를 적습니다(Insights·Visualizations·Timeline·Data·Runs·Evaluation).
- 돌아가기(C13): 분석 지도 탭에서 연 페이지는 `Back to Analysis map`, 열린 항목의 목록 페이지에서 연 페이지는 `Back to the open items`입니다.

**Analysis map(분석 지도) 탭.** Visualizations 탭 다음입니다.
- 상자: 스크립트 하나와 그 run들(스크립트가 없는 run은 그 run 하나이며, 수를 셀 때 스크립트와 따로 'run without a script'로 셉니다)입니다. run 수, 최근 run(시작 시각을 시각대까지 맞춰 가장 늦은 것)의 상태와 시각, 지금 시각화 수, 그 run들을 인용한 현재 인사이트 수(그 가운데 확정 연결 수), 읽은 가져온 데이터를 적습니다. 최근 run이 성공하지 못했으면 바로 그 run을 인용한 인사이트 수를 적습니다.
- 화살표: 한 스크립트의 run이 쓴 파일을 다른 스크립트의 run이 입력으로 기록했고, 경로와 바이트가 같을 때입니다(E의 생산자 후보). 파일은 화살표 위의 칩이며 확정 연결이 아닙니다. 같은 스크립트의 run 사이에는 그리지 않습니다. 열을 건너뛰는 화살표는 상자 사이의 틈으로 지나갑니다.
- 흐름: 화살표로 이어진 스크립트 묶음입니다. run 수(같으면 인용한 인사이트 수)가 많은 셋을 처음 run의 시각 순으로 그림으로 펼치고, 나머지는 수와 함께 접으며 펼치면 스크립트마다 한 줄입니다.
- 배치: 서로 닿는 스크립트는 한 열이고, 열은 가장 긴 경로 순, 같은 열은 이름순입니다. 같은 기록이면 같은 배치입니다.
- 표시: 최근 run이 성공하지 못함, 입력 바뀜(그 스크립트의 지금 시각화를 만든 run이나 최근 성공 run의 입력이 직접 바뀜), 앞 단계 바뀜(그 run들의 생산자 후보만 stale), 생산자 후보가 여럿인 파일(그 후보가 둘 이상의 스크립트 run일 때 점선 화살표. `Needs attention`은 run 수준의 후보 수로 셈), 순환(그 스크립트의 run이 run 수준 순환에 듦: E의 `cycle`을 낸 순환의 구성원이며, 위쪽에서 순환을 만나기만 한 run은 아님). 스크립트끼리만 서로 주고받고 run 수준 순환이 없으면 순환이 아니라 '파일을 주고받는 스크립트'입니다.
- `Needs attention`이 위 표시를 모아 보이고, `How to read it`이 모양과 색을 글로 설명합니다.
- 그림은 같은 목록의 모양입니다. 40em 아래에서, 그리고 넓은 화면에서 `Read the map as a list`를 펼치면(스크립트 없이 동작) 같은 상자가 차례로 읽히고, 상자마다 쓴 파일과 그 파일을 읽은 상자를 글로 적습니다. 그림에서도 그 글은 스크린 리더가 읽고, 키보드로 닿으면 상자 위에 보입니다. 화살표와 칩은 장식이라 스크린 리더에서 숨깁니다.
- `forced-colors`에서는 육각형 대신 테두리입니다.

### C15. 버전 기록 (kit 0.19.0, #99)

[설계](design/WORKSPACE-READABILITY.md) §5의 구현입니다. 기록 형식·기존 판정·CLI·SDK·도구·게시본은 바꾸지 않습니다.
버전 번호는 Workspace를 만들 때 기록에서 세는 표시 값입니다. 주소·인용·URL은 기록이 가진 id(run ID, sha256, 스냅샷 파일 이름)이고,
같은 기록이면 같은 번호·묶음·사용처입니다. 버전은 run이 시작한 순서, 가져온 순서, 스냅샷 순서로 세므로, 뒤에 시작한 것이 더해지는 한
기존 버전의 번호는 그대로입니다. 먼저 시작한 run이 뒤에 시작한 run보다 늦게 끝나면(또는 그 기록이 늦게 생기면) 그 run이 앞 번호를 받고
뒤의 번호가 하나씩 밀립니다. 그래서 번호는 인용에 쓰지 않습니다. 지금 파일과 비교한 값(지금 파일이 어느 버전인지)만 읽은 때의 관측입니다.

**읽기 함수(E의 읽기 모델, `relations.ReadModel`).** HTML이 아니라 판정과 집계(dict)를 냅니다.

| 함수 | 새 버전이 생기는 때 | 버전별 사용처 | 그 밖 |
|---|---|---|---|
| `visualization_history(key)` | 갤러리와 같은 규칙: 성공(`ok`)하고 재실행이 아닌 run이 그 논리 key의 시각화를 기록할 때, run 순서. 옛 kit의 다른 철자 스크립트는 지금의 key로(`inferred`) | 그 버전(`<run_id>/<visualization_id>`)을 버전과 함께 인용한 기록(kit 자신의 완료 기록 제외) | 재실행(`rerun_of`, 재실행의 재실행 포함)은 번호 없이 다시 실행한 버전 옆에 비교 판정과 그 재실행 버전의 인용으로. 같은 스크립트의 실패한 run(`error`·`timeout`·`cancelled`)은 버전이 아니며 시간 순서 자리에, 그 run의 재실행과 함께. 버전 없이 이름을 든 기록 수(kit 자신의 완료 기록 제외: 옛 kit run·가져오기의 `refs.data`) |
| `data_history(path)` | 성공·비재실행 run의 출력 중 같은 경로의 처음 보는 sha256. 같은 바이트(앞 버전의 바이트도)는 그 버전의 재기록. 가져오기 기록이 있는 경로는 가져온 바이트마다(가져오기 완료 기록의 digest와 지금의 가져오기 기록), 그리고 가져오기·성공한 run·실패한 run이 쓰지 않은 바이트를 run이 읽은 때(가져오기 밖의 변경)도 | 그 (경로, sha256)를 입력으로 기록한 run, run마다 하나(실패한 run 포함, 기록 방식 `via`, 옛 kit 경로로 찾은 것은 `inferred`) | 쓴 스크립트의 실패한 run과 그 경로에 출력을 기록한 실패한 run(기록한 바이트는 버전 아님; 어느 버전의 바이트이면 그 번호), 어느 버전도 아닌 읽기(hash 없는 읽기, 실패한 run의 바이트), 다른 스크립트가 쓴 버전(`Written by another script`), 지금 파일: 버전 n·실패한 run의 바이트·다른 바이트·없음 |
| `code_history(script)` | 끝난 run(`running`·`incomplete` 제외)이 기록한 `script.sha256`, 처음 실행한 순서. 실패한 run의 코드도 버전(실패 표시). 재실행은 버전도 구간도 만들지 않고 다시 실행한 run의 구간에 붙음 | 그 코드의 run, 그 run들이 만든 시각화·데이터 버전 | 같은 hash가 이어진 run은 한 구간, 예전 hash로 돌아가면 그 번호(`again`). 앞 구간의 코드와 비교한 바뀐 줄 수(스냅샷 파일), 구간 사이의 입력 경로 변화(같은 경로의 다른 바이트는 세지 않음) |
| `context_history(pinned, kinds)` | 맥락 스냅샷(`.analytics/context/`, `.lab/context/`; 같은 이름은 앞의 것), 이름(시각) 순 | 그 버전의 완료 기록 뒤, 다음 버전의 완료 기록 전에 쓴 발견·결정·가정 수. 그 버전이나 다음 버전에 완료 기록이 없으면 모름(`–`, 묶음은 센 버전 수와 함께). 그 버전의 글에 근거했다는 뜻은 아님 | 바뀐 줄 수, 고정 섹션 수와 그 변경(`core.context_history`가 `context_sections`의 고정 섹션을 넘김) |
| `correction_history(source)` | 버전 번호 없음 | — | 정정(`supersedes`)으로 이어진 기록들을 journal 순서로: 각자의 상태, 정정한 기록, 정정된 기록. 관계 페이지는 이 기록의 앞뒤 10개를 보이고 나머지는 수로 |

묶음: 시각화·데이터는 같은 코드 hash와 같은 입력(경로, sha256)이 이어지고 그 사이에 실패한 run이 없는 버전, CONTEXT는 고정 섹션이 그대로인
버전입니다(첫 버전은 따로). 최신 버전과 보고 있는 버전은 화면에서 늘 자기 행입니다.

**공통 표현.** 모든 대상이 같은 순서와 기호입니다: `Version n of N · 시각`, 시간축 띠(○ 버전, ● 보고 있는 버전, 작은 점 같은 내용을
다시 씀, × 실패한 run, 묶음 띠, 사용처 막대), 바뀐 이유 배지(`Code changed`·`Input changed`·`Imported again`·`Changed outside an import`·
`Pinned sections changed`·`+n −m lines`; 기록이 말하지 않으면 붙이지 않음), 묶음은 접은 `<details>`, 버전별 사용처, 최신 안내(최신 버전을
아직 아무도 쓰지 않았으면 그 사실과 마지막으로 쓴 버전). 띠는 정적 SVG이고 스크린 리더에서 숨기며, 같은 내용이 그 아래 목록으로 스크립트
없이 읽힙니다. 사용처 수는 사실의 집계이며 결론의 근거 강도가 아닙니다.

**페이지.**
- 시각화: run 페이지의 차트가 그 버전의 페이지입니다(`Version n of N`, 안내, key의 전체 이력 `#chart-<id>-versions`, 이 버전 표시).
  재실행 run의 차트는 다시 실행한 버전(또는 버전이 아닌 run)을, 끝나지 않은 run과 성공하지 못한 run의 차트는 버전이 아님을 말합니다.
  실패한 run의 행은 `makes no version`입니다. 보고 있는 행과 최신 행은 배경과 함께 `Shown`·`Latest` 글자로 표시됩니다. 갤러리 카드는 `vN`
  배지(제목 `Version n of N`), 최신 버전이 바뀐 이유나 앞 버전만 인용된 사실, 최근 40개의 띠와 `Version history` 링크입니다(전의
  `Earlier versions:` 날짜 링크 대신. 버전마다의 옛 kit 경로 표시는 이력의 행에).
- 데이터 파일: 데이터셋 페이지의 머리 아래에 `Version n of N · 지금 파일`, 안내, 버전마다 읽은 run이 있는 이력(`#data-v<n>`).
- 스크립트 코드: 스크립트 경로마다 `scripts/<파일 이름>-<경로 sha256 10자>.html`이 새로 생깁니다(만드는 것, 최신 코드 버전과 앞 구간 대비
  diff, 코드 이력, 버전별 diff `#code-v<n>`). run 페이지 머리의 `code version n of N`이 그리로 잇고, `Back to Runs`입니다. URL 복귀 상태(C11)는
  `scripts/` 페이지도 받습니다.
- CONTEXT.md: Context 페이지가 `Version n of N`, 고정 섹션이 마지막으로 바뀐 버전(바뀐 적이 없으면 버전 1부터 그대로, 고정 섹션이 없으면
  말하지 않음), 최신 버전의 변경 | 지금의 고정 섹션, 버전 이력(행마다 그 버전의 diff·작성자·`Relations N`, 앵커 `#v-<스냅샷 이름>`은 그대로),
  접은 `CONTEXT.md now`입니다.
- 기록: 정정으로 이어진 기록의 관계 페이지에 `Correction history`가 번호 없이 보입니다(이 기록의 앞뒤 10개, 나머지는 수).
- 긴 이력: 묶음을 접어 보입니다. 시각화 이력의 버전과 실패한 run이 100개를 넘으면 최신이 아닌 버전의 run 페이지는 그 버전에 가까운 100개만
  보이고(묶음도 그 안에서, 띠 없음), 전체는 최신 버전의 run 페이지에 있습니다. 데이터셋·스크립트·Context 페이지는 대상마다 한 페이지라 행을 모두 보이며, 설계 §5.3의
  이어 보기 페이지는 만들지 않았습니다(fixture M의 가장 긴 이력은 시각화 19버전·데이터 14버전). kit 0.32.1부터 이력의 행(묶음은 한 행)은
  C13의 길어지는 목록처럼 앞 20행 뒤를 접고(상한 없음), 보고 있는 버전과 최신 버전의 행(Context는 첫 버전도)은 접지 않습니다(#172).

### C16. 불변 Report 저장·등록·버전 (kit 0.21.0, #19 PR1)

`report_app.Reports`가 주입한 공통 Writer로 저장·재시도·조회·상태 변경·prepared 정리를 조정합니다.
외부에서 작성한 일반 파일을 등록하며 원래 분석이나 생성 코드를 실행하지 않습니다. 본문과 첨부의 바이트·Unicode·줄 끝은 그대로 보존합니다.

- `analytics reports save ID --files DIR --entry PATH --title TEXT --previous REV|none [--request-id ID] [--based-on JSON_FILE]`.
  SDK는 `analytics.save_report(ID, files=DIR_OR_PATH_MAPPING, entry=PATH, title=TEXT, previous_revision=REV_OR_NONE, request_id=ID, based_on=OBJECT)`입니다.
  SDK도 `previous_revision`을 명시합니다. 근거를 생략하면 현재 CONTEXT/데이터를 채우지 않습니다. 진입점의 `Origin`을 기록하며 외부 생성의 실제 작성자를 추정하지 않습니다.
- `artifacts/reports/<report_id>/.staging/<revision_id>/content/`에 복사하고 manifest를 쓴 뒤, 하나의 journal 잠금 안에서
  현재 head·요청·파일을 확인하고 배타적 디렉터리 rename과 `report_revision` 완료 이벤트를 씁니다.
  첫 완료 전 writer floor를 `0.21.0`으로 올립니다. manifest digest·request ID·이전 버전·유일한 이벤트 ID/seq가 맞는 완료만 head가 됩니다.
  잘못된 완료·manifest·파일을 가진 해당 Report는 `report_record_invalid`로 새 저장을 거절합니다.
- 같은 Report 안의 request ID는 대소문자를 무시해 비교합니다. 같은 의도의 완료 버전이면 `existing`, 다른 의도면 `request_conflict`입니다.
  rename 뒤 완료 이벤트가 없으면 head가 그대로일 때 `resumed`로 완료하며, head가 달라졌으면 `revision_conflict`입니다.
  다른 Report의 같은 request ID는 독립입니다. 요청 ID를 생략하면 응답에 새 ID를 돌려줍니다.
  저장 중 I/O 실패는 `report_io`와 재시도할 request ID를 돌려줍니다.
- report ID는 1–64자의 소문자 ASCII 영숫자·하이픈이며 영숫자로 시작하고 장치명이 아닙니다. 어기면 `name_not_portable`이고,
  kit 0.32.1부터 저장(`reports save`·`save_report`)의 그 거절은 hint로 쓸 수 있는 예(준 이름을 소문자와 `-`로 고친 것, 안 되면 `monthly-report`)를
  줍니다(#161). run 안의 저장이 거절되면 run 오류의 `hint`에도 그 글이 있습니다. `update`·`clean`의 거절에는 hint가 없습니다.
  응답은 원본 `source`·목적 `path`·`preserved_path`를 구분하며 원본 위치를 manifest에 자동 추가하지 않습니다.
  보존 경로는 ADR-0006 §7의 NFC·이식 가능한 상대 경로입니다. 파일 전체와 모든 부모 경로는 casefold 기준 한 철자만 쓰며 `_analytics/`는 예약합니다.
  링크·junction·일반 파일이 아닌 항목은 거절합니다. 목록·정체성·크기/시각·해시의 복사 전후 관측이 달라지면 실패합니다.
  동시 편집의 원자적 스냅샷이나 악의적 변경에 대한 인증은 약속하지 않습니다.
- `analytics reports list [--limit N --offset N]`, `show ID@REV [--file PATH --file-offset N --file-limit N]`와
  `analytics.reports(report_id=None, revision_id=None, ...)`는 metadata·이력부터 읽습니다. 기본 limit 20, 최대 100이며 다음 offset을 돌려줍니다.
  선택한 파일은 기본 8,192·최대 65,536 bytes씩 base64로 돌려주며 원본 바이트와 다음 offset을 보존합니다. 큰 metadata 한 필드는 잘라 재작성하지 않습니다.
  기본 조회는 본문 파일을 읽지 않고 `content=not_checked`입니다. `--verify-files`(SDK `verify_files=True`)를 요청하면 보존 파일 전체를 해시합니다.
  기록 완료·파일 무결성·head·재생한 `current`/`withdrawn`을 구분하며 본문 전체를 목록 응답에 넣지 않습니다.
  `based_on.refs`의 형식 검사는 공통 순수 reference validator를 쓰며 실제 대상의 존재·결론 검토를 대신하지 않습니다.
- `analytics reports update ID@REV --expected-state STATE --state STATE --reason TEXT`와
  `analytics.update_report(ID, REV, expected=STATE, new=STATE, reason=TEXT)`는 정확한 완료 버전의 `current ↔ withdrawn`만 공통 상태 재생으로 검사합니다.
  본문·manifest·버전 순서를 바꾸지 않습니다. 준비/미완료 버전이나 기대 상태가 맞지 않으면 `state_conflict`입니다.
- `analytics reports clean --prepared ID@REV`와 `analytics.clean_report_prepared(ID, REV)`는 시도 잠금 → journal 잠금 순서로 기다린 뒤
  지정한 staging 하나만 지웁니다. 완료/미완료 버전·다른 시도는 지우지 않고 오래됐다는 이유로 작업자를 인수하지 않습니다.
  잠금 파일은 `.analytics/report-attempts/<revision_id>.lock`에 두며 자동 삭제하지 않습니다.
  manifest 작성 전 멈춘 시도도 목록의 `prepared`/`manifest_unavailable`로 찾아 정리할 수 있으며 완료나 파일 무결성으로 올리지 않습니다.
- kit 0.32.1부터 CLI의 `reports save`·`update`·`clean`은 `record`·`import`처럼 끝나기 전에 Workspace를 다시 빌드하고 그 결과를 키 `workspace`에 담습니다
  ([D](#d-kit-cli), #160). 사람용 `analytics`·`bin/analytics`는 이 셋을 `record`처럼 프로젝트 환경에서 부릅니다(`list`·`show`는 전처럼 환경 밖). 빌드가 실패해도 이미 끝난 저장·상태 변경·정리는 그대로이며 `{error}`로 알립니다. `list`·`show`는 빌드하지 않습니다.
  SDK의 `save_report`·`update_report`·`clean_report_prepared`는 SDK `record`처럼 빌드하지 않습니다(run 안에서 부르면 run이 끝난 뒤 빌드됩니다).
- kit 0.32.1부터 aelix에서 사람이 `/analytics reports list|show|save`와 그것을 부르는 패널의 Reports로 같은 저장·조회를 합니다(A "`/analytics`
  패널", #162). aelix 프로세스 안에서 `core.reports`·`core.save_report`를 부르고, 저장은 `human`·`command`로 기록하며 Workspace 빌드를
  `/analytics record`처럼 분리해 예약합니다(답에 `workspace` 없음). `--files`의 상대 경로는 프로젝트 루트에서 읽습니다.
- rename은 같은 파일 시스템의 서로 다른 부모 사이에서 파일/디렉터리를 배타적으로 옮깁니다. 기존 목적지를 덮지 않으며
  지원하지 않는 파일 시스템은 `no_exclusive_rename`으로 거절합니다. 비원자적 복사로 대체하지 않습니다.

kit0.21.0은 개별 저장 계약을 도입했습니다. kit0.22.0은 아래 metadata·collection 쓰기 규칙을 사용하므로
새 저장과 상태 변경의 writer floor는 0.22.0입니다. 과거 버전의 보존 파일·지문은 바꾸지 않습니다.

### C17. Report 선택 metadata·반복 묶음·형식별 보기 (kit 0.22.0, #19 PR2)

- `reports save`의 `--metadata JSON_FILE`과 SDK `save_report(..., metadata=OBJECT)`가 같은 응용 경로를 씁니다.
  summary/purpose/change_reason은 문자열, scope/generation은 유한 JSON, content_status는 partial/complete입니다.
  알 수 없는 선택 필드도 원래 값으로 보존합니다. 필수 manifest 필드와 metadata_file은 선택 입력에서 덮지 못합니다.
- 선택 입력이 있으면 kit 전용 `_analytics/metadata.json`을 UTF-8·키 정렬·공백 없는 유한 JSON으로 보존하고
  manifest의 같은 선택 값·metadata_file 및 files의 bytes/sha256과 결박합니다. 모든 선택 값 변경은 이 파일 해시를 통해
  기존 ADR-0006 지문에 들어갑니다. 선택 입력을 생략한 과거 지문 벡터는 그대로입니다.
  기본 조회는 본문을 해시하지 않지만 metadata sidecar의 바이트 일치는 확인합니다. 불일치는 problem으로 표시하고 새 저장/재시도를 거절합니다.
- `collection.contract=report_collection/1`, `members`는 요청한 전체 구성원의 순서 있는 목록입니다.
  각 member_key는 중복 없는 원문 문자열이며 scope는 선택 유한 JSON입니다. complete는 이 프로젝트의 온전한 **이전 완료 버전**
  report_id/revision_id를 필수로 받습니다. failed/not_generated는 reason이 필수이고 Report 주소를 갖지 않습니다.
  requested/complete/failed/not_generated는 실제 목록에서 계산합니다. authored content_status·기록 완료·파일 무결성·검토는 별개입니다.
  실패분 추가·구성원 새 버전·내용 변경은 새 묶음 버전이며 과거 묶음의 바이트/정확한 구성원 주소를 고치지 않습니다.
- 구성원 관계는 includes/declared/author와 structural=true로 읽고 작성 근거 based_on.refs와 구별합니다.
  구조 관계가 resolved여도 references_summary의 문서 근거 confirmed 수를 늘리지 않습니다. 결론 검토를 새로 만들지 않습니다.
- 내부 `ReportRenderer`는 선택 파일의 bytes, entry, `{보존 경로: 패키지 경로}`만 받습니다.
  원시 manifest/ReportRef/request ID/프로젝트/모델은 받지 않으며 직접 파일·네트워크·생성 실행을 조회하지 않습니다.
  결과는 재생성 `{path: bytes}`, 원본 다운로드 링크, supported/reasons입니다. 원본 복사는 호출자가 맡습니다.
  StaticReportRenderer는 Markdown의 raw HTML을 끄고 명시한 local 경로만 다시 씁니다. 원격/미대응 경로는 지원 실패 사유로 남기고
  이미지는 다운로드로 남깁니다. HTML/SVG·PDF/Office·모르는 형식은 본문 문서를 만들지 않고 **다운로드 링크만** 제공하며 authored HTML을 DOM에 넣지 않습니다.
  kit 0.32.1부터 Workspace는 renderer와 별도로 HTML·SVG 원본을 보존 위치에서 새 탭으로 엽니다([C19](#c19-workspace의-reports-탭과-페이지-kit-0250-19-pr3), #168).
  이는 공유 적합성 통과가 아닙니다. #20의 형식·제외 내용 검사는 별도로 적용합니다.

ReportRenderer는 교체 계약과 원본 불변성 검증을 마친 내부 adapter입니다. Workspace의 Reports 탭과 페이지는 [C19](#c19-workspace의-reports-탭과-페이지-kit-0250-19-pr3)입니다.
실제 모델 생성·브라우저/사람의 열람 수용은 후속 검증이며 합성 저장/renderer 시험과 구별합니다.

### C18. 출처 추적 (kit 0.24.0, #100)

[설계](design/WORKSPACE-READABILITY.md) §6의 구현입니다. 저장 형식과 기존 판정은 바꾸지 않습니다. 같은 읽기 함수를 Workspace와
제한 조회([A2](#a2-제한된-맥락기록근거-조회-kit-0110))가 씁니다(2026-10-17 소유자 결정, 설계 §12의 3).

**읽기 함수(`relations.ReadModel.provenance`).** 출발점 하나에서 한 방향으로, reader가 이미 하는 판정만 이어 붙입니다. HTML이 아니라 dict입니다.

| 출발·노드 | 출처 방향(`sources`)으로 이어지는 것 | 사용처 방향(`uses`)으로 이어지는 것 |
|---|---|---|
| 기록·Report 버전 | 그 참조(`references`)의 대상: 기록, run, 시각화 버전, run의 입력·출력(`data_observation`), 가져오기, 코드 스냅샷, CONTEXT.md 버전. 상태를 바꾸는 참조(`supersedes`·`updates`·`resolves`)는 이력이라 따르지 않음. 버전 없이 이름만 든 참조·없는 대상은 `name` 노드에서 멈춤 | 그것을 버전과 함께 인용한 기록. reader가 대상을 찾은 참조(`resolved`·`content_changed`)만이며, 없음·digest 불일치·인용할 때 없던 기록은 사용처가 아님 |
| run | 입력(경로마다 하나, 기록 방식 `via`는 합침)과 곁가지로 만든 시각화 | 출력(지운 것 제외)과 시각화, 그 run을 인용한 기록 |
| 시각화 버전 | 그것을 만든 run | 인용한 기록 |
| 데이터(경로·sha256) | 그 바이트의 생산자 후보: 그 바이트를 읽은 run의 `producer` 판정(먼저 만난 run의 것), 기록이 run의 출력을 인용했으면 그 run, 지금 바이트·가져오기·`data:<경로>@<sha256>`로 고른 바이트는 그 바이트를 출력한 성공 run | 그 바이트를 입력으로 기록한 run(다른 철자로 기록했으면 `read_as`). 경로 위의 run이 쓴 바이트면 그 run이 생산자 후보인 run만. 그 바이트(그 바이트를 기록한 run의 입력·출력을 어느 철자로든, 가져오기)를 인용한 기록 |

- **출발점**은 기록·Report 버전·`run:<id>`·`<run_id>/<visualization_id>`·`context:<이름>`·데이터 파일의 정체성 경로(지금 바이트)·
  `data:<경로>@<sha256>`(기록이 그 경로에 남긴 바이트, 경로의 노드 id)입니다. URI·디렉터리·해시 없는 바이트의 상태는 `unknown`입니다.
- **단계**는 run입니다. run 노드는 앞 노드보다 한 단계 멀고, 그 밖의 노드는 앞 노드와 같은 단계입니다(run 출발점은 1, 나머지는 0).
  (단계, 만난 순서)로 결정적으로 따라가며, 같은 단계 안은 참조 순서와 run의 입력 기록 순서입니다. 같은 노드에 두 길로 닿으면 한 번만 둡니다.
- **예산**: 가까운 단계부터 노드 20개, 그 노드들 사이의 선 30개입니다. 처음 만난 길의 선을 먼저 두므로 보이는 노드는 모두 출발점과
  보이는 선으로 이어집니다. 나머지는 `omitted`(노드·선 수, 전체 경로 기준)이고, 보이지 않는 선이 있는 노드는 `continues`입니다.
  `depth`가 멈춘 노드는 `beyond_depth`이며 그 너머는 세지 않습니다. 입력이 13개 이상인 run은 입력을 `inputs` 노드 하나(수와 상태별 수)로
  접고 그 너머를 따르지 않습니다.
- **이어 읽기(`continue_from`)**: 예산이나 `depth`가 멈춘 곳마다 `{node, id}`입니다. 보통은 그 노드 자신이고, 출발점이면(다시 읽으면 같은 답)
  그 너머의 노드, 데이터 파일이면 그 너머의 run·기록(그 경로의 판정을 지킴)입니다. 출발점 자신은 들지 않으며, 해시 없는 바이트는 이어 읽을 수
  없어 들지 않습니다.
- **순환**: 경로가 걸은 모든 걸음 위에서 지나온 길의 노드로 돌아가는 선(깊이 우선으로 찾음, `upstream()`과 같음)은 `cycle`이고 `cycles`에
  적으며, 노드는 한 번만 둡니다. 같은 시각에 시작했거나 시작 시각을 읽을 수 없는 run끼리만 생깁니다(사용처는 찾은 참조만 따르므로 기록끼리는 생기지 않음).
- **노드**: `id`, `kind`(`record`·`run`·`visualization`·`data`·`context`·`code`·`name`·`inputs`), `step`과 종류별 값입니다. 데이터는
  `data:<경로>@<sha256>`(해시가 없으면 `@?<run>`)이고 가져오기 여부, 입력 상태(`same`·`changed`·`missing`·`unknown`, 같은 run이 읽고 다시 쓴
  파일은 `same`: 계약 E의 입력 상태와 같은 규칙), #99의 버전 번호, 생산자 판정, 옛 kit 경로(`read_as`·`recorded_path`), 바뀌었으면
  지금 바이트를 출력한 run 후보(`current_writers`), 경로 위의 run이 쓴 출력이면 `written`(상태는 쓴 바이트와 지금 파일의 비교)을 담습니다. 시각화는 #99의 버전 번호, run은 상태·스크립트·코드 sha256·재실행 대상입니다.
- **선**: `from`이 `kind`를 `to`에 함: `cites`(참조 판정의 relation·state·version_binding·basis·confirmed), `read`(기록 방식 `how`: 실행 중
  읽기 `read`가 앞, `scan`, `declared`; 입력 상태), `wrote`(생산자 후보면 `producer`와 `basis` observed·inferred, run 자신의 출력이면
  `recorded`), `made`.
- **확인 줄(`checks`)**은 경로 전체에서 따로 셉니다: 출발 기록의 인용(전체·상태별·확정 연결 수), run의 성공, 코드 스냅샷(run마다 가장 나쁜
  `code_snapshot` 판정 또는 `not_recorded`, 상태별 수), 가져온 데이터와 파생 데이터의 상태(같지 않은 파일과 지금 바이트의 run 후보), 재실행 비교
  (재실행마다 한 번, 그 기록의 `rerun_of`와 `run_reproduction`의 판정, 판정별 수), 분석 방법 검사·결론 검토(이 기록 형식에 전용 기록이 없어
  `null`). 하나의 점수로 합치지 않습니다. 줄마다 전체를 세고 이름은 앞의 20개까지 듭니다(긴 경로에서도 답의 크기가 묶임).
- 반환하는 dict와 그 목록은 호출자의 것입니다(고쳐도 다음 읽기에 남지 않음).
- **관찰된 활동**(kit 0.32.1, #171, [C22](#c22-관찰된-활동-kit-0321-171)): 생산자 판정(`producer_state`·`producer`, run 후보)은 바꾸지 않습니다. 그와 따로
  데이터 노드의 `observed_changes`는 같은 경로·sha256을 `unexplained`인 `created`·`modified`로 본 관찰의 목록입니다(`{id, order, run_also}`, 오래된
  것부터). 해시가 없거나 `unknown`인 변경은 후보가 아닙니다. run이 읽은 입력(과 기록이 인용한 run의 입력)에서는 그 run이 시작하기 전에 창이 끝난
  관찰만 `order: before`, 창이 그 시작에 걸치면 `uncertain`이고 그 뒤의 관찰은 그 입력의 출처가 아닙니다(시각은 시간대를 반영한 시점으로 비교,
  비교하지 못하면 `uncertain`: 시작 시각이 없는 옛 kit의 run이면 그 뒤의 관찰도 `uncertain` 후보로 붙음). 지금 바이트·가져오기·
  `data:<경로>@<sha256>`에서는 그 바이트를 본 모든 관찰이 시간순 후보입니다(`order: null`). run·가져오기 없이 관찰만 본 경로와 바이트도 출발점이며
  그 생산자 판정은 `none`입니다.
  run이 같은 경로·바이트를 출력했으면 `run_also: true`입니다. run이 쓴 바이트와 기록이 인용한 run의 출력에는 붙지 않습니다. 지금 없는 파일
  (`missing`)의 노드에는 그 경로를 `deleted`로 본 마지막 관찰이 `observed_deleted`입니다. 출처 방향의 데이터 노드에서 관찰 노드(`kind:
  observation`: 가린 명령 앞 160자, 창, 바뀐 수·설명되지 않은 수, 세션의 관찰 상태)로 선 `changed_during`(`basis: unverified`, `confirmed:
  false`, `order`, `run_also`)이 이어지고 관찰에서 멈춥니다(입력이 포착되지 않음). 관찰 노드는 run처럼 한 단계입니다. 사용처 방향의 관찰은 그
  창에 `unexplained`로 바뀐 파일과 그 관찰을 인용한 기록으로 이어지고, 그 파일은 같은 시간 방향으로 run에 이어집니다: 창이 시작되기 전에 시작한
  run은 그 바이트의 사용처가 아니고, 창 안에서 시작한 run의 `read` 선은 `order: uncertain`입니다. 확인 줄의 `observed`는 경로에서 만난 관찰의 수와 앞 20개 id이며 다른
  줄과 합치지 않습니다. 관찰은 확정 연결로 오르지 않고 run 후보를 대신하지 않습니다. 기록이 관찰을 인용한 `event` 참조는 지금 규칙대로 판정합니다.
  공유본은 이 읽기를 쓰지 않으므로 관찰 후보를 보이지 않습니다.

경로는 기록된 run 입력과 인용을 따라간 것입니다. 결론의 증명이나 행 단위 계보가 아니며, 생산자 후보는 같은 바이트라는 관측입니다(확정 연결 아님).

**화면.** 관계 페이지(`relations/<id>-<n>.html`)는 기록 머리 아래에 `Provenance`·`All relations`(#18의 한 단계 관계 그대로)·`History`(정정 이력과
버전 이력의 위치) 탭을 둡니다. 출처 경로가 있는 대상이면 `Provenance`가 첫 탭이고, 기록은 출처 방향, run·시각화 버전·데이터 파일은 두 방향을
`Where it comes from`·`What uses it`로 하나씩 보입니다. 새 페이지 종류는 없고 경로는 각 관계 페이지의 첫 쪽에만 있습니다.
- 한 순서 목록이 경로의 글이자 상자입니다. 상자는 종류 이름(`Imported data`·`Derived data`·`Run`·`Visualization`·기록 종류), 이름 링크,
  상태(표시와 글자: `Unchanged`·`Changed since read`·`Changed since written`·`Missing now`·`Unknown`, run의 상태), 출발점 쪽 상자와 이어지는
  문장(`Read by`·`Read`·`Wrote`·`Written by`·`Made`·`Made by`·`Cited by`·`Cites`와 그 판정)을 담습니다. JS가 없거나 좁은 화면은 세로 경로이고, 넓은 화면에서 JS가 있으면 생성기가 준
  격자 자리(출처는 출발점이 맨 아래, 사용처는 맨 위, 읽은 입력은 왼쪽, 만든 시각화는 오른쪽)에 놓고 선을 그립니다. 선은 그림이며
  (`aria-hidden`) 이어지는 문장이 같은 내용을 말합니다. 인용은 점선, 생산자 후보 여러 개·옛 kit 경로는 주황 점선입니다.
- 종류 색은 `--k-import`·`--k-run`·`--k-viz`와 기록 종류 토큰입니다. run은 그림에서 육각형(forced-colors에서는 테두리), 목록에서 왼쪽 굵은
  테두리입니다. 바뀐 파일과 없는 파일은 테두리도 다릅니다. 생략 수, 순환, 생산자 후보의 뜻을 경로 위에 적습니다. 이어 읽기마다 상자에
  `Continue from here`(그 대상의 관계 페이지, 같은 방향의 경로나 그 방향이 없으면 `#related`)나 `Continue from:`과 그 너머의 run·기록을 답니다.
  출발점의 이어 읽기는 생략 안내 줄에 있습니다. 방향마다 그 경로를 따라 센 `What can be checked`(넓은 화면은 오른쪽, 좁은 화면은 위)가 확인
  줄을 하나씩 말하고 범위 문장을 붙이며, 방향 전환이 둘을 함께 바꿉니다.
- History 탭은 모든 쪽에서 기록의 정정 이력과 버전 이력의 위치(데이터셋 페이지가 없는 경로는 버전 수)를 보입니다.
- 저장된 상태와 필드는 전처럼 접힌 기술 세부(`#technical`, 상태는 `#state`)에 있습니다.
- 관찰 상자(kit 0.32.1, #171)는 `Observed activity`·`Outside the kit`·가린 명령·바뀐 수와 "Inputs and environment not captured"를 담고 점선
  테두리입니다. 선 `changed_during`은 주황 점선이며 문장은 데이터 쪽이 `Changed while this ran`, 관찰 쪽이 `Saw change in`이고 둘 다 `(not
  verified)`, 걸쳤거나 시각을 비교하지 못한 창은 "its window may span the run's start"(사용처 쪽 `read` 선은 "it may have started while the observed activity ran"), run과 겹친 바이트는 "a run also recorded these bytes"를 붙입니다. 관찰을 만난 경로의
  `What can be checked`는 "N observed activities on this trail: not runs, never a confirmed source"를 따로 한 줄로 보입니다.

크기: 기록 페이지마다 경로가 들어가 전체 HTML이 늘어납니다(설계 §9의 측정). 설계 §9의 전체 HTML 예산을 넘는 것은 소유자가 받아들였습니다
(2026-10-18, [#100](https://github.com/handochan/aelix-analytics/issues/100#issuecomment-6247410089)). 첫 HTML과 페이지 수는 그대로입니다.

### C19. Workspace의 Reports 탭과 페이지 (kit 0.25.0, #19 PR3)

[ADR-0013 §7](decisions/0013-report-storage-and-collections.md)과 [Report 설계 §5](REPORT-ARTIFACTS.md)의 화면입니다. 읽기는 ReadModel이 맡고
(`report_histories()`, `report_citations()`), Workspace는 보이기만 합니다. 기록 형식은 바뀌지 않습니다.

- **Reports 탭**(`#reports`, Insights 바로 뒤): Report마다 최신 버전 한 줄입니다. 제목(쓴 그대로), `Version n of N`, 저장 시각, 상태, summary·purpose를
  보입니다. 상태는 철회, 파일 무결성, 작성자가 준 content_status, 묶음의 `n of N complete`이며 하나로 합치지 않습니다. 목록은 본문을 읽지 않고,
  최근 50개 밖은 `lists/reports-<n>.html`로 잇습니다. 저장된 버전 없이 시도(prepared·incomplete)만 있는 Report도 보입니다.
  최신 버전의 진입 파일이 HTML·SVG이고 그 버전이 철회되지 않았으면 그 행에서 원본을 새 탭으로 엽니다(`Open in a new tab`, 아래 **HTML·SVG 열기**).
  철회된 버전은 Report 페이지가 철회를 알린 뒤에 엽니다.
- **Report 페이지** `reports/<id 줄임>-<sha256 10자>.html`:
  - 버전은 [C15](#c15-버전-기록-kit-0190-99)의 공통 표현(`Version n of N`, 띠와 목록)입니다. 많으면 C13의 길어지는 목록처럼 최신 20개 뒤를 접고
    첫 버전은 접지 않습니다(kit 0.32.1, #172. 전에는 5개를 넘으면 첫 버전과 최신 사이를 한 줄로 접음). n/N은 완료 이벤트 순서이고,
    철회·복원·다시 빌드로 바뀌지 않습니다. manifest가 완료 기록이 묶은 것과 다르거나 읽히지 않는 버전도 번호를 지키고 그 문제를 보이며 본문은 만들지 않습니다. 버전마다 `#v-<revision_id>` 구역이 있고 최신만 열려 있습니다.
  - 구역은 본문보다 먼저 그 버전의 시점·범위를 보입니다: `Created at`, 저장, `Based on`(as_of_seq·CONTEXT.md 버전·참조 수), scope·generation(쓴
    그대로의 JSON), summary·purpose·change_reason, content_status, 작성 주체, 상태, 파일 무결성, 검토는 별도 기록이라는 문장.
  - `Evidence`: based_on.refs를 지금의 기록으로 판정한 배지입니다. 참조가 없으면 "근거를 가리키지 않음(연결 없음)"이라고 적습니다. 인용은 결론의 확인이
    아닙니다.
  - 묶음: members에서 센 `n of N complete · 실패 · 미생성`과 구성원 표(member_key·상태·사유·scope는 쓴 그대로, complete는 그 구성원 Report 페이지의
    정확한 버전으로 가는 링크와 판정)입니다. 구성원 관계는 문서의 근거가 아니고 근거 수를 늘리지 않습니다. JS 없이 읽힙니다. 접은 구성원 표와
    근거·파일 목록은 C13의 길어지는 목록 규칙을 따릅니다(#172).
  - 파일: 원본은 복사하지 않고 `artifacts/reports/<id>/<revision>/content/<path>`를 바로 가리킵니다(본문 문서의 링크용 사본만 보기 폴더에 있음). 링크는
    경로의 각 부분을 인코딩해 이름의 `#`·`%`도 이름으로 읽힙니다(kit 0.32.1, #168; 프로젝트 안 파일로 가는 Workspace의 링크가 모두 같음). 크기·sha256,
    본문 파일 표시. HTML·SVG는 새 탭으로 열고 곁에 `Download`(`download`) 링크를 둡니다(아래). 그 밖에 브라우저가 실행할 형식(스크립트·모르는 형식)은
    `download`로 링크합니다. kit의 metadata sidecar는 빼고 보입니다.
  - 앞 버전과의 비교: 둘 다 글(`.md`·`.markdown`·`.txt`)이고 파일이 저장한 그대로면 더하고 뺀 줄 수를 보이고(본문의 글은 페이지에 넣지 않음), 아니면
    비교하지 않는다고 적습니다.
  - `Who cites it`: 그 버전을 인용한 기록 수입니다. 완료 이벤트(`about`), 철회·복원(`updates`), 묶음 구성원(`includes`)은 인용이 아닙니다.
  - 저장 시도(prepared·incomplete)는 버전이 아니며 따로 보입니다.
- **본문**: Workspace 페이지에 넣지 않습니다(소유자 결정 2026-10-21, [#19](https://github.com/handochan/aelix-analytics/issues/19#issuecomment-6305151201)).
  주입한 ReportRenderer(진입점이 주지 않으면 kit의 StaticReportRenderer)가 버전마다 별도 문서 `reports/<…>/<revision>/preview/report.html`
  (Content-Security-Policy 유지)을 만듭니다. 그 문서가 가리키는 파일의 사본이 같은 폴더의 `files/`에 있습니다(renderer는 폴더 밖 경로를 받지 않음).
  - 파일이 저장한 바이트가 아니면 본문을 만들지 않습니다. renderer에 넘기는 바이트를 넘기기 직전에 manifest의 sha256·크기와 대조합니다(앞 버전과의
    비교도 같음). HTML·SVG·기타 형식과 UTF-8이 아닌 글도 문서를 만들지 않고 원본만 둡니다.
  - 같은 바이트를 같은 `cache_key`의 renderer로 만든 문서는, 그 문서의 파일이 쓴 그대로일 때 다시 쓰지 않습니다(`view.json`에 파일 해시). renderer는
    선택 속성 `cache_key`(문자열)로 출력을 이름 짓고 출력이 바뀌면 키를 바꿉니다. kit의 StaticReportRenderer는
    `aelix_analytics.StaticReportRenderer/1`입니다. 키가 없는 renderer의 문서는 빌드마다 다시 만들고, 그런 빌드는 `--if-changed`로 건너뛰지 않습니다.
    키는 Workspace 지문에도 들어갑니다.
  - 없어진 버전의 폴더는 지웁니다. kit 0.32.1부터 지우는 것은 kit의 보기 폴더뿐이며, `reports/<이름>/` 아래의 다른 폴더는
    무엇이 만들었든 남기고 알립니다(#163, [C21](#c21-workspace의-정리-kit-0321-163)). `workspace/reports/` 아래의 링크(symlink·junction)는 따라가지 않습니다. 링크는 링크만 지우고, 링크인 보기
    폴더에는 본문을 쓰지 않습니다. 다시 빌드해도 `artifacts/reports`의 원본은 바뀌지 않습니다.
  - 버전 구역의 앵커는 그 버전의 접힌 `<details>`이며, 주소가 그 버전을 가리키면 열립니다. `Based on`의 CONTEXT.md 버전은 보존된 버전일 때만
    링크하고, 아니면 이름과 '보존되지 않음'을 적습니다. Report를 가리키지 않는 손상된 manifest는 페이지를 만들지 않습니다.
  - 본문 안의 위치는 URL 상태에 담지 않고 브라우저의 뒤로 가기가 지킵니다. 버전·구성원·페이지 위치는 [C11](#c11-선택-버전-관계와-workspace-복귀-kit-0150-18)대로
    돌아옵니다(`reports` 탭, `reports/` 페이지가 URL 상태에 들어감). 그만큼 설계의 '섹션 위치 유지'를 좁힌 것이며 소유자가 받아들였습니다.
  - 본문 문서의 `<title>Report</title>`과 다운로드 목록은 renderer의 글이라 화면 언어를 따르지 않습니다(C17의 StaticReportRenderer).
- **HTML·SVG 열기**(kit 0.32.1, #168, 소유자 결정 2026-11-09): 진입 파일이 HTML(`.html`·`.htm`)·SVG인 버전은 파일 구역의 `Open the report in a new tab`과
  Reports 탭의 그 행의 `Open in a new tab`(철회되지 않은 최신 버전)이, 파일 표에서는 HTML·SVG 파일마다 그 이름이 보존 원본 `artifacts/reports/<id>/<revision>/content/<path>`를
  `target="_blank" rel="noopener noreferrer"`로 엽니다(`download` 없음). 파일 표의 `Download` 링크는 그대로 있습니다.
  - 파일을 직접 여는 것과 같습니다. 원본을 복사하거나 고치지 않고 Workspace 페이지(DOM)에 넣지 않으며, 첨부(그림·CSS·다른 페이지)의 상대 경로는
    보존 폴더에서 그대로 동작합니다. 작성자의 스크립트는 그 탭에서 돕니다. Markdown 본문 문서의 CSP, 공유본의 HTML 거절([D4](#d4-report묶음-범위의-공유본-kit-0270-20-pr4)의
    `report_not_shareable`), 저장 형식은 바뀌지 않습니다. SVG는 HTML처럼 스크립트를 돌리는 문서라 같이 다룹니다(renderer의 `html_download_only`도 둘을 함께 씀).
  - 버전의 파일이 저장한 바이트이고 manifest를 믿을 수 있을 때만 엽니다(본문 문서를 만드는 조건과 같음). 아니면 전처럼 내려받기 링크만 둡니다.
    이 판정은 빌드 때의 것이라 빌드 뒤에 바뀐 원본은 다음 빌드 전까지 바뀐 채로 열립니다.
  - 한계: kit은 Workspace를 `file://`로 엽니다. 그 탭이 `file://`에서 Workspace와 얼마나 떨어지는지는 브라우저가 정하며 kit이 격리를 더하지 않습니다.
    Chromium·Firefox·WebKit은 `file://` 페이지끼리 localStorage를 함께 써서(Playwright로 확인), 보고서 스크립트가 Workspace가 거기 둔 보기 설정(화면 언어,
    live 새로 고침)을 읽고 바꿀 수 있습니다.
    누가 Workspace를 `file://`이 아닌 로컬 HTTP 서버로 열면 보고서의 스크립트가 Workspace와 같은 origin에서 돌아, 그 origin의 브라우저 저장소(localStorage 등)와 같은 서버가
    내주는 다른 파일에 닿을 수 있습니다.
- **연결**: report_revision 참조 배지는 그 버전 구역으로, 관계 페이지의 Report 버전은 Report 페이지로 갑니다(`Report version`, `Open report version`).
  Timeline의 완료·철회 기록도 그 배지로 이어집니다.
- **두지 않는 것**: Workspace 안의 공유 진입점(Report 공유본은 kit CLI의 build, [D4](#d4-report묶음-범위의-공유본-kit-0270-20-pr4)), HTML·SVG를 Workspace 페이지
  안에 넣거나 격리(sandbox·별도 origin)해 보이는 것(원본을 새 탭으로 열기만 함), Markdown 그림 표시(renderer가 `img-src 'none'`), 목차·컬럼 선택기. Report를 저장했다고 결론이 검토되거나 원본 데이터가 보존되는 것이 아닙니다.

### C20. Workspace의 publication 기록과 폴더 관찰 (kit 0.26.0, #20 PR3)

[ADR-0014 §6](decisions/0014-publication-record-contract.md#6-publication-참조-판정--oq20-adr-0006-4의-예외)의 표시입니다.
Timeline·종류별 목록의 publication 완료 행과 그 기록의 관계 페이지는 완료 기록 상태와 현재 폴더 검사 상태를 따로 표시합니다.
publication 참조 배지와 관계 카드도 원래 참조 판정(`resolved` 등), 완료 기록(`complete`·`incomplete`와 사유), 폴더
(`same`·`changed`·`missing`)을 함께 표시합니다. `resolved`는 기록된 패키지 정체성을 찾았다는 뜻이며 현재 무결성·게시 성공이 아닙니다.
검사하지 못한 것은 `Not checked`입니다. Workspace 생성 시 관찰이라는 문구를 두고, `--if-changed`도 참조 대상의 폴더 검사를 다시 하여
바뀐 관찰을 표시합니다. 영어·한국어 카탈로그를 함께 사용하며 사용자 본문과 ID는 그대로 둡니다. Reports 탭·Report 버전과 구별합니다.
폴더의 모든 파일 바이트와 해시는 매번 다시 읽고 대조하므로 크기·mtime을 보존한 변조도 관찰합니다. 한 번의 생성에서는
fingerprint와 화면이 같은 기록 모델·폴더 관찰을 사용하며, 같은 바이트·역할·경로의 파싱 결과만 메모리에서 재사용합니다.
이 재사용은 디스크 캐시나 stat으로 바이트 검사를 생략하지 않습니다.

### C21. Workspace의 정리 (kit 0.32.1, #163)

Workspace를 다시 빌드할 때 kit은 자기가 만든 것만 지웁니다. 사람이나 다른 도구(skill·bash·쓰기 도구 등)가 둔 파일은 무엇이 만들었든 남깁니다.
- 페이지 폴더(`runs/`·`data/`·`relations/`·`lists/`·`scripts/`·`reports/`)에서 이번 빌드가 만들지 않은 `*.html`은 kit 페이지일 때만 지웁니다.
  kit 페이지는 일반 파일이고(FIFO 등은 열지 않음), 앞 4 KiB 안의 `<html` 태그에 `data-root`와 `data-build`가 있으며(kit 0.1.0부터),
  `data-page`가 있으면 그 값이 그 파일의 Workspace 안 경로입니다(2026-10-11부터). 그래서 `data-page`가 있는 kit 페이지를 다른 이름으로 복사한 것은 남고,
  그 전 kit의 페이지(`data-page` 없음)는 이름으로 구별하지 못해 사본도 지웁니다. 이름의 대소문자만 바꾼 kit 페이지도 사본처럼 남습니다.
  링크는 전처럼 링크만 지우고 대상은 건드리지 않습니다(kit은 페이지를 링크로 쓰지 않음).
- `reports/<이름>/` 아래에서 지금 버전의 것이 아닌 폴더는 kit의 보기 폴더일 때만 지웁니다([C19](#c19-workspace의-reports-탭과-페이지-kit-0250-19-pr3)):
  기록에 있는 Report 버전의 보기 폴더 이름(`<페이지 이름>/<revision_id>`)이거나, 그 안의 `view.json`이 kit의 표식으로 바로 그 폴더의 Report와 버전을
  가리킬 때입니다. 그래서 표식을 쓰기 전에 멈춘 빌드의 폴더도 그 버전의 바이트가 바뀌면 지워지고, 사용자 폴더에 우연히 있는 `view.json`은 표식이 아닙니다.
  비어 있는 `reports/<이름>/` 자체는 전처럼 지우고, 그 아래의 다른 폴더는 비어 있어도 남깁니다. 링크는 전처럼 링크만 지우고 대상은 건드리지 않습니다.
  kit이 만든 보기 폴더 안은 kit의 것으로 보고 다시 씁니다.
- 남긴 것은 빌드 결과의 `unmanaged`(`{count, paths}`, 경로는 정렬한 앞의 20개, 폴더는 `/`로 끝남)에 있습니다. kit CLI(`render`·`run`·`import`·`record`·`demo`·`reports save`·`update`·`clean`)가
  JSON 줄 뒤에 stderr로, 확장이 `/analytics render`와 `analytics_run`·`analytics_import`의 응답 머리에 한 줄로 알립니다(`core.unmanaged_line`, 경로의
  제어 문자는 이스케이프). Workspace는 기록에서 다시 만드는 화면이라 그 파일을 Report로 보이지 않으니 문서는 Report로 저장하라는 안내입니다.
  막거나 실패시키지 않습니다. `--if-changed`가 건너뛴 빌드는 알리지 않습니다.
- 한계: 기록에서 사라진 Report 버전의 폴더 가운데 표식을 쓰기 전에 멈춘 것은 남고 알림에 듭니다. `workspace/` 최상위와 `.html`이 아닌
  파일은 전에도 지우지 않았습니다. 남긴 파일은 Workspace에 보이지 않고, 기본 `.gitignore`가 `workspace/`를 제외하므로 git에도 남지 않습니다.

### C22. 관찰된 활동 (kit 0.32.1, #171)

[ADR-0015](decisions/0015-observed-activity-outside-the-kit.md)의 쓰기와 최소 읽기입니다. 관찰된 활동(`observed_activity`)은 활성 프로젝트에서
모델이 aelix `bash` 도구로 실행했고 kit이 run으로 기록하지 않은 명령 하나를 확장이 그 호출의 앞뒤에서 본 기록입니다. 남기는 것은 가린 명령 글,
관찰 창의 시각, 그 창에 바뀐 파일, 명령이 가리킨 스크립트의 바이트입니다. 입력·환경·출력은 남기지 않으며 run이 아닙니다(재실행·`rerun_of`·
확정 연결의 대상이 아님). 쓰기는 확장(`tool_call`·`tool_result`, A)이 stdlib 전용 `observed.py`를 별도 스레드에서 부르고, 기록은 공통 writer의
operation `observe`로만 씁니다.

- **기록 조건**: 활성 프로젝트가 이 kit이 쓰는 프로젝트이고(`admit(side=True)`: 읽기 전용·옛 형식·전환 미완료·표식 충돌이면 상태를 보지도 쓰지도
  않음), 도구가 `bash`이며 `tool_result`가 왔고, 다음 가운데 하나가 참일 때: `analysis_command` — C5의 판정으로 kit을 거치지 않은 Python이 있고 그
  Python 단순 명령이 모두 패키지·환경 관리나 버전 조회(`pip`·`uv pip|sync|add|remove|lock|venv`·`python -m pip`·`--version`·`-V`)는 아니며,
  aelix 작업 디렉터리가 프로젝트 안이거나 명령이 프로젝트 안의 파일을 가리킴. 나누어 읽지 못한 줄은 C5처럼 글 전체로 판정하고 관리 명령으로
  빼지 않습니다. `changes` — 관찰 범위에서 바뀐 파일 가운데 같은 창의 run·가져오기로 설명된다고 확인되지 않은 것(`unexplained`·`unknown`)이 있음.
  `observation_off` — 그 세션의 변경 관찰이 꺼졌고 아직 어느 관찰도 그것을 기록하지 않았음(끈 호출이 기록을 남기지 못했으면 그 세션의
  다음 관찰이 기록합니다). 앞뒤 상태를 아예 보지 않는 것은 줄 전체가 kit 명령줄 하나(`analytics`·`bin/analytics`·
  `python -m aelix_analytics`, `uv run`과 그 옵션 포함, `-c` 없음)일 때뿐입니다. 다른 확장이 막았거나 취소로 `tool_result`가 오지 않은 호출은 기록하지
  않고 남은 앞 상태를 `tool_execution_end`·`agent_end`에서 버립니다. write·edit 도구와 사람의 `!` 명령은 관찰하지 않습니다.
- **형식**: `analytics.event/2`의 `kind: observed_activity`, `actor: system`·`actor_basis: declared`·`means: hook`·`session`(그 aelix 세션), `refs: []`.
  `text`는 `Observed outside the kit: bash "<가린 명령 앞 160자>" — N files changed while it ran`(바뀐 것을 보지 못했으면 `— changes not observed`,
  300 bytes 이하). `details`는 [기록 schema](schemas/analytics-records.schema.json)의 `observed_activity_details`(`contract: observed_activity/1`)이고
  모든 필드가 필수입니다: `activity_id`(`act-`와 소문자 ULID), `performer`(`{actor: agent, tool: bash, tool_call_id}`), 관찰 창의 `started_at`·
  `ended_at`·`duration_ms`(명령 자체의 시작·끝이 아님), `cwd`(프로젝트 상대 경로, 루트는 `.`; 밖이면 `null`과 `cwd_outside: true`),
  `command`(가린 글의 인라인 4 KiB, 가린 전문의 `bytes`·`sha256`, `inline_complete`·`truncated`·`changed_after_start`, `redaction`), `result`
  (`is_error`·`exit_code`: aelix가 준 것만), `reasons`, `window`(`seq_before`·`seq_after`: 창 앞뒤 journal의 마지막 완료 줄 seq), `changes`, `scripts`,
  `mentioned`, `session_observation`(`on`·`off`), `captures`(첨부마다 `{path, role, bytes, sha256}`).
- **첨부**: 긴 명령 글(`command.txt`, 가린 전문 1 MiB까지), 인라인 12 KiB를 넘는 변경 목록(`changes.json`, 10,000개까지), 3 KiB·2 KiB를 넘는
  스크립트·언급한 파일 목록(`files.json`), 스크립트 사본(`scripts/<정체성 경로>`)은 `.analytics/observed/<activity_id>/`를 배타적으로 만들어 먼저
  쓰고, 그다음 journal 잠금 안에서 이벤트를 덧붙입니다. **이벤트가 커밋 지점**이며 이벤트 없는 폴더는 개수·읽기에 쓰지 않습니다. 이벤트가
  없다고 확실할 때(커밋 시작 전, 줄을 쓰기 전의 거절)만 자기 폴더를 지웁니다. 줄을 쓰기 시작한 뒤의 오류(쓰기가 끊김, 잠금 해제 실패)는
  폴더를 남기고 결과를 `unconfirmed`로 둡니다(이벤트가 있으면 그것이 가리킴). 직렬화한 `details`가 24 KiB를 넘으면 수와 첨부 digest만 둔 최소 details로 쓰고 목록은 첨부에 둡니다.
  `.analytics/observed/`는 새 템플릿의 `.gitignore`에 없으므로 git이 추적하는 프로젝트 이력입니다.
- **앞뒤 상태**: run의 출력 비교와 같은 이름 공간·규칙(`tree_state.py`: 관리 영역·`scripts/`·프로젝트 자신의 파일과 표식을 뺀 모든 파일, 링크 경계
  포함)으로 `{정체성 경로: (크기, mtime_ns, st_ino)}`를 비교합니다(`st_ino`가 0이면 그 칸은 비교하지 않음). 창에서 생기거나 없어진 경계는
  `links_changed`로 세고 그 아래 파일을 run과 같은 규칙으로 다룹니다. 앞에 있던 파일의 뒤 stat이 없음 말고 다른 오류로 실패하면 `unreadable`이며
  `deleted`가 아닙니다(앞에도 stat하지 못한 파일은 변경이 아님). 정체성(`st_ino`)이 호출마다 달라지는 파일 시스템(일부 FUSE·네트워크 마운트)에서는
  바뀌지 않은 파일도 매번 `modified`(`same_bytes_possible`)로 보이며, run의 출력에도 같은 한계가 있습니다(C2). 바뀐 파일은 캐시를 보지 않고 바이트를 읽어 해시하고 그 결과로 캐시 항목을 새로 씁니다. 해시 전후의 stat이 뒤 상태와 다르면 `unstable`
  (`sha256: null`)입니다. 크기·mtime이 같고 정체성만 바뀐 파일은 시작 바이트를 이 창에서 읽었고(명령이 가리킨 파일) 같으면 변경이 아니고, 아니면
  `same_bytes_possible: true`의 `modified`입니다. 변경마다 `explanation`은 창의 줄에 완료된 run의 `outputs`(경로·sha256)나 가져오기(경로·sha256과 그
  `.meta.json`)와 같으면 `explained`(`by: {type: run|dataset_import, id}`), 창의 줄을 모두 읽었고 해시가 있으며 맞는 것이 없으면 `unexplained`,
  해시가 없거나 창·run 기록을 읽지 못했으면 `unknown`(`reason`)입니다. 지운 파일도 같아서, run 기록을 읽지 못한 창의 삭제는
  `unknown`(`run_record_unread`)입니다. 해시의 합 상한은 실제로 읽은 바이트로 셉니다(읽는 동안 커지는 파일도 상한에서 멈춤).
  명령이 이름을 든 바뀐 파일(명령 글이나 셸이 읽은 낱말에 그 이름이 있음: heredoc·리디렉션의 대상, 이스케이프한 이름, 스크립트)은 1 MiB 이하면
  그 바이트에 가림 규칙을 적용해, 걸리면 해시도 크기도 남기지 않습니다
  (`hash: withheld`, `reason: secret_like`). 창은 이 도구 호출이 도는 동안 바뀐 것이지 이 명령이 썼다는 뜻이 아닙니다.
  aelix 0.1.1은 백그라운드 실행(`bash`의 `run_in_background`, `job`·`job_stop` 도구)을 기본으로 켭니다(0.1.0은 확인하지 않음). 그렇게 시작한
  호출은 명령을 시작만 하고 돌아옵니다. 그 호출도 위 조건대로 기록하지만(기록에 백그라운드라는 표시는 없음), 창은 시작하는 동안뿐이라
  명령이 나중에 바꾼 파일은 창 밖입니다(다른 bash 호출의 창에 보이거나 보이지 않음). 모델에 가는 안내는 그 인자(`run_in_background`)를 보고
  시작만 했다고 말합니다(#170의 다시 실행 권유 없음). `job` 도구는 관찰하지 않습니다. 끄려면 aelix 설정 `backgroundJobs.enabled: false`입니다.
  안내는 그 인자를 준 hook 사건으로 시험했고, aelix의 실제 백그라운드 실행으로는 시험하지 않았습니다
  ([#221](https://github.com/handochan/aelix-analytics/issues/221)).
- **스크립트와 언급한 파일**: 최종 명령(다른 확장이 바꾼 뒤)의 단순 명령 낱말(C5의 읽기, 확신하지 못하는 줄은 공백으로 나눔)을 aelix 작업 디렉터리와
  그 앞의 글자 경로 `cd X`·`pushd X`·`Set-Location X`로 풉니다. 따라갈 수 없는 이동(변수·`cd -`) 뒤의 상대 이름은 `mentioned.unresolved`로만
  셉니다. 접미사 `.py`·`.sql`·`.r`·`.jl`·`.sh`·`.ipynb`인 이름은 `scripts`에 `{name, path, bytes, sha256, hash, captured, stable, copy, copy_reason,
  outside}`로 남습니다: `tool_call` 때 있으면 그 바이트(`captured: before`, 끝에 상태가 같으면 `stable: true`), 시작 때 없던 것은 끝의 바이트
  (`captured: after`). 사본은 git이 무시하는 파일(프로젝트 디렉터리에서 `git check-ignore` 한 번: 프로젝트를 담은 저장소의 규칙도 셈. git이 없거나
  답하지 못할 때만 새 템플릿이 무시하는 자리, `ignored`), 비밀일 수 있는
  이름(`secret_name`, 해시도 없음), 가림 규칙이 걸리는 바이트(`secret_like`, 해시·크기도 없음), `.ipynb`(`notebook`, 해시만), 상한(8개·파일당 1 MiB·합
  4 MiB, `over_budget`)에는 만들지 않습니다. 같은 바이트는 사본 하나를 가리킵니다. 프로젝트 밖의 스크립트는 마지막 이름·바이트 수·sha256만
  (`outside: true`, 경로·사본 없음) 둡니다. 스크립트가 아닌 프로젝트 안 파일은 `mentioned`에 경로만 둡니다(읽었다는 주장이 아님).
- **가림**(rules_version 1): 저장·해시 전에 명령 글을 가립니다(`[redacted]`, 수는 `redaction.count`). 이름에 token·secret·password(passwd·passphrase)·
  credential·auth·api key·access key·private key·signature가 들거나(구분자 `_`·`-` 무시) `_KEY`로 끝나는 변수·옵션·사전 키·헤더의 값,
  `-u user:password`의 비밀번호, URL의 비밀번호와 모든 질의 매개변수 값, `Authorization`·`Proxy-Authorization`·`Cookie` 헤더와 `Bearer`·`Basic` 뒤의 값,
  PEM 개인 키, JWT 꼴, `AKIA`·`ASIA`, `ghp_` 등 GitHub, `glpat-`, `sk-`(`sk-ant-` 포함)·`sk_live_`·`rk_live_`, `xox?-`, `AIza`, `hf_`, `npm_`입니다.
  값은 셸의 한 낱말 전체입니다: 따옴표·이스케이프 안의 공백과 `,` 같은 구분자까지(`API_TOKEN=a,b`, `-u 'user:a b'`) 가립니다. 헤더 규칙은 이름과
  콜론만 맞추므로 앞의 다른 `name:`(`note:`, `https:`)이 뒤의 헤더를 가리지 않고, `api-key:`·`PRIVATE-TOKEN:`과 따옴표 안의 헤더 이름 키
  (`{"Cookie": …}`)도 가립니다. 규칙마다 긴 글을 한 번만 읽습니다(긴 하이픈 줄에서도 명령 길이에 비례하는 시간).
  가리기 전의 글·해시·길이는 남기지 않습니다. 비밀일 수 있는 이름의 파일(`.env`·`.env.*`, `*.pem`·`*.key`, `.netrc`·`.pgpass`, `id_rsa*`·`id_ed25519*`,
  `credentials*`, 이름에 `secret`)은 변경·스크립트 목록에 경로·변경 종류·크기만 두고 해시하거나 복사하지 않습니다(`withheld`). 거부 목록이라 모든
  비밀을 잡지 못합니다(위치 인자 `mysql -pVALUE`, 이름 없는 문자열, 인코딩한 값). rules_version 2 후보로 남긴 꼴: `os.environ["X_TOKEN"]="V"`,
  `https://TOKEN@github.com`, ODBC `PWD=`, `AccountKey=`, `aws configure set … V`, `docker login -p`, `sshpass -p`, Slack webhook 경로.
  출력(stdout·stderr)은 남기지 않습니다.
- **상한과 대기**: aelix는 두 hook을 기다리므로 확장이 기다리는 쪽에서 강제합니다. 활성 프로젝트의 해석과 쓰기 판정도 그 작업 안에서 합니다.
  앞 상태는 2초·항목 20,000개, 뒤 상태·해시·쓰기는 합해 3초(해시
  합 256 MiB, journal 잠금은 남은 시간 동안 기다리지 않는 시도)입니다. 상태 보기는 디렉터리 항목을 정렬하기 전에 하나씩 세며 상한에서 멈추고 그 관찰은
  `changes.state: not_observed`(`reason`)입니다. 작업은 데몬 스레드에서 하고 상한이 지나면 취소 표지를 세워 버립니다. 버린 작업이 남아 있는 동안 새
  관찰은 상태를 보지 않고(`busy`), 그 동안의 기록도 쓰지 않습니다(한계). 대신 조용히 빠지지 않게, 그렇게 건너뛴 호출과 기록을 쓰지 못한 호출
  (`timeout`·`unconfirmed`·`journal_busy` 등)은 그 호출의 telemetry 줄에 `observation_skipped`로 남고, `busy`로 건너뛴 수는 현황 줄
  (`…; N bash calls skipped while an observation was still running`)에 셉니다. 그 동안 기록이 없어도 프로젝트는 마지막으로 쓰기를 판정한 프로젝트로 봅니다. 커밋(덧붙이기)이 시작되기 전에 버린 작업은 이벤트를 쓰지 않으며, 시작된 뒤
  상한이 지나면 알림이 "could not confirm whether the observation was recorded"라고 말합니다. 항목 수 상한을 넘거나, 세션의 첫 상태 보기를 뺀 연속
  3번의 시간 초과면 그 세션의 변경 관찰을 끄고 `observation_off`를 기록합니다. 상태 보기의 시간 초과는 작업이 제때 끝내면 작업이, 기다리는 쪽이
  포기하면 기다리는 쪽이 한 번만 셉니다. 끈 뒤에는 분석 실행 조건으로만 기록합니다. `tool_result`
  처리기가 취소되면 결과를 바꾸지 않고 취소를 올립니다. 처리기는 `error_mode="continue"`로 등록하고 관찰의 실패는 #170의 안내만 남깁니다.
- **floor와 호환**: 이 kind의 첫 쓰기가 표식의 `min_writer_version`을 0.32.1로 올립니다(ADR-0015 결정 12: kit 번호를 올리지 않는 예외). 그 뒤 0.32.1
  미만의 writer는 `writer_too_old`로 거절되고, 이 kind를 모르는 reader는 그 줄을 `unsupported`(`unknown_kind`)로 보존·계수하며 다음 seq는 그 줄
  뒤입니다. 이 kind를 구현하기 전의 0.32.1 체크아웃은 같은 번호로 이 프로젝트에 쓸 수 있습니다(한계).
- **읽기**(PR-1): reader는 `observed_activity`를 아는 kind로 읽고(`relations.observed_activity_problem`), `details`를 해석하지 못하는 줄은 기록으로는
  보이지만(목록·인용) 관찰로 세지 않습니다. 상태 재생·철회·정정의 대상이 아닙니다. `analytics_status`(인자 없는 현황)와 kit의 `status`는 최근 기록
  목록에서 관찰을 빼고 한 줄로 셉니다: `observed outside the kit: N (latest eK; M with changes no run recorded; changes not observed in S sessions) —
  part=records kind=observed_activity`(0이면 줄 없음). 확장의 telemetry 수 안내(`python was run through bash …`)는 이 줄로 바뀌었습니다. A2의
  `part=records kind=observed_activity`가 관찰을 같은 cursor 규칙으로 읽습니다. 맥락 블록은 현재 세션의 관찰이 있을 때만 그 수·최근 id·입력과
  환경이 포착되지 않았다는 말과 `analytics_run` 안내, 그 세션의 변경 관찰을 껐으면 그 사실을 한 줄로 넣습니다. 출처 추적의 관찰 후보는 C18입니다.
- **Workspace**: Timeline과 종류별 목록(`lists/kind-observed_activity-<n>.html`, 종류 필터의 `Observed activity`)의 행은 kit이 만든 글, 배지
  `Outside the kit`(글자로도), 바뀐 파일 수와 그 가운데 run·가져오기가 기록하지 않은 수(보지 못했으면 `Changes not observed`와 사유), 창의 시각,
  "Inputs and environment not captured"를 보이고 작성 주체는 `system`입니다. 기록 페이지(관계 페이지)의 `Observed outside the kit` 절은 가린 명령과
  첨부 전문(`command.txt`) 링크, 가린 값의 수, 작업 디렉터리, 창과 그 길이, aelix가 준 종료 코드·오류, 기록한 이유, 세션의 변경 관찰, 스크립트
  (사본 링크나 사본이 없는 사유, 시작·끝의 바이트, 창 안에서 바뀌었으면 그 표시), 바뀐 파일(데이터셋이면 그 페이지, 설명한 run의 링크, 설명 상태,
  해시가 없으면 그 사유, 인라인 밖의 수와 `changes.json` 링크), 명령이 가리킨 다른 파일과 따라가지 못한 이름의 수, 남기지 않은 것의 고정
  문장을 보입니다. 확인하지 못한 변경만 있는 관찰은 "could not check"로 말하고 행에 그 수를 둡니다. 최소 details처럼 목록이 `files.json`에 있으면
  보이지 않는 수와 전체 목록 링크를 둡니다. `details`를 해석하지 못하는 행과 페이지는 그렇다고 말합니다. Evaluation의 Record coverage는 관찰
  수(최근 6개 링크), 설명되지 않은 변경이 있는 관찰 수, 변경을 보지 못한 관찰 수(사유별), telemetry가 관찰을 건너뛰었거나 기록을 쓰지 못했다고
  남긴 호출 수(`observation_skipped`, 사유별), 그리고 변경 관찰을 끈 세션마다 끈 관찰·세션 파일 이름·그 뒤의 bash 호출 수(telemetry의 `session`·
  `tool`로 세며, 호출의 시작(`ts` − `ms`)이 그 관찰의 창 끝보다 뒤인 것만: 끈 호출 자신과 `ms`가 없어 시작을 놓을 수 없는 줄은 세지 않음.
  telemetry가 그 뒤의 관찰보다 적으면 관찰 수로 "at least")를 보입니다. 관찰이 하나도 없어도 건너뛴 호출 수는 보입니다. telemetry의 `Tool usage`·
  `Possible workarounds`는 그대로입니다.
- **공유본**: read·evidence 두 프로필 모두 관찰을 담지 않습니다(`PROJECT_KINDS` 밖). 정상 관찰 줄은 공유본의 내용 기준(`content_seq`)에서 빠지므로
  관찰만 더한 뒤의 다시 build는 내용 해시가 같습니다([ADR-0014](decisions/0014-publication-record-contract.md) 결정 2의 닫힌 집합 개정). `details`를
  해석하지 못하는 관찰 줄과 `unsupported`·복구한 줄은 빼지 않습니다.
- **주장하지 않는 것**: 입력(무엇을 읽었는지), 환경, 재현성, 실행한 바이트(사본은 시작이나 끝의 바이트), 인과(창에 바뀐 파일은 그 명령이 썼다는
  증거가 아님), 완전성(관찰 범위 밖, 상한을 넘은 부분, 꺼진 세션의 Python 아닌 명령, 도구 호출 뒤의 백그라운드 쓰기, 크기·mtime·정체성을 모두
  보존한 바꿔 쓰기, `tool_result`가 오지 않은 호출, 버린 작업, 커밋 뒤 결과를 모르는 관찰), 출력·검사·검토. `result.is_error`는 aelix가 준 도구
  결과일 뿐입니다.

### C23. Aelix 마크 (kit 0.32.1, #204)

kit이 만드는 페이지에 Aelix 마크가 있습니다(2026-11-20 소유자 결정). 마크는 aelix 브랜드의 마크([aelix-ai `docs/assets/brand/`](https://github.com/handochan/aelix-ai/tree/main/docs/assets/brand))이고,
브랜드가 그 SVG에서 만든 48×48 PNG를 바이트 그대로 씁니다(`src/aelix_analytics/brand.py`). 색·비율을 바꾸지 않습니다.
- **탭 아이콘**: Workspace의 모든 페이지, 공유본의 모든 kit 페이지([D5](#d5-독자-환경과-브라우저-kit-0280-20-pr5)), channel 페이지([D7](#d7-channel-페이지되돌리기저장한-대상-kit-0310-21-pr-3))의
  머리에 같은 `<link rel="icon" type="image/png" sizes="48x48" href="data:image/png;base64,…">`가 있습니다. 파일을 더하지 않으므로 폴더·ZIP·동기화한
  사본에서도 보이고, 공유본 페이지의 `img-src 'self' data:`는 그대로입니다. 공유본의 아이콘을 `data:`로 두는 까닭(WebKit이 사이트 루트의
  `/favicon.ico`를 요청하지 않게 함, D5)도 그대로입니다.
- **바닥글**: Workspace 페이지의 바닥글 "Aelix Analytics <버전>"과 공유본 페이지의 바닥글 앞에 16px 마크가 있습니다(장식 이미지, `alt=""`).
  공유본 바닥글은 "Aelix Analytics · This copy is a fixed snapshot. Its source may have changed."이고, 앞의 "Aelix Analytics ·"는 이 번호에서 더한 글입니다.
  channel 페이지에는 바닥글이 없습니다.
- 넣지 않는 곳: Report 본문 문서(`img-src 'none'`, C17), 사용자가 저장한 HTML Report와 Visualization, aelix의 터미널 화면.
- PNG인 까닭: 마크의 SVG는 그라데이션을 조각(`url(#aelix-strand)`)으로 가리키는데, 공유본의 패키지 검사는 `data:` 문서 안의 조각을 그 문서가 든
  페이지의 id에서 찾아 그 페이지를 거절합니다. 이 검사 동작은 바꾸지 않았습니다.
- **누출 검사의 예외 하나**: 공유본의 누출 검사(D2·D5)는 kit이 넣은 마크 URI와 정확히 같은 값만 건너뜁니다. 그 URI는 프로젝트의 것을 담지 않는
  고정 바이트인데, 글로 읽으면 `png`·`base64`와 base64 조각(`+`·`/` 사이의 `sw`·`v9` 등) 같은 짧은 낱말이 되어, 사본에서 뺀 항목의 ID가 그 낱말과
  같으면 모든 kit 페이지의 `link@href`에서 build가 멈췄습니다. 그 PNG는 `data:` 문서로서 전처럼 검사합니다. 그 밖의 값(사용자 HTML의 다른 `data:`
  URI 포함)은 전처럼 검사합니다.

## D. kit CLI

`uv run --project P python -m aelix_analytics --project P <command> …`. `PYTHONPATH`는 정확히 실행 루트 하나입니다: 체크아웃의
`<pack>/src`, 설치본의 `aelix_analytics/kit`(그 안에 package `aelix_analytics`의 사본이 있습니다). kit 0.2.0 전에는 모듈 이름이
`labkit`, 체크아웃의 실행 루트가 `<pack>/kit`이었습니다([ADR-0005](decisions/0005-names-first-storage-with-the-new-writer.md) 결정 7). 사람은 `bin/analytics`(체크아웃, POSIX)이나 설치본의 `analytics`(모든 플랫폼,
Windows에서는 `analytics.exe`)로 부릅니다(kit 0.3.0 전의 `bin/lab`). 두 진입점은 명령·인자·usage(바이트까지)·종료 코드를 같게 지키고 kit의
출력을 바이트 그대로 넘깁니다. 측정한 차이는 F의 사람용 진입점 행에 있습니다.

- 옛 이름의 환경 변수는 오류입니다(kit 0.3.0, [ADR-0005](decisions/0005-names-first-storage-with-the-new-writer.md) 결정 7). kit CLI는
  `LAB_PROJECT`·`LAB_ACTOR`·`LAB_SESSION`·`LAB_STYLE`·`AELIX_LAB_TRUST_FILE` 중 하나라도 (비어 있지 않게, 새 이름과 함께라도) 설정돼
  있으면 실행 가드 바로 뒤, 무엇도 쓰기 전에 `{"ok": false, "error": {"code": "env_renamed", "message": …, "hint": …,
  "details": {"renamed": {옛: 새}}}}`와 종료 코드 1로 멈춥니다. 신뢰 목록의 위치를 정하는 곳(`core.trust_file`)도 `AELIX_LAB_TRUST_FILE`에
  같은 오류를 냅니다. 사람용 `analytics`와 `bin/analytics`는 `LAB_PROJECT`·`LAB_ACTOR`·`AELIX_LAB_UV`에, 하위 명령과 `DIR`을 확인한
  뒤 kit이나 uv를 찾기 전에 stderr `analytics: <옛> was renamed <새> in kit 0.3.0 …; set <새> instead and unset <옛>`와 종료 코드
  2로 멈춥니다(두 진입점이 같은 바이트). SDK의 `project()`는 run 밖에서 `LAB_PROJECT`에 같은 문구의 `RuntimeError`를 냅니다.
  표는 `core.RENAMED_ENV`이고, 새 이름은 `AELIX_ANALYTICS_PROJECT`(둘이 하나로)·`_ACTOR`·`_SESSION`·`_STYLE`·`_TRUST_FILE`·
  `_RUNTIME_PATH`(옛 `AELIX_LAB_KIT`)·`_UV`입니다.

- 표식 판정(kit 0.7.0, B "표식 판정과 쓰기"). `--project`·`AELIX_ANALYTICS_PROJECT`·작업 디렉터리에서 위로 올라가 가장 가까운 표식
  (`analytics.json` 또는 `lab.json`)의 디렉터리가 프로젝트이고, 쓰는 명령(`run`·`import`·`record`·`render`·`demo`)은 무엇도 쓰기 전에, 분석
  라이브러리를 import하기 전에 그 디렉터리를 판정해 거절하면 종료 코드 1입니다: `no_project`, `migration_required`(kit 0.8.0부터 `lab.json`
  프로젝트, B. `details: {marker, format, operation, command}`), `writer_too_old`(kit 0.8.0부터: 표식의 `min_writer_version`이 이 kit의 번호보다
  높음, ADR-0006 1.3), `project_too_new`(모르는 가족·버전의 표식. `details: {marker, format}`. kit 0.7.0에서는 읽고 쓰지 않던
  `analytics.project/2`에도), `marker_invalid`(`details: {marker,
  reason, …}`, `reason`은 `unreadable`(`error`)·`unparsable`·`not_object`·`missing_field`(`fields`)·`bad_version`(`min_writer_version`)),
  `marker_conflict`(`details.markers`: 두 표식마다 `file`·`bytes`·`sha256`·`schema`, 있으면 `migration`. 읽지 못했으면 `unreadable`),
  #13의 둘째 PR부터 `migration_incomplete`(커밋하지 않은 전환의 목적지, `details`: `lock`과 `migrations`의 `id`·`step`·`source`). 읽는 명령
  (`status`·`context`·`query`)은 `no_project`·`marker_conflict`·`migration_incomplete`만 거절합니다. SDK의 `record`·`save`·`visualize`는 run 밖에서도 run 안에서도 호출마다 판정해 같은 코드의 `AnalyticsError`(`aelix_analytics.core`)를
  올리고, run 밖의 `analytics.project()`는 두 표식이면 `marker_conflict`입니다. run이 시작된 뒤 표식이 바뀌면 그 뒤의 SDK 쓰기는 스크립트의
  오류가 되고, 완료 이벤트와 노트는 journal 잠금 안의 판정에서 거절되어 `finalize_errors`에 남으며 run은 `incomplete`(`no_completion_event`)입니다.
  run은 run 잠금을 잡은 뒤 판정하고(다른 run을 기다린 run은 잠금을 얻은 때 다시 판정합니다), kit 0.8.0부터 run 기록(`run.json`)을 쓸 때마다
  표식이 `analytics.project/2`인지 봅니다: 아니게 되었으면 마지막 기록을 쓰지 않으므로 run 기록은 `running`으로 남고(`not_final`), 그 거절은
  응답의 `finalize_errors`(`run record: <code>: …`)에 있습니다. 표식의 `min_writer_version`만 올라갔으면 run 기록은 쓰고 완료 이벤트가
  `writer_too_old`로 거절됩니다.
- 실행 루트에서만 돕니다. 설치된 배포본 자신의 package(옆에 `kit/aelix_analytics/`를 둔 것)를 `python -m aelix_analytics`로
  부르면 어느 환경에서든 아무것도 쓰지 않고 거절합니다: `{"ok": false, "error": {"code": "not_runtime_root", …}}`, 종료 코드 1.
  설치 환경에서 분석 스크립트가 프로젝트 환경 밖에서 돌지 않게 하기 위해서입니다(ADR-0005 확인 1, 소유자 결정 2026-10-06).
  실행 루트의 사본을 다른 이름으로 부른 것(`python -m aelix_analytics.kit.aelix_analytics`)도 같은 오류입니다. 스크립트의
  `import aelix_analytics`가 실행 중인 run을 보지 못하기 때문입니다. 실행 루트를 `PYTHONPATH`로 준 호출은 프로젝트 환경 밖이어도
  돕니다(진입점, 체크아웃, 3.11 하한 시험). hint는 `analytics` 명령을 알립니다. 모듈을 직접 부르려면 실행 루트를 `PYTHONPATH`에
  두고 프로젝트 환경에서 부르라고 하고(`uv run --project <project> python -m aelix_analytics ...`), 실행 루트를 출력하는
  명령(`aelix_analytics._install.kit_dir()`)도 알립니다. 판정은 무엇이 실행되는지(패키지 이름과 옆의 사본)만 보고 프로젝트 환경인지는 보지 않습니다.
- 스크립트 API는 `import aelix_analytics`입니다(예시는 `import aelix_analytics as analytics`). 함수는 `read`·`scan`·`sql`·`save`·
  `datasets`·`project`·`path`·`run_id`·`record`·`visualize`입니다. kit 0.3.0 전의 `note`·`chart`는 `record`·`visualize`가 되었고(인자와
  기록은 같습니다. `visualize`의 `via`는 `lab.chart`) 별칭이 없습니다: package의 `__getattr__`가 import 없이 새 이름을 알리는
  `AttributeError`를 내고, `from aelix_analytics import note`의 `ImportError`를 포함해 그런 run의 `error.hint`가 새 이름과, 그 run을
  그대로 다시 실행하려면 0.3.0보다 앞선 kit이 필요하다는 것을 알립니다. `labkit`이라는 이름은 없고 별칭도
  두지 않습니다. `labkit`을 import하는 스크립트와, 그런 run 스냅샷의 재실행(`run --rerun-of`)은 `No module named 'labkit'`로
  실패하고, run 기록의 `error.hint`가 새 import와, 그 run을 그대로 다시 실행하려면 0.2.0보다 앞선 kit이 필요하다는 것을
  알립니다(ADR-0005 결정 9). 스냅샷의 바이트는 고치지 않습니다.
- stdout 마지막 줄이 JSON 하나: `{"ok": true, …}` 또는 `{"ok": false, "error": {code, message, hint?, details?}}`.
  스크립트의 stdout·stderr는 run 동안 파일로 돌려지므로 섞이지 않습니다. 이 줄은 CLI가 직접 UTF-8로 인코딩해 씁니다.
  이 줄에는 줄 끝 문자가 없습니다: JSON이 문자열 안에 그대로 두는 U+2028·U+2029·U+0085는 `\u2028`·`\u2029`·`\u0085`로
  이스케이프하고(같은 JSON 값), `str.splitlines()`가 줄을 나누는 나머지 문자(`\x0b`·`\x0c`·`\x1c`–`\x1e`)는 JSON이 이미
  이스케이프합니다. 그 밖의 문자는 `json.dumps(ensure_ascii=False)`가 쓴 그대로입니다([#32](https://github.com/handochan/aelix-analytics/issues/32) 1번).
  그래서 스크립트가 자기 stdout을 닫거나 떼어 내거나(`detach()`), 인코딩을 바꾸거나(`reconfigure()`), `write`를
  바꾸거나, 그 버퍼를 감싼 스트림이 run 뒤에 수거되며 버퍼를 닫아도 이 줄은 남고 그대로 읽힙니다. run 뒤에는 kit이
  만들어 둔 run의 stdout 버퍼로 한 번에 쓰고, 그 버퍼로 쓸 수 없으면 CLI 자신의 스트림으로, fd 1이 run을 시작할 때의
  파일을 더는 가리키지 않으면(스크립트가 fd 1에 직접 연 스트림이 수거되며 닫은 경우 등) kit이 따로 쥐고 있던
  디스크립터로 씁니다. Windows는 파이프나 콘솔끼리 구별하지 못하므로, 거기서는 fd 1이 닫혔거나 디스크 파일로 다시 열린
  경우만 알아챕니다.
  스크립트가 남긴 스레드가 run이 끝난 뒤 stdout에 쓰는 출력은, CLI가 결과를 쓰기 전에 쓴 것은 결과 줄 앞에, 그 뒤에
  쓴 것은 결과 줄 뒤에 오고 결과 줄 가운데에는 끼어들지 않습니다. run 동안 잡아 둔 `sys.stdout`(그것으로 만든 logging
  처리기, 그 버퍼를 감싼 스트림 등)으로 쓰든 `print()`로 쓰든, 파이프가 한 번에 받지 못할 만큼 결과 줄이 길어도
  그렇습니다. 다만 스레드가 그 버퍼를 감싸 직접 만든 스트림에 쓴 글은 그 스트림이 비워질 때 버퍼에 들어가므로, 결과보다
  먼저 썼어도 결과 뒤에 올 수 있습니다. 그 출력과 결과 줄이 run의 stdout 버퍼와 그 잠금을 함께 거치고, 결과를 쓸 때까지 run의 stdout 스트림이
  `sys.stdout`으로 남기 때문입니다(stdout이 파이프, 파일, POSIX 터미널일 때). 이 보장 밖에 있는 것: run의 스트림을
  거치지 않고 fd 1에 쓰는 출력(`os.write(1, …)`, C 코드, 스크립트가 fd 1에 직접 연 스트림), `-u`나 PYTHONUNBUFFERED로
  버퍼 없이 도는 kit, Windows 콘솔처럼 CLI의 stdout이 fd 1 위의 평범한 파일이 아닌 경우(결과는 CLI의 스트림으로
  씁니다), 스크립트가 run 안에서 stdout을 떼어 내거나 닫은 뒤의 `print()`(run 뒤에는 CLI의 스트림으로 갑니다),
  스크립트가 stdout 버퍼의 원시 파일을 떼어 내고(`sys.stdout.buffer.detach()`) 그 위에 만든 스트림(결과는 CLI의
  스트림으로 쓰므로 잠금을 나누지 않습니다), 스크립트가 남긴 시그널 처리기가 결과를 쓰는 도중에 출력하는 경우, 한
  프로세스에서 CLI를 여러 번 부르는 호스트(G).
  결과를 읽는 쪽이 읽기를 멈추면 결과와 그 스레드가 함께 기다립니다. 결과 줄까지 읽고 멈추어도, 그 스레드가 계속
  쓰는 한 CLI가 끝나지 않을 수 있습니다(이전 구현과 같습니다). 그 스레드가 결과 줄을 쓰는 사이에 버퍼를 먼저 잡거나,
  그 stdout으로 만든 logging 처리기를 logging이 끝날 때 비우면 기다림에 끝이 없습니다. kit이 끝날 때 이전 run의
  스트림을 비우는 일만 1초까지 기다립니다(F1). `run`이 준비 단계를 지나 출력을 run의 로그로 돌린 뒤에는(스크립트가 시작하지 못했어도)
  결과 줄 앞에 늘 빈 줄 하나를 쓰므로, 그 스레드의 출력이 줄바꿈으로 끝나지 않아도 결과와 한 줄에 붙지 않습니다. 그 밖의
  명령은 JSON 한 줄만 씁니다(`demo`는 예제 스크립트를 자식 프로세스로 돌립니다). 확장은 kit의 stdout을 LF에서만 나누고(LF
  앞의 CR은 버립니다) JSON 객체로 읽히는 마지막 줄을 결과로 받습니다. 그래서 U+2028·U+2029·U+0085를 그대로 쓴 이전 kit의
  결과 줄도 온전히 읽습니다. 앞뒤 공백을 지운 뒤에도 CR이 남은 줄은 결과로 받지 않습니다: kit의 결과 줄은 문자열 안의 CR을
  이스케이프하고, 이전 확장은 단독 CR에서 줄을 나눴습니다. 결과 뒤에 스크립트가 남긴 스레드가 출력한 JSON 객체 줄은 이전처럼
  결과로 오인될 수 있습니다(이제는 세 문자를 담은 줄도 그렇습니다). kit의 데모와 저장소 도구(`tools/platform_smoke.py`)·시험
  helper는 kit의 stdout을 텍스트 모드로 읽어, CRLF와 단독 CR이 LF로 바뀐 뒤 LF에서 나눕니다. 그래서 세 문자는 거기서도 줄을
  나누지 않습니다. 데모는 `{`로 시작하는 마지막 줄을 결과로 읽고, 그 줄이 JSON이 아니면 앞의 줄로 넘어가지 않고 실패합니다.
- 종료 코드: 0 성공, 1 처리된 오류, 2 사용법 오류, 3 run은 기록됐으나 `ok`가 아님, 130 중단. 스크립트가 남긴 데몬
  스레드가 run 뒤에도 stdout에 쓰고 있으면, 인터프리터가 끝날 때 결과 줄 뒤에서 SIGABRT(POSIX에서 134)로 끝날 수
  있습니다(이전 구현과 같습니다). `print()`로 쓰거나, `sys.stdout.buffer` 또는 그것을 감싸 만든 스트림으로 쓰는 스레드가
  그렇습니다. run 동안 잡아 둔 `sys.stdout` 자체로 쓰는 스레드는 그렇지 않습니다. 다만 CLI가 자기 stdout을 되찾는
  도중에 시그널 처리기가 예외를 올리면(두 번째 Ctrl+C 등) 그런 스레드도 SIGABRT로 끝날 수 있습니다.
- 명령: `init` `status` `context` `run` `import` `query` `record` `render [--if-changed]` `demo`, kit 0.8.0의 `migrate --to DEST [--dry-run]`.
  kit 0.3.0 전의 `note`·`report`는
  사용법 오류(2)입니다. Workspace를 다시 빌드한 결과는 결과 JSON의 키 `workspace`에 있습니다(kit 0.6.0부터. 그 전은 `report`): `render`는
  `{path, pages, build}`(kit 0.32.1부터 남긴 파일이 있으면 `unmanaged`도, [C21](#c21-workspace의-정리-kit-0321-163); `--if-changed`가 건너뛰면 `{path, skipped: true}`), `import`·`record`와 kit 0.32.1의 `reports save`·`update`·`clean`
  ([C16](#c16-불변-report-저장등록버전-kit-0210-19-pr1))은 같은 값이거나 빌드가 실패하면 `{error}`,
  `demo`는 같은 값입니다. `run`은 같은 값이거나, 빌드가 실패하면 그 글을 키 `workspace_error`(그 전은 `report_error`)에 담습니다.
  `status`의 `workspace`(그 전은 `report`)는 Workspace의 `index.html` 경로입니다. 값의 경로는 `workspace/…`입니다(kit 0.8.0 전과, 0.8.0의
  `lab.json` 프로젝트는 `report/…`).
- `migrate --to DEST [--dry-run]`(kit 0.8.0, B "프로젝트 전환"): 표준 라이브러리만 쓰고(분석 라이브러리를 import하지 않음, `init`과 같음)
  JSON 한 줄을 냅니다. 종료 코드는 진행(커밋)·`already_migrated`·진행할 미리 보기가 0, 거절이 1이고 미리 보기의 거절은 오류의
  `details`에 `dry_run: true`·`state: refused`와 계획(`plan`, 원본을 걸었으면)이 있습니다. 성공의 응답은 `{ok, already_migrated, migration_id,
  destination, source: {path, given}, project_id, report, report_sha256, files, bytes, excluded, not_copied, warnings, leftover_temp, trusted,
  actor, actor_basis, means, session?, request_id}`이고
  (`given`은 원본 없는 호출이면 `not_given`), `already_migrated`이면 사본을 보고서와 대조한 `compared`와 원본의 그 뒤 변경 `source_since`를
  더합니다. 미리 보기는 `{ok, dry_run: true, destination, estimate, state: new|resumable|committed, plan?, todo?, …, actor, actor_basis, means,
  session?, request_id}`이고 계획의 첫 키는 밖을
  가리키는 링크 `links_outside`입니다(OQ12). 축약한 옵션(`--dry`)과 모르는 옵션, `--to` 없음은 사용법 오류 2입니다. 런처·`bin/analytics`의
  `migrate`는 kit을 프로젝트의 환경 없이(`uv run --no-project --python 3.12 --quiet`, `--project` 없이: kit이 원본을 찾음) 부르고, kit의 응답을 그대로 내보낸 뒤
  kit이 0으로 끝났고 응답이 `ok`이며 미리 보기가 아니면(커밋했거나 `already_migrated`) 응답의 `destination` — kit이 `--to`를 자기 규칙(`~` 포함)으로
  풀어 만든 목적지 — 의 환경을 그 lock 그대로 준비합니다(`uv sync --project DEST --locked --quiet`, 실패하면 `--offline`을 더해 한 번 더). 런처는
  `--to`를 직접 읽지 않습니다: 셸이 풀지 않은 `--to=~/x`를 `<작업 디렉터리>/~/x`로 읽으면 uv가 그 위에서 원본의 pyproject를 찾아 원본의 환경을
  맞췄습니다(리뷰에서 재현, T18). `bin/analytics`는 응답을 Python(`uv run --no-project --python 3.12 --quiet python -c …`)으로 읽습니다. 그
  폴더에 `analytics.json`이 없으면 준비하지 않고 stderr에 `analytics: the kit's answer names DEST, which holds no analytics.json: its environment is
  not prepared; analytics status there says what it is`를 적고 0으로 끝납니다. lock이 맞지 않으면 그 파일을 바꾸지 않고 실패하며, 그때도 전환은 끝났으므로 stderr에 `analytics: the migration is done, but preparing the
  environment of DEST failed (uv sync --locked, exit N); the project's next command prepares it`를 적고 0으로 끝납니다(다음 명령은 다른 명령처럼
  `uv run --project`로 환경을 준비합니다). 준비하면 `analytics: the project is DEST now, and the source is as it was (in aelix: /analytics use DEST)`
  입니다. kit이 0이 아니면 그 종료 코드로 끝나고 아무것도 준비하지 않습니다.
- `checkpoint [TEXT] [--ref REF]… [--from-seq N] [--limit N] [--as-of-seq N --context-version VERSION|--context-unknown]`(kit 0.14.0): TEXT가 있으면 authored, 생략하면 model-free 결정적 요약입니다(C10). SDK는 `analytics.checkpoint(text=None, *, refs=(), as_of_seq=None, context_version=UNSET, from_seq=0, limit=8)`이며 생략한 UNSET과 명시적 None을 구별합니다. `record checkpoint TEXT`도 같은 공통 응용을 쓰고 details JSON의 완전한 태그/basis는 그대로 검증합니다.
- `record KIND TEXT [--ref NAME]… [--resolves ID] [--details-json JSON] [--refs-json JSON]`(kit 0.9.0): `KIND`는 `finding` `decision` `assumption` `question` `todo` `note`
  `workflow_feedback` `metric_definition` `analysis_focus` `metric_observation` `asset_candidate` `asset_check` `asset_effect` `checkpoint` `resolve`이고, 그 밖의 값(옛 `gap` 포함)은 사용법 오류가 아니라 무엇도 쓰기 전에 `bad_kind`(`details: {kind, kinds}`, `gap`이면
  `use: workflow_feedback`)와 종료 코드 1입니다(그 전에는 argparse의 사용법 오류 2, `gap`은 받음). 본문의 상한은 C1(`text_too_long`), 참조의
  결박은 C1입니다. 같은 거절이 SDK의 `analytics.record`, 확장의 `analytics_record`·`/analytics record`에도 있습니다. 잠금 밖에서 알 수 있는
  거절(`bad_kind`, `empty_note`, `text_too_long`, 없는 `--resolves` 대상의 `unknown_event`, `resolve_needs_target`)은 `record`·`analytics_record`가
  먼저 하는 맥락 동기화 전에 판정해, 거절된 기록은 아무것도 바꾸지 않습니다(C1). `analytics_record`의 `kind`는
  enum(`writer.RECORD_KINDS`)이라 aelix 0.1.1은 도구를 부르기 전에 schema 검사로 `gap`을 거절하고 모델에 그 enum을 보입니다(시험).
- 쓰기의 응답(kit 0.8.0, [설계](design/RECORD-WRITER-AND-MIGRATION.md) 4.9절). `record`는 `{"ok": true, "event", "request_id", "bindings",
  "targets"?, "workspace"}`입니다: `event`는 쓴 줄, `request_id`는 이 쓰기의 요청 id(kit이 만든 `req-…`), `bindings`는 입력한 이름마다 `{input,
  ref, binding, candidates?}`, `targets`는 상태를 바꾸는 참조(`resolves`, 공통 writer의 `supersedes`)마다 `{event_id, relation, state_before,
  state_after, made_by?, reason?, corrected_by?}`입니다. 이미 닫힌 대상을 닫는 기록도 쓰고 `state_before: resolved`와 그것을 닫은 이벤트(`made_by`:
  `id`, 있으면 `request_id`)를 보입니다. 대상에 상태가 없으면 `state_before`가 null이고 `reason`이 그 까닭(`target_missing`·`target_ambiguous`·
  `no_state`)이며, `supersedes`의 `corrected_by`는 그 대상을 정정한 기록들입니다. `run`·`import`·`init`·`render`·`demo`·`migrate`(미리 보기
  포함)의 응답과 확장 `analytics_init`의 `details`에도 `request_id`가 있습니다(부른 쪽이 준 것, 없으면 kit이 그 응답을 위해 만든 것). 요청 id를 넘기는 공개 입력(`--request-id`)과 정정·상태 변경 명령은 열지 않았습니다(#14·#19). 공통
  writer의 거절 `state_conflict`·`name_not_portable`은 그 열지 않은 입력의 것입니다([용어집](TERMINOLOGY-AND-LANGUAGE.md) 6절).
- `status`의 JSON(`status`)은 한 번의 읽기(E의 읽기 모델)에서 만듭니다: 읽기 기준 `as_of_seq`·`source_revision`·`updating`, `unsupported`(`{location, reason}`), `damaged`(`journal`·`recovered`: `journal:<줄>`, `files`: `{location, reason}`), `shared_ids`(여러 줄의 id → 줄), run 행의 `recording_status`·`reasons`, 차트 행의 `ambiguous_inputs`·`cycle`, 데이터셋의 `producer_state`·`producer_candidates`·`producer`(후보가 하나일 때만)·`written_by`·`unsupported_record`(가져오기 기록이 이 kit이 읽지 못하는 가족·버전일 때 `{location, reason}`. 그 기록의 `rows`·`sha256`·`description`·`source`·`imported_at`은 쓰지 않습니다), 목록 항목의 `source`(id, 여러 줄이면 `journal:<줄>`), 핵심 정보의 `references`(`states`·`confirmed`·`not_resolved`), 이름이 대소문자만 다른 데이터셋 묶음 `case_only_datasets`(`[[{name, path, view}]]`, kit 0.5.0), 옛 kit 경로의 추론 대응(E "옛 kit의 경로"): 차트 행의 `inferred_versions`(수)·`inferred_inputs`(입력 경로)·`inferred_upstream`(stale 후보 run), 데이터셋의 `inferred`(`producer_candidates`·`producers`·`used_by`·`written_by` 가운데 그렇게만 이어진 run, 있을 때만). 이전 kit(0.2.0·0.3.0)의 `unreadable`(가족·버전별 개수)은 없어졌고, `datasets[].producer`의 뜻이 "그 경로를 출력한 마지막 성공 run"에서 "현재 바이트를 출력한 유일한 성공 run"으로 좁아졌습니다. `producers`는 그대로 그 경로를 출력한 성공 run(바이트 무관)입니다. 그때는 배포본을 게시하지 않아 외부 소비자가 없었습니다(ADR-0005 결정 8).
  kit 0.7.0부터 표식의 판정(B)이 `project.marker`(판정한 표식 파일 이름, 표식이 둘이거나 없으면 null)·`project.format`(그 `schema`, `schema` 없는
  `lab.json`은 `lab.project/1`, 판정할 수 없으면 null)·`project.writable`·`project.write_refusal`(쓰지 않을 때의 오류 `{code, message, hint?,
  details?}`)에, 이 읽기가 건너뛴 부수 쓰기가 `writes_skipped`(`["hash_cache"]` 또는 빈 목록)에 있고, `title`·`created_at`은 판정한 표식에서
  읽습니다. 쓰지 않는 프로젝트이면 글의 머리에 `read only: <code> — <message>; <hint>` 줄이 있고, 맥락 블록에는 `workspace:` 줄(kit 0.32.1 전은 `report:`) 대신 같은 줄이
  있습니다(이 kit은 그 프로젝트의 Workspace를 만들거나 다시 만들지 않습니다). `project.context_updated`는 `.analytics/context/`와
  `.lab/context/`의 CONTEXT 버전 가운데 마지막 것의 시각입니다(E "CONTEXT 이력"). 전환으로 만든 프로젝트(표식의 `migration`, #13의 둘째 PR)는
  `project.migration`이 `{id, report, mapping, applied}`이고, 매핑을 적용하지 않았으면 `applied: false`와 `reason`(`invalid`·`report_missing`·
  `report_changed`·`mapping_missing`·`mapping_changed`·`unreadable`)이며 글의 머리에 `migration <id>: its mapping is not applied (<reason>) …` 줄이
  있습니다(E "옛 kit의 경로").
  `not_listed`는 kit 0.7.0에서 없어졌습니다(`analytics.event/2` 줄도 목록에 보이기 때문입니다, C1).
  kit 0.8.0부터 `lab.json` 프로젝트는 `project.migration_hint`(`migration_required`의 hint와 같은 글)가 있고, 글의 머리(프로젝트 줄 뒤)와 맥락
  블록에 `Older record format: read only here until a person migrates it (analytics migrate --to DEST).` 줄이 있습니다. `analytics.json`
  프로젝트의 위쪽 디렉터리에 `lab.json`이 있으면 `project.older_project_above`가 그 가장 가까운 디렉터리이고 글의 머리에 `warning: <그
  디렉터리> above this project holds a lab.json: a kit older than 0.7.0 run here would write to that project, not this one` 줄이 있습니다(쓰기는
  막지 않음, [설계](design/RECORD-WRITER-AND-MIGRATION.md) 4.3절). 두 필드는 해당할 때만 있습니다.
- `run`이 코드 스냅샷이나 첫 기록(`running`)을 쓰지 못하면 만든 run 디렉터리를 지우고 `snapshot_failed`·`record_failed`로
  답합니다. hint는 원인에 따라 경로를 줄이라는 것(운영체제가 이름이나 경로가 너무 길다고 답했거나, 경로의 한 구성
  요소가 UTF-16 단위로 255개를 넘음: NTFS·APFS가 이름을 세는 단위이며 기본 다국어 평면 밖의 문자는 둘로 셉니다),
  디스크 공간, 제목·스크립트 이름·`AELIX_ANALYTICS_ACTOR`·`AELIX_ANALYTICS_SESSION`을 UTF-8로 쓸 수 있는 값으로 하라는 것, `runs/` 쓰기 권한 중 하나입니다. run 디렉터리를 만들기 전(잠금, `runs/` 자체)과 첫 기록 뒤(로그 열기)의 실패는
  이전과 같이 traceback으로 끝나며, 첫 기록 뒤라면 `running` 기록이 남아 `incomplete`로 보입니다. UTF-8로 쓸 수 없는
  문자를 담은 입력·출력 경로가 마지막 기록을 쓰지 못하게 하는 경우와, 그런 `AELIX_ANALYTICS_SESSION`으로 바뀐 맥락을 동기화하는
  경우도 그렇습니다(G).
- `AELIX_ANALYTICS_CANCEL_FILE`(kit 0.3.0 전 `LAB_CANCEL_FILE`): 이 경로에 파일이 생기면 명령을 중단합니다(D1). 확장과 kit 사이의
  내부 프로토콜이고 사용자가 정하는 설정이 아닙니다. 확장은 Windows에서만 넘기고, kit은 시작할 때 이
  변수를 환경에서 지워 스크립트의 자식 프로세스가 같은 파일을 보지 않게 합니다.
- `AELIX_ANALYTICS_MEANS`(kit 0.8.0): 확장이 자기가 시작한 kit 자식에게 실행 수단(`tool`·`command`·`hook`, A)을 넘기는 내부 프로토콜이고
  사용자가 정하는 설정이 아닙니다. kit CLI는 이 변수가 없으면 `cli`이고, 닫힌 목록(`cli` `sdk` `tool` `command` `hook`, `writer.MEANS`) 밖의
  값이면 모든 명령이 무엇도 하기 전에 `bad_means`(`details: {means, allowed}`)와 종료 코드 1입니다. 다른 값으로 기록하지 않습니다.
- run 동안 kit은 스크립트에 `AELIX_ANALYTICS_RUN_ID`·`AELIX_ANALYTICS_RUN_DIR`·`AELIX_ANALYTICS_PROJECT`를 줍니다(kit 0.3.0 전
  `LAB_RUN_ID`·`LAB_RUN_DIR`·`LAB_PROJECT`). `AELIX_ANALYTICS_ACTOR`·`AELIX_ANALYTICS_SESSION`·`AELIX_ANALYTICS_MEANS`가 기록의 작성
  출처(`actor`·`actor_basis`·`session`·`means`, C1)가 되고, `AELIX_ANALYTICS_STYLE=0`이면 matplotlib·plotly 기본 스타일을 끕니다.
- `AELIX_ANALYTICS_ACTOR`·`AELIX_ANALYTICS_SESSION`은 기록을 쓰거나 요청한 쪽이 밝히는 값입니다. 없으면 kit CLI와 run 밖 SDK는
  `human`(`inferred`)으로 기록합니다. aelix 안에서는 확장이 에이전트의 셸에 `agent`와 세션을 넣습니다(A "aelix 안의 작성 주체"). aelix 밖의
  에이전트 호스트(다른 코딩 에이전트, 자동화)가 kit CLI·SDK를 부르면 그 호스트가 에이전트의 셸에 `AELIX_ANALYTICS_ACTOR=agent`(있으면
  `AELIX_ANALYTICS_SESSION`도)를 설정해야 에이전트의 기록으로 남습니다(소유자 결정 Q17-b: 이 kit이 스스로 밝히는 범위는 Aelix 세션입니다).

### D1. run의 중단

kit은 run 하나에 중단 처리기를 한 번 설치하고 run 기록을 쓴 뒤에 원래 처리기를 되돌립니다. 스크립트를 중단하는 곳은
준비 구간(입력 해시·프로젝트 트리 조회)과 스크립트 구간뿐이고, 구간마다 **한 번만** 중단합니다. 그 밖에서 도착한 취소는
기록만 하므로 run 기록을 쓰는 경로를 끊지 않습니다. 상태는 스크립트가 무엇으로 끝났는지가 아니라 처리기가 남긴 두
표시(취소가 왔다, 제한 시간이 지났다)로 정합니다.

| 상태 | 조건 |
|---|---|
| `timeout` | 스크립트를 아직 중단할 수 있을 때 제한 시간의 시그널이 오거나 그 시각이 지났다. 스크립트가 그 시그널을 가로채 멈추지 않았어도, 제한 시간이 지난 뒤에 취소가 왔어도 `timeout`. POSIX에서는 kit이 받은 SIGALRM을 어디서 왔든 제한 시간으로 칩니다(이전 구현과 같습니다): 다른 프로세스가 보냈거나 스크립트가 올렸거나 스크립트가 `signal.alarm`으로 kit의 타이머를 바꾼 경우도 `timeout`입니다. Windows에서는 kit의 타이머만 제한 시간입니다 |
| `cancelled` | 제한 시간 전에 취소가 왔다. 취소가 구간의 한 번을 쓴 뒤에는 그 구간의 제한 시간을 세지 않는다. 준비 구간의 취소는 스크립트를 실행하지 않고 `cancelled before the script started`로 기록 |
| `incomplete` | 기록 중 프로세스가 사라졌다(C2). 확장의 강제 종료가 여기에 해당 |

| | POSIX | Windows |
|---|---|---|
| 취소 | 확장이 `uv run` 자식에 SIGINT를 보내고 uv가 kit에 전달. SIGTERM도 취소 | 확장이 임시 디렉터리에 요청 파일을 만들고(`AELIX_ANALYTICS_CANCEL_FILE`), kit의 감시 스레드가 주 스레드에 SIGINT를 올림(`signal.raise_signal`). 콘솔의 Ctrl+C(SIGINT)와 Ctrl+Break(SIGBREAK)도 취소로 받습니다: 설치본 `analytics`의 run에 의사 콘솔(ConPTY)과 고전 콘솔에서 보내 `cancelled`로 기록됐습니다(측정 — Ctrl+C는 의사 콘솔의 `\x03` 입력과 고전 콘솔에 붙은 도우미 프로세스의 `GenerateConsoleCtrlEvent`, Ctrl+Break는 도우미의 `GenerateConsoleCtrlEvent`와 의사 콘솔의 win32-input-mode 입력열). 사람이 보이는 콘솔 창에서 누른 키는 실행하지 않았습니다. Ctrl+Break가 uv를 먼저 끝내는 것은 G |
| 제한 시간 | `setitimer`와 SIGALRM. kit이 run 전체 동안 SIGALRM 처리기를 점유하고, 구간이 끝나면 그 구간이 켠 타이머를 끕니다 — 스크립트가 바꿔 놓은 주기 타이머도, kit의 중단을 잡은 스크립트가 그 뒤에 건 타이머도(이전 구현처럼 ITIMER_REAL을 끔). 구간이 타이머를 켜지 못했으면(`--timeout inf`) 호스트 프로세스의 타이머는 건드리지 않습니다(이전 구현은 껐습니다) | 타이머 스레드가 제한 시간을 표시한 뒤 SIGINT를 올림 |
| 강제 종료 | 확장이 10초 기다린 뒤 프로세스 그룹에 SIGKILL | 확장이 10초 기다린 뒤 `taskkill /F /T`. Windows에서는 SIGTERM을 가로챌 수 없어 강제 종료가 `cancelled`가 아니라 `incomplete`로 남습니다 |

스크립트가 이 시그널에 자기 처리기를 설치하면 kit 대신 그 처리기가 받습니다. 그 경우와 한 번만 중단하는 규칙의 비용,
Windows의 한계는 G절에 있습니다.

### D2. 공유 범위의 무쓰기 미리보기 (kit 0.23.0)

`analytics build --preview [--profile read|evidence] [--exclude REF]... [--analysis-state in_progress|complete]`와
명시적으로 부른 `/analytics build --preview`가 같은 kit 경로를 씁니다. SDK 함수나 상시 모델 도구는 없습니다.
기준 snapshot에서 모델·복사 후보를 고정하고 원본 digest를 다시 대조한 뒤 메모리 renderer 출력과 사본 바이트에 같은 검사를 적용합니다.
프로젝트 기록·CONTEXT 버전·캐시·잠금·패키지 폴더·manifest·결박을 쓰지 않습니다. 이미 준비된 `.venv` 인터프리터를 쓰고
환경 생성·sync·import bytecode 쓰기를 하지 않습니다. 환경이 없으면 먼저 별도로 준비하도록 거절합니다.
작업 CONTEXT가 기록된 버전과 다르면 본문을 메모리에서만 사용하고 `basis.context_status=pending`, 버전 이름은 null로 알립니다.
미래 기록 시각이나 seq를 만들지 않습니다.

반환 JSON은 `preview`, `profile`, `basis`(전체 `as_of_seq`와 내용 `content_seq`·기록 시각·CONTEXT 상태), 선언한 `analysis_state`,
범주별 `included` 수와 `not_included` 수, 파일/바이트 수, 메모리 내용 해시, renderer 판, 검사 상태별 수, `limits`·`warnings`·원격 이동 링크입니다.
preview는 저장된 publication ID나 패키지 경로를 반환하지 않습니다. 실제 저장 경로는 아래 D3과 구별합니다. publish는 아직 없습니다.
Report·묶음 범위(`--report`·`--scope`·`--collection`·`--allow-withdrawn`)는 [D4](#d4-report묶음-범위의-공유본-kit-0270-20-pr4)입니다. 범위 조합이
틀리면 `scope_invalid`로 거절하며 다른 범위로 계속하지 않습니다.

read는 허용 기록·현재 기준 CONTEXT·포함한 그림과 run 요약을, evidence는 코드 스냅샷·첨부 표·기록된 입력/출력 메타데이터·CONTEXT 이력을 더합니다.
입력 원본 데이터·원시 run/journal/metadata 기록·로그·session·실행 파일 경로는 복사 계획의 역할이 아닙니다.
범위 밖 참조는 이름/ID/경로를 제거하고 원본 상태와 not_included를 구별합니다. 선언한 분석 완료와 실행·기록·검사·결론 검토를 합치지 않습니다.

검사는 생성물·번들·사본 모두에 적용됩니다. HTML·CSS·SVG의 참조를 정규화하여 패키지 안 파일 또는 허용한 data URI만 자원으로 쓰며,
원격 이동 링크만 http/https/mailto를 허용합니다. 이름은 NFC·예약명·casefold/파일-디렉터리 충돌을 검사합니다.
루트 publication 이름을 포함한 상대 경로 상한은 UTF-16 단위240, 구성요소는 UTF-8로255바이트입니다. 절대 경로 길이의 OS 전체 보장은 아닙니다.
PNG 텍스트/압축 텍스트·Exif, JPEG/GIF/WebP 메타데이터, XMP XML·SVG의 값/속성/주석/namespace,
Plotly JSON과 payload의 키·문자열/원격 trace·이미지 자원, Parquet key-value·Arrow schema/중첩 필드·문자열/binary 값/통계,
UTF-8 코드 바이트를 검사합니다. Plotly는 프로젝트 환경의 schema로 유효성도 확인하고 JS·라이선스를 그 환경에서 얻습니다.
허용 역할의 형식이 아니면 format 제외, 허용 형식의 파싱/추출 실패면 inspection_failed입니다. data URI 중첩은4단계,
압축 메타데이터와 data URI 풀기는 각각32MiB 상한이며 초과 시 통과시키지 않습니다.
사용자 HTML/SVG의 스크립트·원격 자원은 해당 그림 파일을 제외하며 제목/caption과 사유는 남습니다.

독립 금지 목록은 snapshot에서 공통 닫힘과 포함 집합의 교집합을 빼서 구성합니다. 모델과 디코딩한 바이트에서 알려진 제외 토큰/문장·환경 값을 찾으면
leak_found로 멈추고 모델 필드 또는 사본 ItemKey/역할을 짚습니다. 짧은 이름은 이름 자리에만 검사하고 허용 필드/고정 kit 어휘와 같은 값은 구별합니다.
일반 경로 모양과 포함 기록의 제외된 진단 줄은 경고, GPS·작성자·일련번호 메타데이터는 키/파일 경고입니다. 사용자 바이트를 가리거나 재작성하지 않습니다.

이 단계의 내부 verify_package는 manifest 형식/파일 목록·해시·이름·링크·결박 일치를 검사합니다. 현재 Report 패키지는 거절합니다.
원래 비공개 snapshot 없이 검증할 때의 파일 일치는 최초 반출 검사나 분석 결론의 인증을 뜻하지 않습니다.
실제 저장/결박, 수신자의 ZIP·브라우저/다른 독자·CSP·M규모 검증은 후속이며 이 미리보기 성공으로 통과 처리하지 않습니다.

## E. 계산 규칙

| 대상 | 규칙 |
|---|---|
| 입력 기록 | 런타임 읽기는 **읽는 시점의 내용**으로 해시합니다(그때 판정이 닿은 파일을 엽니다. 링크를 거친 판정은 기억하지 않고 스크립트가 시작할 때 그때까지의 판정과 디렉터리 목록을 버리므로, run이 다른 대상으로 바꾼 링크(`latest → v4`)는 읽는 때의 대상입니다). run이 스스로 만든 파일, 또는 다시 쓴 뒤 읽은 파일은 입력에서 제외합니다. 디렉터리를 읽으면 그 디렉터리에서 시작한 이름 공간 조회(아래)가 찾는 순서로 처음 500개의 데이터 파일을 기록하고 조회는 거기서 멈춥니다(이름으로 빼는 디렉터리는 없습니다) |
| 경로 정체성 | ADR-0006 9절. 경로를 절대 경로로 만든 뒤(Windows는 Win32처럼 `.`·`..`를 글자로 접은 뒤) 앞에서부터 구성 요소 단위로 판정합니다: 루트에 닿기 전의 링크는 풀고, 루트 안에서 안을 가리키는 링크는 실제 위치로 풀며, 밖을 가리키는 링크(루트·조상·최상위 관리 디렉터리의 실제 위치로 풀리는 것 제외)는 그 자리를 경계로 삼습니다. POSIX에서 링크 뒤의 `..`는 링크 대상의 부모입니다. 끝이 루트 안이면 프로젝트 상대 경로입니다. 단 kit이 관리하는 최상위 디렉터리(`runs`: run 기록·스냅샷·Visualization, `.venv`: uv가 두는 프로젝트 환경, `.analytics`: kit의 상태, `workspace`: kit이 만드는 Workspace. 표식의 배치 하나의 것이라 `lab.json` 프로젝트는 `runs`·`.venv`·`.lab`·`report`이고, kit 0.8.0 전에는 모든 프로젝트가 그것이었습니다. B)는 링크면 그 실제 위치 아래가, 다른 대소문자·정규화로 저장됐으면(같은 디렉터리 항목인 `Runs`) 그 아래가 kit의 이름 아래 경로(`runs/<id>/…`)입니다. 저장된 철자의 유일한 예외이며, 그래서 입력 제외(`runs/<id>/`·`.venv/`·`.analytics/`), Visualization 정리, 모듈 스냅샷의 제외가 링크와 철자에 관계없이 듭니다. `analytics.json` 프로젝트의 `.lab`·`report`는 이 대응이 없는 사람의 디렉터리입니다. 그 밖의 제외 이름(`scripts`·`.git` 등 사람의 디렉터리)은 이 대응이 없어, `scripts → src`의 `scripts/a.py`는 `src/a.py`입니다. 경계 아래면 이름 공간 조회가 그 파일을 낸 경로, 그 밖이면 실제 절대 경로입니다. **조회**는 루트의 트리(최상위의 제외 이름 — 디렉터리든 링크든 파일이든, 다른 대소문자로 저장된 관리 디렉터리 포함 — 와 어디서나 `__pycache__`·`.ipynb_checkpoints` 제외)를 걸은 뒤 경계를 이름 공간 경로의 코드 포인트 순으로 대상마다 한 번 걷습니다: 같은 디렉터리는 파일 키 `(st_dev, st_ino)`(`st_ino`가 0이면 실제 경로)로, 같은 파일은 부모의 키와 이름으로 알아보고, 이미 걸은 것은 다시 내지 않습니다. 그래서 한 파일에 경계 여럿으로 닿으면 코드 포인트 순으로 가장 앞인 경계 아래의 경로입니다(`data/b/x.csv`로 읽은 입력과 `data/a/` 아래의 출력이 같은 `data/a/x.csv`). 조회가 걷지 않은 경계(최상위 제외 디렉터리 안, 조회 뒤에 생긴 링크)만 그 경로가 건넌 경계 가운데 가장 앞인 것을 씁니다. 끊긴 링크와 링크 고리는 따라가지 않습니다. **철자**: 구성 요소마다 부모 디렉터리 목록의 같은 이름, 없으면 NFC+casefold가 같은 이름 가운데 코드 포인트 순으로 처음 같은 디렉터리 항목인 것, 목록을 읽을 수 없거나 그런 이름이 없으면 입력한 대로입니다. 프로젝트 루트와 신뢰 목록의 철자도 같습니다. 프로젝트 하나 밖에서(프로젝트를 찾을 때, 신뢰를 물을 때, 루트를 정할 때) 정한 이름은 프로세스가 구성 요소마다 기억하고, 그 이름을 담은 디렉터리의 수정 시각이 그대로이면 그 디렉터리를 다시 읽지 않습니다(바뀐 디렉터리만 다시 읽음). 디렉터리의 수정 시각으로 목록을 다시 읽을지 정하는 곳(이것과 run 중의 목록)은 바뀐 지 2초가 안 된 디렉터리의 시각을 믿지 않습니다: 파일 시스템은 변경을 시계 틱(Windows 15.6 ms)이나 거친 시각(FAT 2초)으로 적어, 곧이은 변경이 시각을 바꾸지 않을 수 있습니다. 경로를 루트 아래로 판정할 때는 루트에서 시작해 루트의 상위 디렉터리를 읽지 않습니다. **시작 위치를 준 조회**(데이터셋 목록, 디렉터리 읽기, 리포트의 `data/` 지문)는 그 디렉터리부터 같은 규칙으로 깊이 우선, 디렉터리마다 이름의 코드 포인트 순으로 걷고(보통 디렉터리의 트리에서는 경로의 구성 요소별 코드 포인트 순), 안을 가리키는 파일 링크도 그 대상의 정체성으로 내며, 같은 (이름, 정체성)은 한 번 냅니다. 시작 위치가 루트나 그 조상으로 풀리면(`data/raw → /`) 링크가 그리로 풀릴 때처럼 아무것도 걷지 않고, 시작 위치의 실제 디렉터리나 그 위로 돌아가는 링크(`derived/up → ..`)도 따라가지 않습니다. **보안 판정**(스크립트 위치, 재실행의 스냅샷·스크립트 경로, 모듈 스냅샷 대상, 질의 샌드박스)은 정체성이 아니라 철자를 맞춘 실제 경로로 합니다 |
| 데이터셋 목록 | `data/imported`(kit 0.7.0, `analytics.json` 프로젝트에서만, C4)·`data/raw`·`data/derived`에서 시작한 조회가 찾은 `.parquet` 파일(접미사 대소문자 무관). 이름은 조회가 만난 항목(파일 링크면 링크 자신)의 stem, 경로는 정체성이고, 가져오기 기록(`<stem>.meta.json`)과 그 `unsupported_record.location`은 그 항목 옆의 것입니다(파일을 옮기고 링크로 둔 `data/raw/sales.parquet`도 기록을 잃지 않음). 같은 (이름, 정체성)은 종류마다 한 번이라, derived의 링크가 raw 파일을 가리키면 두 종류에 다 있습니다(view `sales`·`sales_derived`). imported 다음 raw 다음 derived, 종류마다 정체성의 구성 요소별 코드 포인트 순(같으면 이름 순)입니다 |
| 입력 상태 | 기록 sha256 대비 지금 파일: `same` / `changed` / `missing` / `unknown`(sha 없음·디렉터리·URI). 지금 내용이 그 run 자신의 출력과 같으면 `same`(읽고 다시 쓰는 갱신 패턴). 크기·mtime이 같으면 캐시한 sha를 씀. `changed`인 파일이 64 MiB 이하이고 앞 8 KiB에 NUL이 없을 때, 지금 바이트의 CRLF를 LF로 바꾼 것이나 그 결과의 모든 줄 끝을 CRLF로 바꾼 것의 sha256이 기록과 같으면 사유 `line_endings_only`를 붙입니다(kit 0.4.0부터, [ADR-0007](decisions/0007-line-endings.md) 결정 4). 상태·stale·해시는 바이트 그대로입니다. JSON은 입력의 `reason`과 status 차트 행의 `change_reasons`(`{경로: "line_endings_only"}`), `analytics_status`·kit `status`의 글은 STALE 사유의 경로 뒤 `(line endings only)`, Workspace는 `Line endings only` 배지와 경로 뒤 `(line endings only)`입니다. 두 변형의 해시는 해시 캐시의 그 파일 항목에 함께 두며, 읽기 전후의 크기·mtime이 같을 때만 둡니다(읽는 동안 바뀐 파일은 사유 없음). 판정하지 않는 파일(64 MiB 초과·앞 8 KiB의 NUL)은 그 크기·mtime에 '판정 안 함'을 두고, 읽지 못한 파일은 사유 없이 아무것도 두지 않아 다음에 다시 읽습니다 |
| stale | 입력 중 `changed`·`missing`이 있거나, 입력의 생산자 후보 가운데 stale인 run이 있음(전이). 후보를 모두 따라가고 마지막 run을 고르지 않습니다. 후보가 둘 이상인 입력은 `ambiguous_inputs`, 따라가다 아직 걷는 중인 run으로 돌아오면 `cycle`이며(같은 시각에 시작했거나 시작 시각을 읽지 못한 run 사이에서만 생깁니다. 두 길로 닿는 다이아몬드는 순환이 아님) 깊이 제한 없이 run마다 한 번 방문해 끝납니다. 화면은 stale인 후보를 생산자로 단정하지 않습니다: `analytics_status`는 `STALE(upstream candidate(s) …)`, Workspace는 입력이 직접 바뀐 run에만 "This run's inputs differ from the files now."를 적고, 후보만 stale이면 "Upstream candidate stale"(같은 바이트를 출력한 run의 입력이 바뀜)을 적습니다 |
| 생산자 후보 | 입력의 `(path, sha256)`과 같은 출력(`deleted` 아님)을 남긴 `ok` run 가운데, 소비 run이 아니고 그보다 늦게 시작하지 않은 것(시작 시각은 시간대를 반영한 시점, 읽지 못하면 빼지 않음). 0개 `none`, 1개 `resolved`, 여럿 `ambiguous`(모두 보임), 입력에 해시가 없으면 `unknown`. 데이터셋은 현재 바이트로 같은 판정을 합니다(소비 run 없음). 후보는 같은 바이트를 출력했다는 관측(basis `observed`)이며 확정 연결이 아니고, 화면은 `same bytes as run X's output`(여럿이면 `same bytes as N runs: X, Y`)으로 적습니다(ADR-0006 4). 데이터셋 페이지는 후보가 있을 때만 "그 run이 이 경로에 이 바이트를 출력했다"고 적고, 그 경로를 출력으로 기록한 성공 run은 바이트와 무관한 목록("Successful runs that recorded an output at this path", 지운 것은 `deleted this path`)으로 따로 적습니다. 옛 kit의 경로로만 맞은 후보는 추론입니다(아래 행) |
| 참조 판정 | ADR-0006 3·4절대로 읽습니다: `/1` `refs`의 정규화(4절 끝의 목록), 해석 상태, `confirmed`(author ∧ observed/declared ∧ resolved). 이벤트 계열 참조(`/1`의 `refs.events`·`refs.resolves`, `/2`·Report manifest의 결박된 `event`·`analysis_focus`·`metric_definition`·`reuse_proposal`)는 대상의 seq가 참조한 기록의 seq보다 작을 때만 찾고, 같거나 크거나 seq가 없으면 `missing`(`record_absent`)·`confirmed=false`입니다. ADR-0006 4절 2단계("대상 기록을 찾는다")의 읽기입니다(G). `/1` `refs.runs`는 run의 `started_at`이 이벤트 `ts`보다 늦으면 `missing`, `kind=run` 이벤트의 `refs.charts`는 `refs.runs`가 하나일 때 그 run의 버전에 결박되고(여럿이면 `ambiguous`), 그 밖의 `refs.charts`·`refs.data`는 `version_unbound`입니다. 미결박 차트의 후보는 그 이벤트 앞의 완료 이벤트를 가진 성공 run의 버전이고, 그 가운데 옛 kit의 경로로만 그 키의 버전인 것은 `inferred_candidates`에도 있습니다(아래 행) |
| 참조 표시 | 참조마다 표시와 글자의 배지입니다(kit 0.17.0, C13의 표). run 이벤트의 차트는 그 run 페이지의 차트(`runs/<run>.html#chart-<id>`), 미결박 차트·데이터는 "Version not named"와 함께 최신 갤러리 카드·데이터셋 페이지로 잇고, 배지의 title "latest, not the cited version"과 후보 수를 적습니다. 그 밖의 상태(`missing`·`ambiguous`·`unknown`·`unsupported`·`content_changed`)도 색이 아니라 글로 적고, 저장 값은 관계 페이지의 Details에 원문 그대로 둡니다. 타임라인의 해결 배지는 C1의 선택을 따르되, 닫는 기록의 `refs.resolves` 판정이 `resolved`일 때만 "✓ Resolved by e3"이고 아니면 그 상태를 적습니다(`closed by e3 · Not found when cited`). `analytics_status`의 핵심 정보는 살펴볼 상태(`missing`·`ambiguous`·`content_changed`·`unsupported`)의 참조가 있을 때 상태별 수와 확정 연결 수, 그 상태의 대상 식별자를 적습니다. 참조가 모두 `resolved`·`version_unbound`·`unknown`인 항목은 아무것도 붙이지 않고 수는 JSON의 `references`에 있습니다(`/1` 메모의 차트·데이터는 원래 미결박입니다). 식별자는 두 화면이 같습니다: 이벤트 `e<seq>`(여러 줄이면 `journal:<줄>`), run id, `<run_id>/<chart_id>`, 논리 키 `script::chart`, 경로, 읽지 못하는 참조는 기록 안의 자리(`/1` `refs.<field>`, `/2` `refs[<index>]`). 여러 줄의 id를 가리키는 이벤트 참조의 후보는 기록(`candidate record(s)`), 미결박 차트의 후보는 버전입니다 |
| 읽기 기준 | `analytics_status`의 `read:` 줄과 Workspace의 모든 페이지 바닥이 같은 `as_of_seq`(journal의 마지막 seq)와 `source_revision`(읽기 규칙의 번호 `relations.READER_FORMAT`과 journal·run.json·manifest·meta(`data/raw`·`data/imported`)·CONTEXT의 크기와 mtime, 전환한 프로젝트는 그 매핑의 상태(E "전환한 프로젝트의 매핑")로 만든 16자, 절대 경로 없음)을 적습니다. 번호는 kit 0.7.0에서 2가 되었고 #13의 둘째 PR(같은 kit 번호)에서 3이 되어(전환한 프로젝트의 매핑 읽기), 같은 파일의 `source_revision`도 그 전과 다릅니다. 읽는 동안 파일이 바뀌면 두 번까지 다시 읽고, 그래도 바뀌면 `updating`이라고 적습니다(ADR-0006 5) |
| 출력의 현재 상태 | run 페이지는 출력마다 지금 파일을 기록한 sha256과 비교합니다: 같음, 다름("Overwritten since this run — this run's bytes are not preserved"), 없음(`file_absent`), 해시 없음(`unknown`) |
| 코드 상태 | 원래 스크립트 파일 sha256 대비 `same` / `changed` / `missing` (재실행은 `n/a`). `changed`인 코드도 입력 상태와 같은 규칙으로 사유를 붙입니다: JSON `code_reason`(`line_endings_only`, 없으면 `null`), 글 `script edited since (line endings only)`, Workspace의 `Line endings only` 배지와 코드 상태 `Current file edited (line endings only)` |
| 차트 정체성 | run 안에서는 차트 id가 정체성입니다. 같은 id로 다시 기록하면 나중 것이 이깁니다. 자동 캡처(`plt.show`·`fig.show`·남은 그림)는 이미 저장한 그림이 그대로면 건너뜁니다 |
| 차트 버전 | `script::id`별 성공 run 순서(재실행 run 제외). 같은 스크립트의 최신 성공 run에 없는 차트는 `retired`. 갤러리와 `status`의 차트 목록의 규칙입니다. 참조 판정의 버전 후보는 ADR-0006대로 재실행 run도 셉니다(완료 이벤트가 있는 성공 run의 버전). kit 0.5.0 전 run의 스크립트 경로는 아래 "옛 kit의 경로"로 읽어 지금 키의 버전이 되고(추론), 그 run이 기록한 키(`Scripts/Plot.py::trend`)를 가리키는 참조와 링크도 지금 키(`scripts/plot.py::trend`)로 읽습니다 |
| 전환한 프로젝트의 매핑 | 표식의 `migration`(#13의 둘째 PR)이 sha256으로 묶은 보고서가 sha256으로 묶은 `mapping.json`이 있으면, 아래 "옛 kit의 경로"의 대응 전에 그 매핑을 거칩니다([설계](design/RECORD-WRITER-AND-MIGRATION.md) 5.4절, `core.mapped_identity`): 원본 루트의 철자(`root.from`) 가운데 하나와 같거나 그 아래인 절대 경로는 지금 루트 아래의 나머지, 복사한 바깥 링크의 대상이나 그 철자(`links[].target_real`·`target_spellings`) 아래인 절대 경로는 그 링크의 경로 아래의 나머지가 되고(구성 요소 단위, 가장 긴 철자부터. 절대 경로와 철자는 아래 행의 `legacy_identity`처럼 `normpath`로 읽어 `..`를 글자로 접고, Windows에서는 `/`와 `\`를 같은 구분자로 봅니다), 그렇게 얻었거나 처음부터 상대 경로인 `.lab/…`은 `.analytics/…`가 된 뒤 지금 루트의 철자와 링크로 판정합니다. 조건은 아래 행 그대로(옛 kit의 run만, 0.5.0 이후 run이 기록한 글자는 대응하지 않음, 지금 있거나 어떤 run의 출력일 때만, `basis: inferred`)이고 기록은 고쳐 쓰지 않습니다. 대응은 지금 루트 기준이라 목적지를 옮기거나 원본·옛 링크 대상을 지워도 같습니다. 보고서나 매핑이 없거나 바이트가 바뀌었거나, 표식의 `migration`·보고서·매핑이 한 전환의 것이 아니면(셋의 전환 id가 같고 보고서와 매핑이 그 전환의 디렉터리 `.analytics/migration/<id>/`에 있어야 함) 매핑을 쓰지 않고 `status`가 이유를 보입니다(D, `invalid`). 매핑은 읽기의 시도마다 다시 읽고 그 상태(표식의 `migration`, 보고서가 묶은 매핑의 sha256, 적용 여부와 이유)가 `source_revision`에 들어가므로, 매핑이 사라지거나 바뀌면 읽기 기준도 바뀝니다 |
| 옛 kit의 경로 | kit 0.5.0(`core.PATH_IDENTITY_SINCE`) 전의 run — `env.kit_version`이 PEP 440 순서로 그보다 낮거나, 없거나, ADR-0006 1.3의 형식이 아니거나 Python이 정수로 읽지 못할 만큼 긴 숫자를 가진 run — 이 기록한 입력·출력·스크립트 경로는 ADR-0006 9절의 추론 대응으로 읽습니다([2026-10-06 소유자 결정](https://github.com/handochan/aelix-analytics/issues/12#issuecomment-6009076270)). 그런 kit은 링크를 끝까지 푼 실제 경로를, 루트 안이면 루트 기준 상대 경로로, 이름은 입력한 철자로 기록했습니다. `Project.legacy_identity`가 루트나 링크 대상 아래의 절대 경로와 저장된 철자가 아닌 상대 경로를 지금의 정체성 경로(위 "경로 정체성"의 철자·링크 규칙)로 대응시키고(그런 kit이 쓸 수 없던 상대 경로 — 빈·`.`·`..` 구성 요소, 역슬래시, 드라이브(`C:x`), URI — 는 대응하지 않음), 읽기 모델은 그 대응이 기록과 다르고 지금 있는 항목이거나 어떤 run이 출력으로 기록한 경로일 때만 씁니다(지어내지 않음). 그렇게만 맞은 생산자 후보·차트 버전·데이터셋의 run은 추론(`basis: inferred`)이며 관측(`observed`)이나 확정 연결로 세지 않습니다: 생산자 판정의 `basis: inferred`·`inferred_candidates`·`read_as`, 참조 판정의 `inferred_candidates`, status JSON의 `inferred*`(D). 0.5.0 이후 run도 기록한 글자(입력·출력·스크립트 경로)는 옛 run의 것도 대응하지 않고 기록 그대로 읽습니다: 그 글자는 그때의 정체성 경로였으므로, 그 뒤 이름을 바꾸거나 링크를 새로 만들어 지금 가리키는 것이 달라져도 그 글자를 기록한 run들은 이전처럼 글자로 이어집니다. 그래서 기록의 글자가 같은 어느 두 경로든 관측 그대로입니다. 후보가 여럿이면 `ambiguous` 그대로입니다. 다만 Visualization id만 적은 참조(`token`)의 키가 한 스크립트의 옛 철자와 지금 철자뿐이면 대응으로 한 키가 되어 `version_unbound`이고 옛 철자의 버전은 `inferred_candidates`에 있습니다(대응하지 않으면 `ambiguous`). 0.5.0 이후 run의 경로는 기록 그대로 읽고, 기록은 고쳐 쓰지 않습니다. `env.kit_version`이 없는 run 기록은 아직 끝나지 않은 run이나 환경을 기록하지 못한(`finalize_errors`의 `environment`) 0.5.0 이후 run이라도 옛 kit의 것으로 읽습니다. 그런 run의 경로는 이미 정체성 경로라 대응해도 같은 경로이고, 그 뒤 이름·링크가 바뀐 경우에만 다른 경로로 대응하며 그때도 추론으로 표시합니다. 화면: `analytics_status`·kit `status`의 글은 `inferred from an older kit's path`(데이터셋의 후보와 그 경로를 쓰거나 읽은 run, 차트의 버전 수·입력 수·stale 후보), Workspace는 `Inferred from an older kit's path` 배지, run 페이지 입력·출력 경로 옆의 `read as <경로> — inferred from an older kit's path`, 데이터셋 페이지 목록의 run 옆 `inferred from an older kit's path`, 참조의 후보 수 옆의 수, 이전 버전의 `(inferred)`입니다. 경로·키는 사용자 내용이라 `lang=""` 안에 둡니다 |
| view 이름 | 파일 stem을 `[a-z0-9_]`로. 숫자로 시작하면 `t_`. kit의 데이터셋 이름 규칙(`^[a-z][a-z0-9_]{0,62}$`, `import`·`analytics.save`가 주는 이름)에 맞는 stem이 종류와 무관하게 먼저 이름을 받고, 그 안에서 imported, raw, derived 순, 그다음 경로 순입니다(`data/imported`와 `data/raw`에 같은 이름이 있으면 `status`가 두 경로와 view를 적습니다). 겹치는 derived는 `_derived`, 그래도 겹치면 `_2`·`_3`…입니다. 그래서 사람이 둔 `data/raw/Sales.parquet`은 kit의 `sales`를 가져가지 않습니다. 이름이 대소문자(또는 유니코드 정규화)만 다른 데이터셋 묶음은 `status`가 경로·view와 함께 경고합니다(대소문자를 무시하는 파일 시스템은 그 가운데 하나만 담습니다). 대소문자가 아닌 겹침(`sales-2`와 `sales_2`)은 말없이 `_2`입니다 |
| 재실행 판정 | 재실행이 `ok`가 아니면 `failed`. 차트(두 run의 Visualization을 같은 보기로 읽어 id끼리, C2): 둘 다 플롯 데이터면 프레임 동등성, plotly면 `data` JSON 동등성, PNG면 바이트. 출력: 바이트. 다르거나 사라지거나(`not written`) 새로 생기면 `mismatch`, 같은 것이 있으면 `match`, 비교할 것이 없으면 `inconclusive`. 입력 동일 여부는 따로 `inputs_same` |
| CONTEXT 이력 | 읽는 화면(`status`의 `context_updated`, Workspace의 Context history와 그 수, 타임라인의 버전 링크)은 `.analytics/context/`(새 형식, kit 0.7.0부터)와 `.lab/context/`의 `*.md`를 이름(= 시각) 순으로 함께 보입니다. 같은 이름이 둘에 있으면 `.analytics/context/`의 것이고, 맥락 참조가 그 이름을 푸는 순서(`relations.CONTEXT_DIRS`)와 같습니다. kit 0.8.0이 쓰는 버전은 `.analytics/context/`에만 남깁니다(그 전의 kit은 `.lab/context/`에만) |
| 읽기 전용 쿼리 | 한 문장이어야 하고 종류가 SELECT(DESCRIBE·SUMMARIZE·SHOW·PRAGMA 포함)여야 합니다. `EXPLAIN`은 안쪽이 SELECT일 때만, `EXPLAIN ANALYZE`는 거절. 연결은 `allowed_directories=[<project>/data/]` + `enable_external_access=false` + `lock_configuration=true`로 묶습니다 |
| SQL 계보 | DuckDB 파서(`json_serialize_sql`)로 참조 테이블을 찾고 CTE 이름은 그 범위 안에서만 제외합니다. 파서가 받지 않는 문장은 FROM·JOIN 뒤 이름만 맞춰 보는 대비책을 씁니다 |
| 프로젝트 활성화 | 프로젝트는 사람이 만들거나 고른 것만 활성화됩니다. `/analytics use`·flag·env는 명시적 선택입니다. 작업 디렉터리와 그 조상이나 아래에서 찾은 프로젝트는 신뢰 목록에 있는 것(init·demo·전환·`/analytics use`·질문의 `Use`가 더함), 이 세션에 사람이 질문의 `Use`로 고른 것, 사람이 자기 설정에서 `always`를 고른 때의 것만 쓰고(kit 0.32.1, A "작업 디렉터리에서 찾은 프로젝트", B "사용자 설정"), 아니면 작업 디렉터리와 그 조상의 것은 `project_untrusted`, 아래의 것은 `no_project`(찾은 경로를 적음)로 거절하며 맥락 주입·telemetry도 하지 않습니다 |

## F. 실행 환경과 지원 플랫폼

지원 플랫폼은 Linux·macOS·Windows입니다([ADR-0002](decisions/0002-python-support-and-platform-scope.md), 2026-09-21 채택).
이식 가능한 경계의 구현 방식은 [ADR-0003](decisions/0003-portable-boundaries-and-in-process-kit-loading.md),
배포본·진입점·설치 자원은 [ADR-0004](decisions/0004-minimal-distribution-and-entry-points.md)입니다.
아래 표는 **현재 코드가 실제로 하는 것**이며, 채택한 목표와 구별합니다.

| 항목 | 현재 코드 |
|---|---|
| 선언된 Python 하한 | 배포본(`pyproject.toml`의 `requires-python`, wheel의 `Requires-Python`)은 `>=3.11`입니다. 이 하한은 설치 환경에서 도는 것 — `analytics` 런처, aelix 확장, 확장이 로드하는 `core`·`_platform`·`relations`·`writer` — 의 것입니다. 개발 환경(dev dependency group, `[tool.uv.dependency-groups]`)과 분석 프로젝트 환경(`src/aelix_analytics/template/pyproject.toml`)은 `>=3.12`이고, kit의 명령은 프로젝트 환경에서 돕니다. `uv.lock`의 고정 버전은 바뀌지 않았고 dev group은 3.11에서 sync되지 않습니다. 하한 판정([측정 기록](verification/2026-10-02-issue-8-windows-inventory.md)): `>=3.11`은 설치 환경에서 도는 것에 대해 성립합니다 — 세 플랫폼에서 CPython 3.11·3.12에 설치, CPython 3.11에서 aelix 0.1.0b2 통합, 표준 라이브러리만으로 aelix 프로세스가 로드하는 부분(3.11), 런처 시험(3.11), Windows의 3.11 설치본으로 콘솔 Ctrl+C·Ctrl+Break. 분석 프로젝트는 `>=3.12`로 남습니다. D1의 중단 보장은 kit이 도는 3.12 이상에서 측정했고, 3.11에서는 분석 라이브러리를 쓰지 않는 스크립트의 `run`이 실행되고 기록되는 것만 확인했습니다 |
| 실행으로 확인한 범위 | 이식 가능한 경계(PR-1)는 Ubuntu 24.04와 Windows Server 2025(GitHub Actions), macOS 26.6.2 arm64(개발 기기)에서 실행했습니다([측정 기록](verification/2026-09-24-issue-8-platforms.md)). 배포본(PR-2)도 같은 세 플랫폼에서 wheel을 빌드해 체크아웃 밖의 새 CPython 3.11·3.12 환경에 설치하고 `tests/test_packaging.py`(end-to-end 단계 포함)로 확인했습니다([측정 기록](verification/2026-09-30-issue-8-distribution.md)). Windows 인벤토리(링크·긴 경로·대소문자·POSIX를 가정하던 시험·콘솔·두 프로젝트 격리)는 저장소 CI(`.github/workflows/ci.yml`)가 Ubuntu 24.04·Windows Server 2025에서 PR마다, macOS 26에서 라벨로 실행했고 개발 기기 macOS에서도 실행했습니다(콘솔과 긴 경로의 시험은 Windows에서만 돕니다)([측정 기록](verification/2026-10-02-issue-8-windows-inventory.md)). 측정한 Windows 구성은 하나입니다: Windows Server 2025 Datacenter(GitHub 호스트 이미지 `windows-2025`, ImageOS `win25-vs2026` 20260925.250.1), build 26100 x64, 관리자 계정(High integrity는 조사 실행에서 읽음), Developer Mode 켬, LongPathsEnabled=1(긴 경로 시험은 0으로도). 클라이언트 판(같은 build의 Windows 11 24H2 포함), 표준 사용자 토큰, 기본 설정의 Windows는 실행하지 않았습니다. 줄 끝(kit 0.4.0, #42)은 저장소 시험(`tests/test_line_endings.py`, wheel 시험, 배포본 end-to-end)과 aelix 통합 시험이 레그마다 같은 상수(바이트·sha256, git blob에서 계산한 `kit_sha256`)를 단언해 확인합니다([측정 기록](verification/2026-10-06-issue-42-line-endings.md)이 레그별 결과와 실행하지 않은 것을 적습니다). Windows에서 확인한 것, 선언한 한계, 실행하지 않은 것은 G절에 있습니다. 실행하지 않은 조합으로 지원을 넓혀 적지 않습니다. 경로 정체성(kit 0.5.0, #36)은 [측정 기록](verification/2026-10-06-issue-36-path-identity.md)에 있습니다 |
| 검증된 조합 | 마지막 측정([측정 기록](verification/2026-10-02-issue-8-windows-inventory.md), `4eb0955` 커밋): 저장소 CI의 Ubuntu 24.04 x64(CPython 3.12.3·3.11.15), Windows Server 2025 x64(3.12.10·3.11.9), macOS 26.6.2 arm64 호스트 러너(`macos-26`, 3.12.10·3.11.9)에서 저장소 시험(배포본 end-to-end 포함)·플랫폼 스모크·aelix 0.1.0b2 통합(3.12·3.11, 분석 라이브러리가 없는 격리 환경)·런처 시험(3.11), `actions/setup-python`의 CPython 3.11(Ubuntu 3.11.16, Windows·macOS 3.11.9)에서 aelix 프로세스가 로드하는 stdlib 부분. Windows는 여기에 설치본의 콘솔 시험(3.12·3.11 설치본)과 LongPathsEnabled=0의 긴 경로 시험을 더했습니다. 개발 기기 macOS 26.6.2 arm64: CPython 3.12.13(저장소 시험과 end-to-end·스모크·aelix 0.1.0b2 통합), 3.11.15(aelix 0.1.0b2 통합·런처 시험·stdlib 스모크), 3.13.13·3.14.5(저장소 시험, end-to-end 없이). 배포본은 설치 환경 CPython 3.11·3.12에서 `analytics` 런처, aelix 0.1.0b2의 확장 결합·로드·도구, aelix 없이 SDK로 기록한 run과 그 run의 실제 uv 재실행(`run --rerun-of`), 호출자가 둔 `PYTHONPATH` 대신 정확히 설치된 kit이 run에 가는 것을 세 플랫폼에서 실행했습니다(wheel·sdist의 구성원은 빌드한 파일로 확인). 3.11에서만 `python -m labkit`의 stdlib 명령과 분석 라이브러리를 쓰지 않는 스크립트의 run, pip 설치·제거를, 3.12에서만 sdist 설치, 사용 안내의 symlink 경로(Windows에서는 `os.symlink`로 만든 파일 링크), README의 `uv tool install --python 3.12` 두 줄을 세 플랫폼에서 확인했습니다. `analytics open`은 POSIX에서 stand-in opener로, Windows 포트로는 `os.startfile`을 바꿔 넣어 실행했습니다(실제 opener는 G). 프로젝트 환경은 CPython 3.12 이상(시험이 확인) |
| 프로세스 경계 | 사람용 `analytics` 런처는 설치 환경에서 stdlib만으로 돌고, kit에서는 `_platform`만 로드합니다. stdlib·aelix API·실행 루트의 `aelix_analytics/core.py`와 `_platform`·`relations`·`writer`(kit 0.7.0부터)로 제한되는 것은 **aelix 확장 프로세스**입니다(설치본은 package의 stdlib 전용 `__init__`과 `_install`도, A). 확장은 `uv run --project` 자식 프로세스로 CLI를 띄웁니다(`extension/aelix_analytics.py`의 `run_kit`). 그 CLI 프로세스는 `runner`·`data`·`workspace`를 자기 프로세스에서 import하고, `data.py`와 SDK가 그 안에서 duckdb·polars를 import합니다. 실행되는 스크립트도 같은 프로세스입니다 |
| 잠금·타임아웃·종료 | `src/aelix_analytics/_platform.py`의 네 포트 뒤에 있습니다: `FileLocks`(journal·run·Workspace 잠금 — 새 배치의 `.analytics/lock`·`run.lock`·`workspace.lock`, 옛 배치의 `.lab/…`·`report.lock` — 와 전환이 기다리지 않고 잡는 `try_exclusive`, 정해진 시간까지만 `try_exclusive`를 되풀이하는 `exclusive_within`(build 잠금, #21)), `AtomicFiles`(기록 교체, 전환의 "없을 때만 이름을 줌" `publish_new`와 "있으면 실패하는 rename" `rename_new`(지원하지 않는 파일 시스템은 `RenameUnsupported`), 디렉터리를 내용이 없는 이름으로만 옮기는 `rename_dir_new`(#21: `rename_new`, 빈 디렉터리는 비운 뒤 다시, `rename_new`가 없는 POSIX 파일 시스템은 디렉터리에 한해 `rename(2)`. 어느 방법이었는지 돌려줌), 내구 쓰기 `flush_handle`·`flush_dir`), `ProcessControl`(자식 생성·생존 확인·중단 요청·강제 종료, 기기 식별자 `machine_identity`: Linux `/etc/machine-id`, macOS `IOPlatformUUID`, Windows `MachineGuid`, 못 읽으면 None), `RunControl`(run 제한 시간과 취소, D1). 구현은 `core.PLATFORM`(모듈을 불러올 때 `_platform.detect()`가 한 번 고른 것)이 기본값이고 `Project(root)`가 그것을 씁니다. 시험과 호출자는 `Project(root, platform=…)`로 다른 구현을 넣습니다. 환경 변수나 기록 속 문자열로 구현을 고르지 않습니다. 호출부에는 `sys.platform` 분기가 없습니다. `ProcessControl`은 문서 열기(`open_document`: macOS `open`, 그 밖의 POSIX `xdg-open`, Windows `os.startfile`)와 프로그램 찾기(`find_program`: POSIX는 `shutil.which`, Windows는 작업 디렉터리와 상대 PATH 항목을 빼고 PATH에서만, 경로로 준 것도 `.exe`만)도 맡습니다. 찾은 프로그램은 절대 경로로, 심볼릭 링크를 따라가지 않고 씁니다(mise의 shim처럼 자기 이름으로 동작을 정하는 링크). POSIX 구현은 `fcntl.flock`(`try_exclusive`는 `LOCK_NB`), `os.replace`, `os.link`+`unlink`(`publish_new`), Linux `renameat2(RENAME_NOREPLACE)`·macOS `renamex_np(RENAME_EXCL)`(`rename_new`, 둘 다 없거나 파일 시스템이 거절하면 `RenameUnsupported`), `fsync`(macOS는 `F_FULLFSYNC`)와 디렉터리 fd의 `fsync`, SIGINT로 묻기, `setitimer`·SIGALRM, `start_new_session`과 `os.killpg(SIGKILL)`입니다. Windows 구현은 `msvcrt.locking`(경합이면 다시 시도, `try_exclusive`는 한 번), 다른 프로세스가 연 파일의 교체 거절(WinError 5·32·33)을 약 2초 동안 다시 시도하는 `os.replace`와 같은 예산의 `os.rename`(`publish_new`와 `rename_new`, 있는 이름은 덮어쓰지 않음), `os.fsync`(디렉터리는 하지 않음), 요청 파일과 `signal.raise_signal(SIGINT)`로 묻기, `threading.Timer`와 `raise_signal`로 제한 시간, `CREATE_NEW_PROCESS_GROUP`과 `taskkill /F /T`입니다. `taskkill`은 시스템 디렉터리(`GetSystemDirectoryW`, 그 호출이 실패하면 `%SystemRoot%\System32`)의 `taskkill.exe`를 절대 경로로 실행합니다 — 이름만 주면 CreateProcess가 호출자의 작업 디렉터리(aelix의 작업 디렉터리, 흔히 프로젝트)를 먼저 찾습니다. 콘솔 이벤트(`CTRL_BREAK_EVENT`)와 `_thread.interrupt_main`은 쓰지 않습니다 — 측정에서 앞의 것은 `uv`를 곧바로 끝내 그 자식을 기록 없이 남겼고, 뒤의 것은 잠든 주 스레드를 깨우지 못했습니다 |
| 생존 확인 | `running` 기록의 pid가 pid일 수 없는 값(0, 음수, bool, 플랫폼 범위 밖)이면 살아 있지 않습니다. 다른 사용자의 프로세스가 그 id를 가지면 재사용으로 보고 살아 있지 않다고 답합니다. 운영체제가 답하지 않으면 살아 있다고 보아 기록을 낮추지 않습니다. 같은 사용자의 프로세스가 재사용한 pid는 구별하지 못합니다 |
| 파일명 — 거절 | Windows 예약 장치명(`CON` `PRN` `AUX` `NUL` `CONIN$` `CONOUT$`, 숫자 1–9와 위 첨자 ¹²³이 붙은 `COM`·`LPT` — 첫 점 앞부분을 끝 공백을 빼고 대소문자 없이 비교)은 **사람이나 에이전트가 새 이름을 정하는 두 지점에서만** 거절합니다: `import --name`(`analytics_import`의 `name`)과 `analytics_run`이 만드는 `scripts/<name>.py`. 이미 있는 이름은 거절하지 않습니다 |
| 파일명 — 스크립트 경로 | run은 어느 플랫폼에서나 같은 뜻으로 읽히는 프로젝트 상대 경로만 기록합니다. 루트(`/`·`\`)나 드라이브(한 글자 뒤 콜론: `C:`, `é:`)로 시작하는 경로, 첫 구성 요소가 `~`로 시작하는 경로, `/`와 `\`로 나눈 구성 요소가 비었거나 `.`·`..`인 경로, 관리 디렉터리(`.venv` `.analytics` `runs` `workspace`, 표식의 배치 하나의 것: kit 0.8.0 전에는 `.venv` `.lab` `runs` `report`) 안의 경로 — `\` 구분자와 대소문자 변형 포함 — 는 기록하기 전에 `script_location`으로 거절합니다. 이전 기록을 재실행할 때도 같은 규칙을 적용하고, 링크를 따라간 실제 위치가 프로젝트 안이며 관리 디렉터리 밖인지 확인합니다. 포함 판정은 철자를 맞춘 실제 경로로 하므로(다른 대소문자로 적은 macOS 절대 경로도 받음) 밖을 가리키는 링크 아래의 스크립트는 프로젝트 밖입니다. 기록은 저장된 철자입니다(kit 0.5.0) |
| 파일명 — run 안 | run 안의 `analytics.save`와 스크립트가 직접 쓰는 경로는 거절하지 않습니다. 보존된 스크립트는 출력 파일이 지워진 뒤에도 다시 실행돼야 하기 때문입니다. 대신 run의 `warnings`에 남깁니다 — 출력과 차트 파일의 **모든 경로 구성 요소**를 검사하므로 `data/derived/con/value.parquet`도 걸립니다. 이 경고는 다른 경고를 가리지 않도록 묶어서 마지막에 둡니다 |
| 파일명 — 차트 | kit이 저장하는 차트 파일(`analytics.visualize`의 이미지·plotly JSON·플롯 데이터)만 이식 가능한 이름으로 바꿉니다(`con` → `con_.png`). 정체성 `script::id`는 생성된 id까지 그대로입니다. 이 대응은 단사입니다 — 차트 id는 slug이라 `_`를 포함할 수 없으므로 `con-file` 같은 보통 id와 충돌하지 않습니다. 스크립트가 차트 id 본래 이름에 쓴 파일(차트 `con`의 `charts/con.png`, 대소문자를 구별하지 않는 파일 시스템에서는 `charts/CON.png`도)은 이전 구현이 그 차트를 쓰거나 덮어쓴 파일이므로 따로 차트로 기록하지도 경고하지도 않고, 그 차트가 버려지면 함께 지웁니다. 그 밖에 스크립트가 run 디렉터리에 직접 쓴 파일(`register_loose_files`)은 스크립트가 정한 이름 그대로 차트가 되며 위 경고로만 알립니다 |
| 경로·인코딩 | 리포트의 절대 경로 링크는 기록한 플랫폼 기준으로 해석한 `file://` URL입니다(`C:\…` → `file:///C:/…`, `\\server\share\…` → `file://server/share/…`). 그래서 POSIX에서 이름이 `X:\`나 `\\`로 시작하는 프로젝트 파일은 그 Windows 경로로 링크되거나, 공유 이름이 없으면 링크되지 않습니다. CLI는 인자를 읽기 전에 표준 스트림을 UTF-8(`errors='replace'`)로 고정하고, 텍스트를 읽는 파일·자식 프로세스 호출은 인코딩을 명시합니다. run 로그도 UTF-8이며 인코딩할 수 없는 문자(짝 없는 surrogate)는 `?`로 씁니다. kit이 쓰는 텍스트 파일(B)은 `core.open_text`·`core.write_text`로만 쓰며(UTF-8, `_platform.TEXT_NEWLINE` = LF, 번역 없음; `tests/test_line_endings.py`의 가드가 확인), run 로그를 감싸는 스트림도 줄 끝을 번역하지 않습니다(kit 0.4.0부터). run 동안 stdout·stderr는 파일 기술자와 Python 스트림을 함께 바꾸고, 출력은 이전처럼 블록 단위로 버퍼링됩니다. 이렇게 해서 콘솔 전용 스트림이 파일에 쓰지 못하는 문제를 피합니다. Windows에서는 설치본 `analytics`를 의사 콘솔(ConPTY)에서 실행해 확인했습니다(측정): run의 stdout 로그에 스크립트의 한국어 출력이 남았고, 콘솔 코드 페이지 437과 949에서 한국어 제목이 콘솔에 그대로 보였습니다. 이것은 Python의 콘솔 경로로 쓴 kit의 출력(결과 줄의 한국어 제목)에 대한 결과입니다. 런처의 글도 같은 경로로 쓰인다고 봅니다(코드에서 읽음, 실행하지 않았습니다). 콘솔 파일 기술자에 바이트를 직접 쓰는 출력과, 출력 파이프가 없는 고전 콘솔의 글 순서·인코딩은 실행하지 않았습니다(`not_run`) |
| 사람용 진입점 | 체크아웃의 `bin/analytics`(POSIX 셸, kit 0.3.0 전 `bin/lab`)과 설치본의 `analytics`(stdlib Python 런처, 모든 플랫폼; Windows에서는 `analytics.exe`)입니다. `bin/analytics`는 wheel로 설치하지 않습니다. 하위 명령은 둘 다 `record`·`render` 등이고 옛 `note`·`report`는 usage와 2입니다. 둘은 같은 명령·인자·usage(바이트까지)·종료 코드와 옛 환경 변수의 오류(D)를 지키고 kit의 출력을 바이트 그대로 넘기며, POSIX에서 같은 stand-in uv로 동등성을 시험합니다. 런처는 자식을 같은 process group·콘솔에서 표준 스트림을 물려준 채 기다리고 SIGINT·SIGBREAK를 기록만 하므로, 터미널의 Ctrl+C를 런처는 다시 보내지 않고 kit의 기록을 기다려 kit의 종료 코드로 끝납니다. uv는 자기 표준 입력이 터미널이 아니면 200 ms 뒤 kit에 한 번 더 보냅니다(`bin/analytics`에서도 같습니다). 런처가 무시된 SIGINT를 물려받으면(셸의 백그라운드 작업) 그대로 두어 kit도 무시한 채 시작합니다. 자식을 시작하는 순간에 온 Ctrl+C는 자식이 뜬 뒤 한 번 더 보냅니다(POSIX). 그 순간 터미널의 Ctrl+C를 이미 받은 자식에게는 두 번 갑니다. Windows에서는 다시 보내지 않습니다 — 한 프로세스에 SIGINT를 보낼 방법이 없고, 시험이 이를 고정합니다. 같은 콘솔의 자식은 콘솔의 Ctrl+C를 직접 받습니다. Windows 콘솔의 Ctrl+C도 런처가 다시 보내지 않고 kit의 기록을 기다려 kit의 종료 코드로 끝납니다(측정: 의사 콘솔과 고전 콘솔에서 런처가 `cancelled` 기록 뒤 3으로 끝났고 남은 프로세스가 없었습니다. Ctrl+Break는 G). 두 번 오더라도 kit은 run을 구간마다 한 번만 중단합니다(D1). 런처와 `bin/analytics`의 차이: 런처만 받은 SIGTERM은 kit의 `run`에만 전하고(run이 `cancelled`로 기록), 그 밖의 단계(init·migrate·sync·status·context·import·query·record·render·demo와 `analytics open`의 문서 열기)는 끝까지 두고 다음 단계를 시작하지 않은 채 143으로 끝납니다(`bin/analytics`의 셸은 그 자식을 남기고 곧바로 끝납니다). 이 SIGTERM은 POSIX의 것입니다 — Windows에서는 다른 프로세스가 처리기에 SIGTERM을 보낼 수 없고 `os.kill`·`taskkill /F`가 런처를 곧바로 끝냅니다(강제 종료, D1). 런처가 Ctrl+C나 SIGTERM을 기록한 뒤에는 다음 단계를 — `analytics open`의 문서 열기도 — 시작하지 않습니다. 단계를 시작하는 그 짧은 순간 온 신호는 그 단계를 막지 못할 수 있습니다. 그러면 Ctrl+C는 그 단계에 다시 보내고 SIGTERM은 kit의 `run`에만 보내며, 문서를 여는 프로그램에는 어느 것도 보내지 않으므로 리포트가 열릴 수 있습니다. uv가 없으면 런처는 자기 문구로 127입니다(`bin/analytics`은 셸의 오류로 끝나며, macOS의 sh는 없는 경로에 1). 런처는 macOS에서만 `open`을 씁니다(`bin/analytics`은 `open`이 있으면 어디서나). dash로 도는 `bin/analytics`은 Ctrl+C 뒤 SIGINT로 끝납니다. 측정한 경계 사례의 차이: 빈 첫 인자(`analytics ""`)는 `bin/analytics`에서 status, 런처에서 usage와 2입니다. 실행할 수 없는 uv(디렉터리이거나 실행 권한이 없는 파일인 `AELIX_ANALYTICS_UV`, PATH에서 실행 권한이 없는 `uv` 파일)는 `bin/analytics`에서 셸의 오류와 셸·플랫폼에 따른 종료 코드(126·127·1), 런처에서 uv를 찾지 못했다는 문구와 127입니다. 찾았지만 시작할 수 없는 uv(없는 인터프리터를 가리키는 스크립트)는 `bin/analytics`에서 셸의 오류와 126(macOS의 sh)·127(dash), 런처에서 시작할 수 없다는 문구와 127입니다. 문서를 여는 프로그램이 없으면 둘 다 127이고, 런처는 자기 문구를, `bin/analytics`은 셸의 오류를 냅니다. 작업 디렉터리가 지워졌으면 런처는 읽을 수 없다는 문구와 1로 끝나고, `bin/analytics`은 macOS의 sh에서 셸의 오류와 1로 끝나지만 dash에서는 프로젝트를 찾는 반복이 끝나지 않습니다(kit 0.3.0 전의 `bin/lab`과 같습니다). `AELIX_ANALYTICS_UV`의 `~`와 끝의 `/`는 런처만 풀어 uv를 실행합니다(`bin/analytics`은 dash 127, macOS의 sh 1). 런처 자신의 글을 닫힌 파이프에 쓰면 `bin/analytics`은 141, 런처는 `BrokenPipeError`와 120이고, 표준 출력을 닫은 채(`>&-`) `--help`를 부르면 `bin/analytics`은 2, 런처는 traceback과 1입니다. symlink로 들어온 작업 디렉터리에서 `init ../DIR`은 `bin/analytics`에서 kit이 프로젝트를 만든 뒤 실패하고(셸에 따라 1이나 2), 런처에서는 끝까지 진행합니다. 런처 자신의 글(usage, 안내)은 로캘과 상관없이 UTF-8 바이트입니다. 그 안의 경로·값은 Python의 파일 시스템 인코딩이 글자로 읽은 부분을 그 글자의 UTF-8로, 읽지 못한 바이트를 받은 그대로 씁니다. 그 인코딩이 UTF-8이면(macOS; Linux의 UTF-8 로캘과, Python이 기본으로 UTF-8 모드로 도는 C 로캘) 모든 경로·값이 받은 바이트 그대로이고, 그 인코딩이 Latin-1·EUC-KR 같은 것이면(그런 로캘의 Linux) UTF-8인 이름도 바뀝니다(`bin/analytics`은 늘 받은 바이트). 런처는 `AELIX_ANALYTICS_RUNTIME_PATH`를 따르지 않고 자기 kit을 씁니다 |
| 배포 형태 | wheel 하나를 hatchling이 체크아웃에서 만듭니다(`uv build`): package `aelix_analytics` — kit 전체(체크아웃의 `src/aelix_analytics`: 템플릿·assets·데모 스크립트 포함, 런처 `cli.py`, 실행 루트 위치 `_install.py`, manifest)와 확장 `extension.py`(체크아웃의 `extension/aelix_analytics.py`) — 와, 같은 소스의 사본 `aelix_analytics/kit/aelix_analytics`(실행 루트 `aelix_analytics/kit`). 자식은 실행 루트만 `PYTHONPATH`로 받고 사본에는 `extension.py`가 없습니다. 버전은 0.32.1입니다(`KIT_VERSION`, manifest와 같음). 의존성은 없고, 분석 라이브러리는 프로젝트 환경에만 설치됩니다. aelix 연동은 이 wheel을 aelix의 환경에 설치하는 것이며 extra는 없습니다. 개발 환경은 `package = false`로 프로젝트를 설치하지 않습니다. 라이선스는 Apache-2.0입니다(`LICENSE`; wheel의 `License-Expression`과 manifest의 `license`). 관리자는 GitHub 핸들 `handochan`이고 이메일은 적지 않습니다(wheel의 `Author`·`Maintainer`, manifest의 `authors`). 배포 이름은 `aelix-analytics`입니다(2026-10-17 소유자 결정, #24). wheel의 설명은 README이고, 빌드가 그 상대 링크를 그 버전 tag(`v<번호>`)의 GitHub 주소로 바꿉니다(hatch-fancy-pypi-readme, 패키지 색인에서 열리도록). 게시는 0.32.1부터(0.32.0은 후보까지만 만들고 게시하지 않음, 2026-11-09 소유자 결정, #24) PyPI와 GitHub Release이고, 절차는 [기여 가이드](../CONTRIBUTING.md#릴리스-절차)의 릴리스 절차입니다 |

### F1. 이전 구현(`48b79cc`)과 달라진 POSIX 동작

이식 가능한 경계를 적용하면서 POSIX에서도 다음이 바뀌었습니다. 나머지 POSIX 동작 — 출력 버퍼링, SIGINT로 묻기 — 는
이전과 같습니다.

- 새 dataset·스크립트 이름의 예약 장치명과, 다른 플랫폼에서 다르게 읽히는 스크립트 경로를 거절합니다(F 표). 이전
  기록의 재실행도 같은 경로 규칙을 따르며, 프로젝트 밖으로 나가는 링크나 `runs/`로 가는 링크를 거친 재실행을 거절합니다.
- 리포트의 절대 경로 링크가 `file://` URL입니다. 예약 id의 차트 파일은 `_`를 붙인 이름으로 저장하고, 출력의 예약
  이름은 경고합니다.
- run의 중단(D1): 준비 구간의 취소도 `cancelled`로 기록합니다. 구간마다 한 번만 중단합니다. 제한 시간의 시그널을
  가로챈 스크립트와, 제한 시간이 지난 뒤 취소가 온 run은 `timeout`입니다. kit이 run 전체 동안 SIGALRM을 점유합니다.
- `snapshot_failed`·`record_failed`(D): 첫 기록을 UTF-8로 쓸 수 없을 때(제목·스크립트 이름·`LAB_ACTOR`·`LAB_SESSION`에
  UTF-8이 아닌 바이트)도 run 디렉터리를 지우고 답합니다. 스크립트가 `sys.stdout`이나 `sys.__stdout__`을 닫거나 떼어
  내거나 인코딩을 바꾸거나, 그 `write`를 바꿔도 CLI의 JSON 줄이 남고 그대로 읽힙니다(D). 이전 구현은 그 줄을 잃거나
  깨뜨렸습니다.
- 홈이 없는 `~user/…` 경로(`lab.path`, `lab.chart`의 파일, 선언한 입력, 정적 입력 스캔, `lab import`와 확장의
  `lab_import`의 원본)는 이전처럼 `RuntimeError`로 끝나거나 기록에서 빠지지 않고 적힌 그대로의 경로로 읽습니다(원본은
  작업 디렉터리 기준). 이 kit 자신의 경로에서 `~`로 시작하는 첫 구성 요소는 그것이 가리키는 홈 디렉터리가 실제로
  있을 때만 펼칩니다. Windows의 Python은 USERNAME이 사용자 프로필 디렉터리의 이름과 같으면 없는 사용자에게도 그 옆의
  홈을 추측하므로(`~$budget.xlsx` → `C:\Users\$budget.xlsx`), 이전에는 Windows에서 그런 경로를 `C:\Users` 아래의 없는
  경로로 읽었습니다(다르면 POSIX처럼 `RuntimeError`였습니다). 이제 kit 자신의 경로는 모든 플랫폼에서 같은 규칙을
  따릅니다. 다만 어떤 이름에 홈이 있는지는 플랫폼마다 다릅니다(`~Public`은 Windows에만 있습니다). 새 run의 스크립트
  경로로는 거절합니다(F 표).
  스크립트가 Polars·DuckDB로 읽어 기록되는 입력은 kit의 규칙이 아니라 그 라이브러리가 `~`를 푸는 방식대로 기록합니다.
  Polars는 `os.path.expanduser`로 펼치므로 POSIX에서는 없는 사용자의 `~이름`을 적힌 그대로 기록하고(이전에는 기록에서
  빠졌습니다), Windows에서는 위의 추측한 홈을 엽니다. DuckDB는 `~` 자리에 자기 홈 디렉터리를 넣고 나머지를 그대로
  붙입니다. kit은 그 홈을 HOME(Windows에서는 USERPROFILE)으로 보고 `~/x.csv`를 그 홈의 파일로 기록하므로, 스크립트가
  DuckDB의 `home_directory`를 바꾸었거나 HOME이 없으면 DuckDB가 연 파일과 다를 수 있습니다. `~이름…`(DuckDB에서는 홈
  디렉터리 경로 뒤에 `이름…`을 붙인 것)은 기록하지 않습니다. 이전 구현은 여기서 아무것도 기록하지 않거나, 그 사용자의
  홈이 있으면 DuckDB가 읽지 않은 그 홈의 파일을 기록했습니다.
- 정적 입력 스캔: 이런 문자열 하나, 또는 따옴표로 감싼 데이터 파일 이름을 담은 SQL 문자열 하나(`"SELECT * FROM
  'data/raw/sales.parquet'"`) 때문에 스캔이 찾은 입력을 모두 잃던 것을 고쳤습니다. 뒤의 것은 kit의 첫 구현부터 있던
  결함입니다. 이제 문자열마다 따로 실패하고, 문자열 안에 따옴표로 감싼 데이터 파일 이름(SQL 문자열의 것이든,
  메시지나 docstring이 인용한 것이든)과, 적힌 그대로 프로젝트 안에 있는 `~`로 시작하는 이름(`~$budget.xlsx`)도 입력으로
  기록합니다. 이전에는 그런 스크립트의 스캔 입력이 하나도 기록되지 않았습니다. 그래서 이전 구현의 그런 기록을 재실행하면
  읽는 파일이 바뀌지 않았어도 확장은 `inputs differ`, 리포트는 `입력 다름`을 보입니다(판정은 같습니다). 기록에 담을 수 없는
  이름(G의 UTF-8이 아닌 이름)은 스캔이 입력으로 넣지 않고, 같은 glob이 찾은 다른 파일은 기록합니다.
- 예약 id의 차트가 버려지면(같은 id로 다시 기록, 자동 캡처 뒤 이름 붙이기) 그 id 본래 이름의 파일
  (`charts/aux.png`)도 이전 구현처럼 지웁니다. 대소문자를 구별하지 않는 파일 시스템에서는 `charts/AUX.png`도 같은 파일로 봅니다.
  그래서 그런 파일 시스템에서 스크립트가 `charts/AUX.png`를 먼저 쓰고 id `aux` 차트를 기록하면, 이전 구현은 한 파일을
  차트 두 개(`aux`, `aux-2`)로 기록했지만 지금은 하나로 기록합니다. 이전 구현의 그런 기록을 재실행하면 `aux-2`가 없다는
  불일치가 나옵니다. 스크립트가 그 이름에 쓴 파일은, 차트와 다른 그림이어도 차트로 기록하지도 경고하지도 않고
  `charts/`에 남습니다(F 표의 본래 이름 규칙).
- 인코딩: CLI는 인자를 읽기 전에 UTF-8로 고정합니다. 짝 없는 surrogate는 이전에 C·UTF-8 로캘에서 stdout에는 바이트
  그대로, stderr에는 `\udcXX` 이스케이프로 쓰였고 다른 UTF-8 로캘에서는 run이 실패했습니다. 지금은 둘 다 `?`이고 run은
  `ok`입니다. 이전 run들의 출력 스트림은 인터프리터가 끝날 때도 비우되, 1초까지만 기다리고 그때까지 쓰지 못한 글은
  잃습니다. 스크립트가 남긴 스레드가 그 버퍼를 쥔 채 막혀 있어도, 읽는 쪽이 늦어도 그렇습니다(이전 구현은 읽는 쪽을
  끝까지 기다렸습니다). 그 기다림에 쓸 스레드를 시작할 수 없으면 비우지 않습니다. run 뒤의 CLI 결과는 새 줄에서
  시작합니다(D). 스크립트가 남긴 데몬 스레드가 run 동안 잡아 둔 `sys.stdout` 자체로 계속 쓰고 있으면, 인터프리터가
  끝날 때 SIGABRT로 끝나지 않습니다(이전 구현은 그렇게 끝날 수 있었습니다). `print()`로 쓰거나, `sys.stdout.buffer`
  또는 그것을 감싼 스트림으로 쓰는 스레드는 이전처럼 SIGABRT로 끝날 수 있습니다(D).
- 생존 확인: pid일 수 없는 값(0, -1 등)은 살아 있지 않습니다. 이전에는 살아 있다고 읽거나 오류로 끝났습니다.
- 확장의 중단: 대기 중에 `uv` wrapper가 이미 끝났는데 자손이 파이프를 쥐고 있으면 10초 뒤 그 그룹을 강제로 끝냅니다
  (이전에는 보내지 않았습니다). 강제 종료 뒤의 대기에도 상한이 있습니다. 멈추는 중에 출력을 쏟는 kit을 SIGKILL하지
  않습니다.

배포본을 더하면서(ADR-0004, `d9e7cc5` 대비) POSIX에서 다음이 바뀌었습니다.

- 새 프로젝트 템플릿이 `kit/template/`에서 `kit/labkit/template/`(kit 0.2.0부터 `src/aelix_analytics/template/`)로 옮겨 labkit의 package data가 되었습니다. 그래서
  run의 `env.kit_sha256`이 템플릿 파일(`CONTEXT.md`, `pyproject.toml`)도 덮고, 같은 코드에서 값이 한 번 바뀌며 리포트가
  한 번 다시 만들어집니다. 무엇도 이 값을 비교하지 않습니다.
- `init`은 무엇이든 만들기 전에 템플릿을 읽습니다. 읽을 수 없으면 `template_missing`으로 답하고 아무것도 만들지
  않습니다(이전에는 traceback으로 끝나며 반쯤 만든 프로젝트를 남겼고, 다시 `init`하면 비어 있지 않다고 거절했습니다).
- `/lab open`은 opener를 aelix의 터미널과 떼어 놓은 채(자기 session, 표준 스트림 없음) 시작합니다. macOS는 `open`,
  그 밖의 POSIX는 `xdg-open`이고, 그것이 없으면 이전처럼 `webbrowser`로 엽니다. opener를 시작하지 못하면 그렇다고
  답합니다. `webbrowser`가 열지 못한 것(이전과 같습니다)과 떼어 놓은 opener가 실패한 것(이전에는 그 오류가 aelix의
  터미널에 찍혔습니다)은 알리지 않고 열었다고 답합니다.
- 한 aelix에서 이 확장의 두 번째 사본은 설정되지 않고 stderr에 알립니다(A).
- 확장이 찾은 uv를 링크를 따라가지 않은 절대 경로로 씁니다(이전에는 링크를 풀었습니다). 그래서 mise의 shim으로 설치한
  uv에서 kit 명령이 mise 자체로 실행되어 실패하던 것이 고쳐지고, `/lab where`는 링크의 경로를 보여 줍니다.
- `/lab note`·`lab_note` 뒤의 리포트 예약과 `/lab where`의 uv 조회는 어떤 예외로도 명령을 실패시키지 않습니다. 이전에는
  기록한 뒤에 오류로 답할 수 있었습니다.

kit 0.2.0([#9](https://github.com/handochan/aelix-analytics/issues/9)의 첫 PR, kit을 package `aelix_analytics`로 옮김)에서 다음이
바뀌었습니다. 기록의 형식과 이름(B·C)은 그대로입니다.

- 모듈 이름이 `labkit`에서 `aelix_analytics`로, 체크아웃의 실행 루트가 `<pack>/kit`에서 `<pack>/src`로 바뀌었습니다(D).
  `labkit`을 import하는 스크립트는 안내와 함께 실패합니다(D). `AELIX_LAB_KIT`는 `aelix_analytics/`를 담은 디렉터리를
  가리켜야 하고, 이전 값(`<pack>/kit`)이면 확장이 "kit not found"로 로드되지 않습니다.
- 새 프로젝트의 `lab.json`의 `kit_version`과 run의 `env.kit_version`이 0.2.0입니다. `env.kit_sha256`은 해시하는 package
  디렉터리에 런처 파일(`cli.py`·`_install.py`·`aelix-plugin.toml`)이 더해져 같은 코드에서 한 번 바뀝니다. 체크아웃과 설치본의
  실행 루트가 같은 파일을 담으므로 같은 커밋이면 같은 값이고, 무엇도 이 값을 비교하지 않습니다.
- 설치된 배포본 자신의 package를 `python -m aelix_analytics`로 부르면 거절합니다(D).
- 확장의 telemetry는 kit을 모듈로 부르는 bash 명령에 `python_via_bash`를 붙이지 않습니다. python(또는 `uv run`)에 그 옵션
  다음으로 준 `-m aelix_analytics`와, 문장이 시작하는 자리(명령·줄의 처음, `;` 뒤, `-c` 인자의 여는 따옴표 바로 뒤)의
  `import aelix_analytics`·`from aelix_analytics import`입니다. 이전에는 `labkit`이라는 글자가 든 명령이었습니다. 경로에
  `aelix_analytics`가 들어 있을 뿐이거나 그 글자가 주석·문자열에 있을 뿐인 명령에는 붙습니다. 판정은 정규식이라 문자열 안의
  `; import aelix_analytics`는 구별하지 못합니다.
- 도움말·hint·경고·오류 메시지·리포트의 SDK 호출 예가 `analytics.read(…)` 형태입니다(이전 `lab.read(…)`). 새 run의 기록에
  남는 경고·오류의 글도 그렇습니다. 이전 run의 기록은 바이트 그대로이고, 리포트는 다시 만들 때 새 글을 씁니다. 기록의 `via`
  값(`lab.read`·`lab.chart` 등)은 그대로입니다(B·C, ADR-0005 결정 2).

kit 0.3.0([#9](https://github.com/handochan/aelix-analytics/issues/9)의 둘째 PR, 공개 이름 전환)에서 다음이 바뀌었습니다. 기록의 형식과
저장 이름(B·C의 `lab.json`·`.lab/`·`lab.*/1`·`lab-projects.json`·`via` 값·기록 종류)은 그대로입니다. 위 F1의 항목과 아래 G의 측정은
그때의 이름(`bin/lab`, `/lab`, `lab_*`, `LAB_*`)으로 적었거나 측정한 것이고, 이 PR은 이름만 바꾸어 동작을 바꾸지 않았으므로 G의
현재 서술은 새 이름으로 고쳐 적었습니다.

- 사람용 명령 `bin/lab` → `bin/analytics`(설치본 `analytics`와 usage·메시지가 같은 바이트), 하위 명령 `note`·`report` → `record`·`render`
  (런처·`bin/analytics`·kit CLI. 옛 이름은 사용법 오류). aelix 명령 `/lab` → `/analytics`(`note KIND TEXT`·`gap TEXT` → `record KIND TEXT`·
  `record gap TEXT`, `report` → `render`), 도구 `lab_*` → `analytics_*`(`lab_note` → `analytics_record`, 여섯 개 그대로, 인자 그대로, 응답 첫
  줄의 접두사도 도구 이름), flag `--lab-project` → `--analytics-project`, 확장 파일 `extension/aelix_lab.py` →
  `extension/aelix_analytics.py`(설치본은 그대로 `aelix_analytics/extension.py`), SDK `note`·`chart` → `record`·`visualize`(D).
- 환경 변수 `LAB_PROJECT`·`AELIX_LAB_PROJECT` → `AELIX_ANALYTICS_PROJECT`(하나로 합쳐 CLI와 확장이 함께 읽음, A), `LAB_ACTOR`·
  `LAB_SESSION`·`LAB_STYLE`·`LAB_RUN_ID`·`LAB_RUN_DIR`·`LAB_CANCEL_FILE` → `AELIX_ANALYTICS_*`, `AELIX_LAB_KIT` →
  `AELIX_ANALYTICS_RUNTIME_PATH`, `AELIX_LAB_UV`·`AELIX_LAB_TRUST_FILE` → `AELIX_ANALYTICS_UV`·`AELIX_ANALYTICS_TRUST_FILE`. 사용자가
  설정하던 옛 이름 여덟 개와 옛 flag는 그것을 읽던 쪽이 새 이름을 알리는 오류로 멈춥니다(A, D). 별칭은 없습니다.
- 새 프로젝트의 `lab.json`의 `kit_version`과 run의 `env.kit_version`이 0.3.0입니다. kit이 명령을 가리키는 글(프로젝트가 없을 때의
  hint `analytics init DIR`, run 쪽의 재실행 안내 `analytics run --rerun-of …`, 템플릿 `.gitignore`의 `analytics render`, 데모의
  `analytics demo NEW_DIR`)과 도구 설명·도움말·맥락 블록 머리(`# Active analytics project`)가 새 이름을 씁니다. 새 run의 기록에
  남는 경고·hint의 글도 새 이름입니다(예: 차트 경고의 `analytics.visualize`, `note`·`chart`를 쓴 run의 `error.hint`). 이전 run의
  기록은 바이트 그대로입니다. 새 프로젝트의 `CONTEXT.md` 템플릿도 도구 이름이 바뀌었고, 기존 프로젝트의 `CONTEXT.md`는 그대로입니다.
- 확장의 telemetry `tool` 값은 새 이름이고(C5), 우회 의심 판정은 `bin/analytics`를 부르는 bash 명령에 `python_via_bash`를 붙이지
  않습니다(이전 `bin/lab`). 확장이 core를 로드하는 합성 package의 이름 접두사가 `aelix_analytics_runtime_`입니다(이전 `aelix_lab_kit_`).

kit 0.4.0([#42](https://github.com/handochan/aelix-analytics/issues/42), 줄 끝 — [ADR-0007](decisions/0007-line-endings.md))에서 다음이
바뀌었습니다. 기록의 형식·필드와 저장 이름은 그대로이고, 바뀐 것은 Windows에서 쓰는 바이트와 화면·이벤트의 글입니다.

- 모든 플랫폼: 새 프로젝트에 `.gitattributes`(`* -text`, B)가 생기고 run의 출력 비교에서 빠집니다. 줄 끝만 바뀐 입력·코드에 사유
  `line_endings_only`가 붙고(E; JSON에 입력의 `reason`, status 차트 행의 `change_reasons`·`code_reason`가 더해짐), 줄 끝만 바뀐 CONTEXT
  버전의 이벤트 글이 `CONTEXT.md line endings changed`입니다(C5). inline 스크립트와 kit이 쓰는 HTML(Workspace 페이지, `html`·altair 차트)은
  내용의 CR까지 LF로 씁니다. 템플릿에 채우는 제목·목표의 CR도 LF가 됩니다(kit 0.24.0의 #65부터 `pyproject.toml`의 값은 TOML escape로 넣어 CR도 `\r`로 보존합니다. 파일의 줄 끝은 LF). 해시 캐시 항목에 줄 끝 변형의 해시가 더해질 수
  있습니다(`.lab/cache/`, 파생물; 옛 kit은 그 항목을 다시 계산합니다). altair 차트는 경로 대신 버퍼로 받아 씁니다.
- Windows: 기록(JSON·JSONL)·템플릿 사본·`.python-version`·inline 스크립트·Workspace·차트 HTML·JSON·build stamp·데모의 `CONTEXT.md`·
  run 로그(스크립트의 `print`)가 CRLF에서 LF가 됩니다. 그래서 같은 내용의 기록과 inline 스크립트의 `script.sha256`이 다른 플랫폼과
  같습니다. 저장소가 LF이므로(루트 `.gitattributes`) 새 체크아웃과 그 wheel, `env.kit_sha256`도 다른 플랫폼과 같습니다. 스크립트가
  남긴 스레드가 CLI run 뒤에 출력한 글도 LF입니다(결과 JSON 줄은 그대로 CRLF, G).
- 새 프로젝트의 `lab.json`의 `kit_version`과 run의 `env.kit_version`이 0.4.0입니다. kit 0.4.0 전에 Windows에서 쓴 기록은 CRLF 그대로
  읽고 고쳐 쓰지 않습니다(G).

[#32](https://github.com/handochan/aelix-analytics/issues/32) 1번(결과 줄의 Unicode 줄 구분 문자)에서 다음이 바뀌었습니다. 기록과
`kit_version`은 그대로이고, 바뀐 것은 CLI 결과 줄의 바이트와 그 줄을 읽는 방식입니다.

- CLI의 결과 줄이 U+2028·U+2029·U+0085를 `\u2028`·`\u2029`·`\u0085`로 이스케이프해 씁니다(D). 이전에는
  `json.dumps(ensure_ascii=False)`대로 그대로 썼고, 확장이 kit의 stdout을 `str.splitlines()`로 나누어 그 줄이 끊겼습니다. 그래서
  run의 stdout·stderr·오류·제목, `query`의 값, `import`한 데이터셋의 설명처럼 결과에 그 문자가 들어간 명령은, 명령은
  끝났는데도(run은 기록됐는데도) 확장에 `kit_failed … without a result`로 보였습니다(이전 구현 `48b79cc`에도 있던 결함). CLI
  `record`의 결과 줄에도 note의 글이 들어가 이제 이스케이프됩니다. 확장의 `analytics_record`·`analytics_status`는 kit을 프로세스
  안에서 불러 이 줄을 읽지 않고, 스크립트의 `analytics.record` 글은 run의 결과에 들어가지 않습니다.
- 확장은 kit의 stdout을 LF에서만 나누고 LF 앞의 CR은 버립니다. 이전 kit이 그 문자를 그대로 쓴 결과 줄도 온전히 읽습니다. 앞뒤
  공백을 지운 뒤에도 CR이 남은 줄은 결과로 받지 않으므로, 단독 CR을 담은 스레드의 글을 결과로 받지 않는 것은 이전과 같습니다.
- kit의 데모, 저장소 도구(`tools/platform_smoke.py`)와 시험 helper는 `str.splitlines()` 대신 LF에서 나눕니다. 텍스트 모드로
  읽으므로 CRLF와 단독 CR은 그 전에 LF로 바뀌고, 세 문자는 줄을 나누지 않습니다.

[#10](https://github.com/handochan/aelix-analytics/issues/10)(영어 기본 UI와 사용자 글의 보존)에서 다음이 바뀌었습니다. 기록의 형식·필드,
`kit_version`, 저장 이름은 그대로이고, 바뀐 것은 kit이 보이는 글과 새 프로젝트·데모의 기본값입니다.

- Workspace: 탭·제목·배지·버튼·빈 화면·tooltip·aria-label·오류 글이 영어이고 문서의 `lang`이 `en`입니다(이전 `ko`). 탭 이름은
  Overview·Visualizations·Timeline·Data·Runs·Context·Evaluation, 평가 탭의 구역은 Workflow feedback·Record coverage·Tool usage·Possible
  workarounds입니다. 기록 종류의 label은 `todo`가 Next step, `gap`이 Workflow feedback이고(기록의 값은 그대로), run 상태는 Succeeded·Error
  등, 재실행 비교는 Matched·Different·Run failed·Inconclusive(기록의 `verdict`는 그대로)입니다. 차트의 첨부 표는 `Attached data`, 같은
  스크립트의 최신 run에 없는 차트는 `Absent from latest run`입니다. 용량 단위가 `KiB`·`MiB`·`GiB`입니다(계산은 이전과 같은 1024 단위).
  URL anchor·요소 id·class·링크 대상은 그대로입니다. CSS 글꼴 목록에 Windows·Linux의 한국어 글꼴이 더해졌습니다.
- 사용자 내용(Workspace): 사람과 스크립트가 쓴 글은 번역하거나 Unicode 정규화하지 않고 쓴 그대로 보입니다. `CONTEXT.md`는
  Markdown으로 그리고(HTML은 그리지 않아 글자로 보임), 그 밖의 글(기록 글, 제목, caption, 열 이름과 값, 데이터셋 이름, 경로)은 HTML
  escape만 거칩니다(링크 대상은 퍼센트 인코딩, 페이지의 줄 끝은 LF, 표 미리보기는 긴 값을 줄임). 그 글을 담은 요소는 `lang=""`(언어
  모름)이고 kit의 label은 문서의 `en`을 따릅니다. 언어를 추정하지 않고, 화면 낭독기는 그 글을 읽는 사람의 기본 음성으로 읽습니다
  (문서 제목 `<title>`은 kit의 글과 이어 쓴 한 문자열이라 `en`). 데이터셋은 쓴 그대로의 이름(파일 stem)으로 보입니다(이전에는 SQL
  view 이름): 데이터 탭, 데이터셋 페이지의 제목, 입력·출력·참조의 링크 글. 이름과 view가 다르면(예: `My Sales`→`my_sales`,
  `123sales`→`t_123sales`, `data/derived/지역별 매출.parquet`→`___…`, 겹치는 derived의 `…_derived`) 데이터 탭과 데이터셋 페이지가
  view를 옆에 적습니다. view 이름 규칙(E)과 데이터셋 페이지의 파일 이름(`report/data/<view>.html`)은 그대로입니다.
- 새 프로젝트: `CONTEXT.md` 템플릿이 영어이고(섹션 Goal·Analysis focus·Next steps·Current findings·Definitions and rules·Data sources·
  Assumptions and limitations, 고정 표식 `<!-- pin -->`), 목표 없이 만들면 넣는 안내 줄도 영어입니다. uv 프로젝트 이름이
  `analytics-<slug>`입니다(이전 `lab-<slug>`; 새 프로젝트의 `pyproject.toml`과 uv가 만드는 `uv.lock`에만 들어가고 kit은 읽지 않음).
  기존 프로젝트의 파일은 바꾸지 않습니다.
- 맥락의 읽기: `<!-- pin -->`도 섹션을 고정합니다(B). 이름이 표식뿐인 섹션의 이름이 `Section N`입니다(이전 `섹션 N`; status JSON의
  `context_omitted`와 맥락 블록). `analytics_status`·kit `status`의 안내가 `<!-- pin -->`을 권합니다(이전 `<!-- 항상 -->`). #10 전의 kit은
  `<!-- pin -->`을 모르므로 새 템플릿의 섹션을 고정하지 않고 이름에 표식을 남깁니다(내용을 잃지는 않음: 예산 안이면 들어가고, 아니면
  줄 범위로 목록에 남음).
- 데모(`analytics demo`): CONTEXT·데이터셋 설명·run 제목·기록 글·스크립트(제목·축·범례·caption)가 영어이고, 합성 데이터의 지역 값이
  Seoul·Gyeonggi·Busan·Daegu입니다(이전 한국어 지역명; 그 밖의 값은 같은 시드로 같음). 자동 캡처한 차트의 id는 제목에서 만들므로
  데모 차트의 id도 달라집니다. 데모의 CONTEXT는 템플릿의 섹션 순서와 고정을 따릅니다.
- 확장의 도구 설명·응답, CLI·런처의 도움말·오류는 이미 영어였고 바뀌지 않았습니다.

kit 0.5.0([#36](https://github.com/handochan/aelix-analytics/issues/36), 경로 정체성, ADR-0006 9절)에서 다음이 바뀌었습니다(모든 플랫폼).
기록의 형식·번호(`lab.run/1`·`lab.dataset/1`)·저장 이름은 그대로이고, 기록이 담는 경로 값의 규칙이 바뀌었습니다(E의 경로 정체성).
측정은 [측정 기록](verification/2026-10-06-issue-36-path-identity.md)에 있습니다.

- 밖을 가리키는 디렉터리 링크(심볼릭 링크, junction) 아래를 대상마다 한 번 조회해, 그 아래의 출력·데이터셋·입력을 프로젝트 상대
  경로로 기록합니다. `data/`가 심볼릭 링크인 프로젝트에서 run의 출력이 처음으로 기록되고(이전에는 `outputs: []`), 입력은 `data/…`·
  `external: false`이며 데이터셋의 producer·`used_by`가 이어집니다. Windows의 junction인 `data/`는 출력은 이전처럼, 입력·데이터셋
  경로가 프로젝트 상대 경로로 바뀝니다. 밖을 가리키는 파일 링크는 링크의 경로입니다. 같은 대상에 경계 여럿으로 닿으면 코드 포인트
  순으로 가장 앞인 경계의 경로입니다.
- 안을 가리키는 링크와 루트·조상·관리 디렉터리(`runs`·`.venv`·`.lab`·`report`)로 풀리는 링크로는 내려가지 않습니다. 그래서
  `runs/`를 가리키는 Windows의 junction이 run 자신의 `stdout.txt`·`stderr.txt`를 출력으로 기록하던 것(경고 셋)이 없어졌고, 관리
  디렉터리가 안을 가리키는 링크(`runs → storage/runs`)이면 그 실제 위치 아래도 출력 비교에서 빠집니다(이전에는 출력과 `outside_data`
  경고로 기록했습니다). 관리 디렉터리가 링크이거나 다른 대소문자로 저장돼도(`Runs`) 그 아래의 정체성은 kit의 이름 아래 경로라,
  입력 제외(`runs/<id>/`·`.venv/`·`.lab/`)·차트 정리·모듈 스냅샷의 제외가 실제 위치와 철자에 관계없이 듭니다(이전에도 기록은
  입력한 철자인 `runs/…`였습니다). 사람의 디렉터리로 가는 안쪽 링크(`scripts → src`)는 이전처럼 실제 위치(`src/…`)이고 그 아래는
  출력 비교 대상입니다. 시작 위치를 준 조회는 이전의 `rglob`처럼 안을 가리키는 파일 링크(`latest.parquet → v3.parquet`)를
  데이터셋으로 내며, 그 경로는 대상의 정체성입니다. 시작 위치가 루트나 그 조상으로 풀리면(`data/raw → /`) 아무것도 걷지 않습니다
  (이전 `rglob`·`os.walk`는 파일 시스템 전체를 걸었습니다). 디렉터리 읽기의 500개는 경로의 구성 요소별 코드 포인트 순(보통 디렉터리의
  트리에서)으로 처음 것이고(POSIX에서 이전과 같음; Windows의 이전 `rglob` 순서는 대소문자를 무시했습니다), 조회가 500번째에서
  멈춥니다(이전에는 트리 전체를 모은 뒤 골랐습니다). 최상위의 제외 이름은 파일이어도(워크트리의 `.git` 파일) 출력 비교에서
  빠집니다(이전 `os.walk`는 디렉터리만 이름으로 뺐습니다).
- Windows: `data/raw`·`data/derived` 아래에서 안을 가리키는 junction으로 데이터셋 목록이 내려가지 않습니다(이전 `rglob`은 junction
  아래로 내려가 그 `.parquet`을 데이터셋으로 냈습니다; POSIX의 심볼릭 링크는 이전에도 내려가지 않았습니다). 그 파일이
  `data/raw`·`data/derived`의 다른 곳에 있으면 실제 위치의 경로로 목록에 있고, 그 밖이면 목록에 없습니다.
- 기록하는 모든 경로와 프로젝트 루트(`status`의 `root`, 맥락 블록)·신뢰 목록 항목의 철자가 저장된 이름입니다(macOS의 대소문자·
  NFD; 관리 디렉터리의 이름은 위의 예외). 다른 대소문자로 적은 스크립트 경로는 저장된 경로로 기록되어 차트 정체성이 하나이고, 디렉터리를 다른 대소문자로 적은 절대
  경로의 스크립트를 받으며, 다른 대소문자로 읽은 입력이 producer와 이어지고, 상위 디렉터리를 다른 대소문자로 적어 만든 프로젝트가
  신뢰됩니다. 옛 철자로 적힌 신뢰 목록 항목도 철자를 맞춰 비교합니다. 데이터셋 원본의 `source.path`도 저장된 철자입니다.
- 신뢰 목록이 대상이 있는 심볼릭 링크면 그 대상을 같은 디렉터리에서 원자적으로 교체합니다(이전에는 링크를 보통 파일로 바꿨습니다).
- view 이름은 kit 이름 규칙에 맞는 stem이 먼저 받고, `status`가 대소문자만 다른 데이터셋 이름을 경고합니다(E). 데이터셋 목록은
  `.parquet` 접미사를 대소문자 없이 봅니다(POSIX에서 `X.PARQUET`이 처음 보입니다; Windows의 `rglob`은 원래 그랬습니다). 목록의
  순서는 정체성의 구성 요소별 코드 포인트 순입니다(Windows의 이전 순서는 대소문자를 무시했습니다).
- `analytics_query`가 `Permission Error`로 거절하면 hint가 실제 위치로 판정한다는 것을 덧붙입니다. 판정은 그대로입니다.
- telemetry의 `wrote_managed_path`가 링크를 거친 쓰기(밖을 가리키는 `data/` 아래 등)와 다른 대소문자로 저장된 관리 디렉터리
  (`Runs/…`) 아래의 쓰기에도 붙습니다. 판정은 경로의 글자(루트 아래가 아니면 링크를 푼 실제 경로)로 하고 디렉터리 목록을 읽지
  않습니다(aelix의 이벤트 루프에서 도구 호출마다 돕니다).
- `env.kit_version`과 새 `lab.json`의 `kit_version`이 0.5.0입니다. 경계 이름 `core.PATH_IDENTITY_SINCE = "0.5.0"`은 고정이며, 그보다
  낮은 `env.kit_version`(PEP 440)의 run이 옛 규칙의 경로입니다. kit은 옛 기록을 고쳐 쓰지 않고, 옛 경로를 지금의 이름 공간에
  대응시키는 함수(`Project.legacy_identity`)를 [#12](https://github.com/handochan/aelix-analytics/issues/12)의 읽기 모델에 넘깁니다. #12의 셋째
  PR부터 읽기 모델이 그 함수로 옛 run의 경로를 추론으로 읽습니다(E "옛 kit의 경로"): 링크한 `data/`의 옛 절대 경로 입력은 새 데이터셋
  경로와, macOS에서 다른 철자로 기록된 옛 스크립트 경로의 차트 버전은 새 run의 것과 이어지고, 그 연결마다 추론이라고 표시합니다(그 전에는
  이어지지 않고 나뉘었습니다). 옛 run을 재실행하면 입력 경로 문자열이 달라
  `reproduction.inputs_same`이 거짓일 수 있습니다(판정 `verdict`는 출력·차트 비교라 그대로이고, 옛 기록에 없던 출력이 새로 기록되는
  것은 비교하지 않습니다). 해시 캐시는 철자를 맞춘 경로를 키로 하므로, 다른 철자로 열던 프로젝트에서 한 번 다시 해시합니다(run의
  입력은 판정이 닿은 실제 경로로, `status`는 정체성의 경로로 열므로 밖을 가리키는 링크 아래의 파일은 키가 둘입니다).
- 준비 구간에서 트리 조회를 정적 스캔·선언 입력보다 먼저 합니다(같은 취소 구간, D1 그대로). run이 링크를 만들거나 지우거나 다른
  대상으로 바꾸면 기록 단계에서 입력·출력 비교·`lab.save` 표시를 지금의 이름 공간으로 다시 정해, 바뀌지 않은 파일이 지워지고 새로
  생긴 것으로 보이지 않습니다. 그런 링크 아래의 파일은 G의 규칙으로만 출력입니다: 있던 디렉터리를 링크하고 한 파일을 읽은 run은 그
  파일이 입력이고 출력이 없습니다(이전에도 출력은 없고 입력은 링크를 푼 절대 경로였습니다). 그 run이 새 링크를 거쳐 쓴 파일은
  출력입니다(이전에는 링크 아래를 보지 않아 기록하지 않았습니다).

kit 0.6.0([#13](https://github.com/handochan/aelix-analytics/issues/13)의 첫 PR ⓪, 내부 이름 — [설계](design/RECORD-WRITER-AND-MIGRATION.md#9-미뤄-받은-이름과-pr)
9절)에서 다음이 바뀌었습니다(모든 플랫폼). 기록의 형식·번호·저장 이름(B·C)과 기록하는 값은 그대로이고, 아래의 오류 클래스 이름만 예외입니다.

- kit CLI 결과 JSON의 키 `report` → `workspace`(`import`·`record`·`render`·`run`·`demo`의 Workspace 빌드 결과와 `status`의 `index.html` 경로),
  `run`의 `report_error` → `workspace_error`(D). 값은 그대로이며 경로는 `report/…`입니다. 확장은 새 키를 읽습니다. 그때는 배포본을 게시하지
  않아 옛 키를 읽는 외부 소비자가 없었습니다(ADR-0005 결정 8).
- Workspace의 자원 `assets/report.js`·`assets/report.css` → `assets/workspace.js`·`assets/workspace.css`(내용은 아래 저장 키와 전역 이름만
  다름). 렌더가 페이지를 쓴 뒤 옛 두 파일을 지웁니다(지울 수 없으면 남겨 둡니다. 어느 페이지도 읽지 않습니다). `assets/build.js`는
  `window.__ANALYTICS_BUILD__`와 함께 옛 전역 `window.__LAB_BUILD__`도 같은 값으로 정합니다. 그래서 0.6.0 전 kit이 만든 페이지를 연 채로
  둔 탭도 0.6.0의 렌더 뒤 자동 새로고침이 켜져 있으면 새 페이지로 다시 읽습니다.
- Workspace의 브라우저 저장 키 `lab-live`(localStorage, 자동 새로고침 설정) → `analytics-live`, `lab-scroll:<경로>`(sessionStorage, 다시
  읽기 전의 스크롤 위치) → `analytics-scroll:<경로>`. 새 키가 없으면 옛 키의 값을 한 번 읽어 새 키에 쓰고, 옛 키는 지우지 않습니다(0.6.0 전
  kit의 Workspace가 읽습니다). 스크롤 위치는 쓴 뒤 새 키를 비워 두어(지우지 않아) 옛 키를 다시 읽지 않습니다.
- 공개 계약이 아닌 내부 이름: `core.LabError` → `core.AnalyticsError`(JSON 오류의 형태 `{"ok": false, "error": {code, message, hint?,
  details?}}`와 코드는 그대로), `Project.lab`·`Project.report` → `Project.state_dir`·`Project.workspace_dir`(값 `.lab`·`report` 그대로.
  SDK의 `analytics.project()`가 돌려주는 객체의 속성이지만 문서화한 적은 없습니다. 옛 이름을 쓰던 스크립트와 그 run의 재실행은
  `AttributeError`로 멈춥니다), 모듈 `report.py` → `workspace.py`, 확장의 `schedule_report` → `schedule_workspace_render`, plotly 기본
  템플릿 `plotly_white+lab` → `plotly_white+analytics`(저장하는 그림 JSON에는 템플릿의 내용만 있고 이름이 없어 바이트가 같습니다),
  capture의 표식 `__lab_wrapped__` → `__analytics_wrapped__`. 오류 클래스의 이름을 글로 담는 곳에서는 새 이름이 보입니다: run 기록의
  `finalize_errors`(예: run 안에서 빈 글로 `analytics.record`를 부르면 `note finding: AnalyticsError: note text is empty`, 그 전은
  `LabError`)와 Workspace 빌드 실패의 글(`{error}`·`workspace_error`).
- 새 프로젝트의 `lab.json`의 `kit_version`과 run의 `env.kit_version`이 0.6.0입니다.

kit 0.7.0([#13](https://github.com/handochan/aelix-analytics/issues/13)의 첫 구현 PR ①, 표식 판정과 쓰기 게이트 —
[설계](design/RECORD-WRITER-AND-MIGRATION.md) 3·4.1–4.3·5.1–5.3절)에서 다음이 바뀌었습니다(모든 플랫폼). 이 kit이 쓰는 기록의 형식·번호·저장
이름(B·C)과 기록하는 값은 그대로입니다.

- 프로젝트 찾기의 표식이 `lab.json`에서 `analytics.json`·`lab.json` 둘이 되었고, 가장 가까운 것이 프로젝트입니다(kit CLI, SDK, 런처,
  `bin/analytics`, 확장. B). 그래서 `lab.json` 프로젝트 아래의 `analytics.json` 디렉터리에서 부른 명령은 위쪽 프로젝트에 쓰지 않고 거절됩니다.
- 쓰기의 판정과 거절(B, D). 새 오류 `marker_conflict`·`marker_invalid`. `project_too_new`는 모르는 표식 버전에 더해 이 kit이 읽고 쓰지 않는
  `analytics.project/2`에도 납니다. 그 전에 쓰기를 받던 디렉터리 가운데 지금 거절하는 것은 `lab.json`의 `schema`가 `lab.project/1`이 아닌
  문자열인 것(그 전에는 같은 가족의 높은 버전만 거절)과 `lab.json`을 읽지 못하는 것(`marker_invalid`, 그 전에는 빈 표식으로 읽음)입니다.
- 모르는 표식(`lab.project/2` 등)의 프로젝트를 읽습니다. 그 전에는 `status`·`context`도 `project_too_new`였습니다. 쓰지 않는 프로젝트의 읽기는
  부수 쓰기를 건너뜁니다(B). `status` JSON의 `project.marker`·`format`·`writable`·`write_refusal`과 `writes_skipped`, 글과 맥락 블록의
  `read only:` 줄이 새로 있고, `not_listed`와 그 줄(`not listed: …`), Workspace의 "Not listed" 항목은 없어졌습니다(D).
- `analytics.event/2` 줄이 목록·맥락 블록·Workspace에 보입니다(C1). `read_events`(SDK·도구가 쓰는 내부 함수)는 `/1`·`/2`를 seq 순서로
  돌려줍니다. 그 전에는 `/1`만 줄 순서였습니다(보통의 journal에서는 같은 순서, 손으로 고친 줄·복구한 줄이 있으면 다를 수 있음).
- `analytics.run/2`·`analytics.dataset/1`과 `data/imported/`를 읽습니다(C2·C4). 읽기 규칙의 번호(`relations.READER_FORMAT`)가 2가 되어
  같은 파일의 `source_revision`도 바뀝니다(E).
- 내부: 새 모듈 `writer.py`(계층 `writer`, 수준 1. 아키텍처 §11)가 표식 판정·게이트·`Origin`·`AnalyticsError`·`write_json`·`append_jsonl`·
  `classify_refs`를 담고, `open_text`·`write_text`·`newlines_as_lf`는 `_platform`으로 옮겼습니다. `core`는 모두 같은 이름으로 다시 내보냅니다.
  aelix 프로세스는 `writer.py`도 로드합니다(F). 기록 함수(`core.add_note`·`append_event`·`sync_context`·`init_project`, `data.import_file`,
  `runner.execute`, `demo.populate`)는 `actor=`·`session=` 대신 작성 출처 `origin=`(`core.Origin`)을 받습니다. 기록되는 `actor`·`session`의 값은 그대로입니다.
- 새 프로젝트의 `lab.json`의 `kit_version`과 run의 `env.kit_version`이 0.7.0입니다.

같은 kit 0.7.0에 #13의 둘째 구현 PR(②, 전환 엔진 — [설계](design/RECORD-WRITER-AND-MIGRATION.md) 5.4·6절)이 다음을 더했습니다(번호는 그대로,
설계 10절). 이 kit이 쓰는 기록의 형식·값은 그대로이고, 전환은 명령으로 열지 않았습니다(B "프로젝트 전환").

- 표식 없이 `.analytics/migration/`이나 `.analytics/migration.lock`이 있는 디렉터리는 커밋하지 않은 전환의 목적지(`incomplete`)이고, kit CLI·SDK의
  찾기가 거기서 멈추며 모든 쓰기와 읽기가 새 오류 `migration_incomplete`입니다(B, D). 확장의 작업 디렉터리 찾기도 거기서 멈춥니다. 그 전 0.7.0은 그런 디렉터리를 지나
  위로 올라갔습니다(위에 표식이 없으면 `no_project`).
- 전환으로 만든 프로젝트(표식의 `migration`)의 옛 kit 경로는 그 전환의 매핑을 먼저 거쳐 읽고(E "옛 kit의 경로"), `status` JSON에
  `project.migration`이 있습니다(D). 읽기 규칙의 번호가 3이 되어 같은 파일의 `source_revision`이 바뀝니다(E). 기록 schema에
  `analytics.migration/1`과 표식의 `migration`이 더해졌습니다.
- 포트에 메서드 넷: `FileLocks.try_exclusive`, `AtomicFiles.publish_new`·`flush_handle`·`flush_dir`(POSIX·Windows·시험 adapter, F). init이 빈
  디렉터리로 보는 이름(`.DS_Store`)은 전환과 같은 상수(`core.EMPTY_DIRECTORY_NAMES`)입니다(동작 그대로).

kit 0.8.0([#13](https://github.com/handochan/aelix-analytics/issues/13)의 셋째 구현 PR ③, 새 형식의 writer와 전환 명령 —
[설계](design/RECORD-WRITER-AND-MIGRATION.md) 2·4·6·7절)에서 다음이 바뀌었습니다(모든 플랫폼).

- 쓰는 형식이 새 형식입니다(B, C). 새 프로젝트의 표식은 `analytics.json`(`analytics.project/2`, `project_id`), journal의 새 줄은
  `analytics.event/2`, run 기록은 `analytics.run/2`(Visualization 파일은 `runs/<id>/visualizations/`), 가져오기는 `data/imported/`의
  `analytics.dataset/1`, kit의 상태는 `.analytics/`, Workspace는 `workspace/`, 신뢰 목록은 `analytics-projects.json`(`analytics.trust/1`)이고,
  `via` 값의 접두가 `lab.`에서 `analytics.`가 되었습니다. 새 프로젝트의 `.gitignore` 템플릿도 새 이름입니다. 모든 쓰기 진입점이 공통 writer로 씁니다.
- `lab.json` 프로젝트를 읽기만 합니다. 그 전에는 쓰던 모든 쓰기가 `migration_required`이고, 부수 쓰기를 건너뜁니다. `status`와 맥락 블록이 그
  사실과 전환하는 법을 알리고, 런처·`bin/analytics`의 `open`은 있는 `report/index.html`을 열며 그 페이지가 더는 갱신되지 않는다고 stderr에
  적습니다(없으면 렌더가 `migration_required`). 옛 신뢰 목록 `lab-projects.json`은 고치지 않고 `lab.json` 프로젝트의 활성화에만 읽습니다. 그래서
  그 목록에만 있는 프로젝트를 이 kit으로 계속 쓰려면 전환하고, 목적지는 전환이 새 목록에 더합니다.
- `analytics.json` 프로젝트에 씁니다(0.7.0은 `project_too_new`). 표식의 `min_writer_version`이 이 kit보다 높으면 `writer_too_old`입니다.
- `init`(kit CLI, 런처, 확장)은 다른 프로젝트 안과 커밋하지 않은 전환 목적지 안의 디렉터리를 `destination_invalid(inside_project)`로
  거절하고, 전환(`migrate --to`)의 목적지도 커밋하지 않은 전환 목적지 안이면 같은 거절입니다(B, 2026-10-09 소유자 결정). 그 전에는 위쪽
  프로젝트 안에도 만들었습니다. init과 전환의 빈 디렉터리 판정은 `.DS_Store`와 함께 macOS의 AppleDouble 파일 `._<이름>`(일반 파일만, 같은 이름의
  폴더·링크는 항목)도 남은 항목으로 세지 않습니다. 전환에서는 복사가 원본의 항목을 놓을 경로의 AppleDouble 파일만 예외로 `not_empty`입니다(B).
- 전환은 AppleDouble 파일 `._<이름>`(일반 파일만)을 운영체제 메타 파일로 다룹니다(B, 2026-10-09 소유자 결정과 보정, ADR-0005 결정 5의 개정):
  원본의 것은 복사하지 않고 `excluded`(`os_metadata`)에 적으며 전후 비교에서 빼고, 목적지의 것은 무시합니다. 그런 이름의 폴더·링크는 보통
  항목입니다. 2단계에서 첫 줄이 끊긴 전환 디렉터리 옆의 AppleDouble(`._progress.jsonl`)은 내용으로 보지 않아 그 디렉터리를 지우고 새로
  시작하며, 지우지 못하면 `destination_write_failed`로 알립니다(B). 0.7.0의 엔진은 AppleDouble을 복사했고, macOS에서 FAT·exFAT 목적지로의
  전환은 1단계 `not_empty`로 멈췄습니다.
- 기록: 입력의 `gap`은 `bad_kind`(`workflow_feedback`으로)이고, kit CLI `record`의 모르는 kind는 사용법 오류 2가 아니라 `bad_kind`와 1입니다(D).
  본문은 자르지 않고 32 KiB를 넘거나 줄(LF 포함)이 50 KiB 미만이 아니면 `text_too_long`입니다(그 전에는 모든 진입점이 4,000자 뒤를 버렸고 kit
  CLI·SDK는 알리지 않았습니다, C1). kit이 만드는 본문(가져오기·run 완료·프로젝트 생성)은 다른 곳에 통째로 남는 설명·제목을 4,000자까지
  인용합니다(C1). 거절된 기록은 kit CLI `record`·`analytics_record`의 맥락 동기화도 하지 않습니다.
  참조는 쓰는 때 결박한 참조 목록이고, 이벤트당 24개의 상한과 해석하지 못한 이름의 `other[]`는 없습니다(C1).
- 응답: kit CLI `record`가 쓴 줄과 `request_id`·`bindings`·`targets`를, `run`·`import`·`init`·`render`·`demo`·`migrate`와 `analytics_init`의
  `details`가 `request_id`를 돌려줍니다(D). `migrate`의 응답에는 작성 주체도 있습니다(B, OQ14). 확장의 `analytics_record`와
  `/analytics record`의 답 글은 쓴 id·kind와 결박·상태 변화를 적고, `details`에 같은 값이 있습니다.
- 작성 출처: 기록에 `actor_basis`·`means`가 있습니다. kit CLI가 `AELIX_ANALYTICS_MEANS`를 읽고(잘못된 값은 `bad_means`), 런처·`bin/analytics`는
  `AELIX_ANALYTICS_ACTOR=human`을 채워 넘기지 않으며(사람이 부른 기록은 `human`·`inferred`), run 밖 SDK의 작성 주체가 `script`에서
  `human`(`inferred`)이나 선언한 값이 되었습니다(C1). 확장은 kit 자식에 실행 수단을 넘깁니다(A).
- 확장이 aelix 프로세스의 환경에 `AELIX_ANALYTICS_ACTOR=agent`와 세션을 넣고, 사람의 `!` 명령 가운데 aelix가 그 줄을 돌릴 셸(POSIX 셸이나
  PowerShell)로 읽어 줄 전체가 kit 명령 하나인 것에는 `user_bash` 처리기로 `human`을 넣은 aelix의 로컬 셸을 돌려줍니다(A "aelix 안의 작성
  주체"). 다른 명령과 합친 줄, 판정이 열어 두는 줄(`$` 등), 그 밖의 셸의 줄은 건드리지 않고 그 안의 kit 기록은 `agent`입니다. 그 전에는 aelix 에이전트가 bash 도구로 부른 CLI도 `human`이었고,
  aelix의 다른 자식은 이 변수들을 받지 않았습니다.
- 확장의 명시한 프로젝트가 표식 없는 전환 목적지이면 `migration_incomplete`입니다(A, B).
- 전환 명령 `analytics migrate --to DIR [--dry-run]`(kit의 `migrate`)이 생겼습니다(B "프로젝트 전환", D). 런처·`bin/analytics`는 그것을 프로젝트의
  환경 없이 부르고 커밋 뒤 목적지의 환경을 `uv sync --locked`로 준비합니다. 두 런처의 프로젝트 찾기는 표식 없는 전환 목적지에서 멈추고 그
  자리의 모든 명령을 환경 없이 kit에 넘깁니다(그 전에는 지나 위로 올라갔고, 그 디렉터리를 kit에 넘긴 경우 uv가 `.venv/`를 만들었습니다, B).
- 링크가 없는 목적지에서 전환은 표식을 제자리에 쓰지 않고 포트의 새 메서드 `AtomicFiles.rename_new`로 게시하며, 그것도 없는 목적지는 복사 전에
  `destination_invalid(no_exclusive_rename)`입니다(B, G). 그 전의 엔진은 표식도 직접 썼습니다.
- 맥락 동기화는 버전을 `.analytics/context/`에 쓰고 직전 버전을 `.analytics/context/`와 `.lab/context/`에서 찾으며, `context` 이벤트가 버전을
  sha256으로 가리킵니다(C5).
- 관리 디렉터리가 표식의 배치마다입니다(B, E): `analytics.json` 프로젝트의 `.lab/`·`report/`는 사람의 디렉터리라 run이 거기 쓴 파일은 출력이고
  그 아래의 스크립트도 실행합니다.
- 공개 계약이 아닌 내부 이름: `core.add_note`·`append_event`·`NOTE_KINDS`·`MAX_EVENT_TEXT`·`MAX_EVENT_REFS`·`resolve_ref_aliases`·
  `project_lock`·`journal_lock`·`MANAGED_DIRS`·`IGNORED_DIRS`가 없어지고 기록은 `core.record`·`writer.Writer`로 씁니다. `Project`의 경로는
  표식의 배치(`Project.layout`)를 따르고 `Project.raw`는 `Project.imported`가 되었습니다(SDK의 `analytics.project()`가 돌려주는 객체의 속성이지만
  문서화한 적은 없습니다). 저장소 도구: `tools/eval_fixtures.py`의 `--format v1`은 `--kit-root`로 준 kit 0.8.0 전의 kit(시험과 CI는 `V1_KIT_COMMIT`)으로만 만들고
  manifest에 그 커밋을 적으며, `tools/model_eval.py`는 v1 fixture의 사본을 전환해 씁니다. CI의 플랫폼 job은 그 커밋을 위해 전체 이력을 가져옵니다.
- 새 프로젝트의 `analytics.json`의 `kit_version`·`min_writer_version`과 run의 `env.kit_version`이 0.8.0입니다.

## G. 약속하지 않는 것

- 격리·샌드박스·승인. `analytics_run` 스크립트는 사용자가 읽을 수 있는 모든 파일에 닿습니다(`analytics_query`만 `data/`로 묶여 있습니다).
  도구 승인은 aelix의 것입니다: aelix 0.1.1은 자기가 만들지 않은 도구를 모두 변경하는 도구로 보아, 대화형 화면에서는 `yolo` 모드가 아니면 확장의
  여섯 도구(읽기만 하는 `analytics_status`·`analytics_query`도)마다 실행 전에 묻고, `plan` 모드에서는 막고, 헤드리스 실행(`-p`, json,
  rpc)에서는 묻지 않습니다(`builtin/permission.py`, `tools/provenance.py`. 확장이 스스로 읽기 전용이라 표시할 길은 없음). 코드에서
  읽은 것이고 대화형 세션으로는 실행하지 않았습니다. 0.1.0b2는 확장 도구를 묻지 않았습니다.
- 계보의 완전성. 입력 감지는 최선 노력입니다(pyarrow 직접 읽기처럼 훅이 없는 경로는 놓칩니다). 감지하지 못한 입력은 경고할 수도 없습니다.
  감지한 뒤 상한으로 생략한 경우는 다릅니다([#46](https://github.com/handochan/aelix-analytics/issues/46)): 실행 중 읽기 한 번의 glob·디렉터리는
  파일 후보 500개, 정적 스캔은 경로 글자 하나당 200개까지 해시하고 기록합니다. 정적 glob 결과·경로 글자는 정렬하고 디렉터리는 namespace walk의
  이름 순서를 따릅니다. 디렉터리는 생략 수를 세기 위해 나머지 이름도 열거하지만 내용은 열지 않습니다. 기존 run `warnings`의 앞부분에
  감지 방식·상한·그 감지 패스가 생략한 파일 후보 수를 남기고 실행 응답과 run 화면에 보입니다. 다른 감지 패스가 같은 파일을 기록할 수 있어
  생략 수는 전체 run에서 빠진 고유 파일 수가 아닙니다. 신선도(stale)와 계보(producer·`used_by`)는 기록된 입력만 판정하며, 경고가 없는 것을
  완전한 계보로 보지 않습니다. 행 단위 계보와 선택(마킹) 기반 후속 분석은 없습니다.
- 다수 입력 run의 지표 관측. writer는 `metric_observation`마다 해당 run의 기록 입력 전체를 typed ref로 펼칩니다. 본문이 짧아도 경로·해시·참조
  때문에 journal 한 줄이 50 KiB 이상이면 기존 `text_too_long`으로 거절하고 입력이나 참조를 자르지 않습니다(C1). 입력 수의 고정 임계값은 없고
  경로 길이 등에 따라 다릅니다. run 밖 호출은 아무것도 덧붙이지 않으며, run 안의 pending 관측은 최종 입력이 늘어 최종 쓰기가 거절될 수 있고
  그 경우 `finalize_errors`와 불완전한 기록 상태로 보입니다. run의 입력 목록·실행 결과는 보존됩니다. 짧은 본문만으로 이 제한을 해결할 수는
  없습니다. 간접 입력 참조나 관측 분할의 의미를 바꾸는 일은 [별도 계약 결정 #114](https://github.com/handochan/aelix-analytics/issues/114)이며 현재 writer는 기존 명시적 거절을 유지합니다.
- 관계의 읽기(#12).
  - 앞 참조. writer(kit 0.8.0 전의 `/1` writer와 kit 0.8.0의 공통 writer)는 참조한 `e<seq>`·run id의 대상이 있는지 확인하지 않아(공통 writer는 `version_binding: author`로 씀), 아직 없는 id나 오타 id를 적을 수 있습니다. reader는 대상 seq ≥ 참조한 기록의 seq인 이벤트 계열 참조를 `missing`(`record_absent`)·`confirmed=false`로 읽습니다(E). ADR-0006 4절 2단계의 읽기이고 ADR 본문은 고치지 않았습니다. 그래서 그런 참조가 나중에 생긴 다른 기록과 확정 연결이 되지는 않지만, 쓰기는 받습니다.
  - `lab.event/1` 기록의 핵심 정보·열린 항목 선택은 C1의 규칙(`refs.resolves`가 가리키는 id) 그대로이며 ADR-0006 6절의 상태 재생과 다를 수 있습니다(`analytics.event/2` 기록은 kit 0.7.0부터 상태 재생도 봅니다, C1). 여러 줄의 id를 닫는 `resolves`는 재생에서는 아무것도 닫지 않지만(`ambiguous`), 목록에서는 그 id의 줄을 모두 닫힌 것으로 셉니다. `resolves`의 확인(kit 0.8.0 전의 `add_note`와 공통 writer)은 journal만 읽고 그 id의 읽히는 기록이 있으면 통과합니다. 공통 writer는 그 id가 여러 줄이면 응답 `targets`에 `reason: target_ambiguous`를 적습니다. 상태 재생을 화면에 쓰는 일은 #16입니다. 여러 줄의 id는 #49 수정 전의 kit이 끊긴 줄 뒤에 쓴 journal이나 손으로 고친 journal에 있습니다. 지금 writer는 이미 읽히는 줄의 seq나 id를 다시 주지 않습니다(C1).
  - 다른 OS가 기록한 절대 경로는 이 기계에서 파일이 없어 `missing`/`file_absent`로, 그 입력의 생산자는 이 기계의 기록과 경로가 맞지 않아 `none`으로 보입니다(Freshness의 전과 같습니다). 옛 kit 경로의 추론(E)은 이 기계의 지금 루트·링크 대상 아래 경로와 파일 시스템이 같은 항목으로 여는 철자만 대응시킵니다. 그래서 다른 OS·옮긴 프로젝트의 절대 경로, 대소문자·정규화를 구별하는 파일 시스템에서 다른 철자로 기록된 상대 경로는 대응하지 않습니다(글자를 접어 맞추지 않습니다).
  - 옛 kit 경로의 추론은 오늘의 링크·이름으로 판정합니다. 그 run 뒤에 링크를 바꿨거나 파일을 옮겼으면 다른 파일로 대응할 수 있어 확정 연결로 세지 않습니다. 표시는 그 판정 자리마다입니다: stale을 따라가는 길의 중간(후보의 후보)에서 쓴 추론은 그 차트에 표시하지 않고, 직접 입력의 후보만 표시합니다. 맥락 블록(journal만 읽음)은 경로를 읽지 않습니다. kit 버전이 없는 이벤트의 `refs.charts` 글자는 어떤 옛 run이 그 키를 기록했을 때만 그 대응을 따르고, `refs.data`는 대응하지 않습니다. 대응이 지금 있는 항목인지는 읽는 프로세스가 열 수 있는 경로로 봅니다(Windows에서 LongPathsEnabled가 0이면 260자를 넘는 경로는 없는 것으로 보아 대응하지 않을 수 있습니다).
  - 비용(측정은 이 PR의 기록). 맥락 블록은 프롬프트마다 journal만 읽어 줄마다 기록을 판정하므로 줄 수에 비례하고, `analytics_status`는 run.json을 한 번, 기준 파일들을 두 번 stat합니다. Workspace는 타임라인의 모든 참조를 판정합니다. 이벤트를 쓸 때도 잠금 안에서 journal 전체를 읽어 seq를 정하므로 쓰기 한 번이 줄 수에 비례합니다(#49의 PR이 macOS arm64에서 잰 값: 10,000줄·2.6 MB journal에 쓰기 한 번 약 30 ms. 그 전에는 끝 64 KiB만 읽어 0.2 ms 미만). kit 0.8.0의 공통 writer는 기록 하나에 journal 전체를 두 번 파싱합니다: 잠금 밖(결박과 줄 크기)과 잠금 안(재판정과 상태 재생). 다른 기록의 상태를 바꾸는 참조(`resolves`·`supersedes`)가 있으면 덧붙인 뒤 한 번 더 파싱합니다(응답의 `targets`). 이름으로 준 참조가 있으면 읽기 모델도 읽고, kit CLI `record`·`analytics_record`는 맥락 동기화 전에 잠금 밖 판정을 한 번 더 합니다(C1). #13의 셋째 PR이 macOS arm64에서 잰 값(10,000줄 journal, 20회의 p50, [측정 기록](verification/2026-10-09-issue-13-writer.md)의 `writer_latency`, 리뷰 수정 뒤): 보통 기록 69 ms(그 전 kit의 `/1` writer 33 ms), 참조 넷을 결박하는 기록 124 ms(32 ms), 질문을 닫는 기록 129 ms(65 ms), `record_update` 91 ms. 영속 인덱스는 없습니다(#15).
- channel 페이지의 도착 확인(#21, kit 0.31.0). 최신 버전의 entry가 직접 불러오는 스타일시트·이미지 파일이 이 기기에서 열리는지만 봅니다. 그 파일의
  내용이 다 왔는지, entry(`index.html`) 자체나 그 밖의 파일(스크립트, 다른 페이지)이 왔는지는 보지 않습니다. 그래서 동기화 프로그램이 그 파일들을 먼저
  가져왔으면 아직 다 오지 않은 버전으로 옮길 수 있습니다. 그때 entry가 없으면 브라우저가 파일을 찾지 못했다고 보이고, entry는 있지만 스타일시트나
  `assets/publication.js`가 없으면 그 버전의 페이지가 자기 안내("This page could not load its files")를 보입니다. 15초 안에 답이 없는
  파일은 오지 않은 것으로 봅니다. 버전 전체를 독자 기기에서 대조하는 수단은 #48입니다.
- 게시 대상의 파일 시스템(#21, kit 0.29.0의 측정). macOS 26.6.2의 exFAT 디스크 이미지에서 잠금은 잡혔습니다. 이름을 바꾸지 않는 rename(`renamex_np`)은
  빈 이름에 ENOTSUP이라 디렉터리 확정(`rename_dir_new`)은 `rename(2)`로 옮겼고, 내용이 있는 디렉터리·파일 위로는 거절하며 양쪽을 보존했습니다. 링크도
  없어 대상 표식을 만들 수 없었습니다(`no_exclusive_rename`). 그래서 이런 볼륨에는 새 게시 대상을 만들 수 없습니다. 바이트만 쓴 사본에도 macOS가
  AppleDouble 파일(`._*`)을 만들었습니다. kit 0.31.0의 CI(#21 PR-3)는 Windows Server 2025의 루프백 SMB 공유(`\\localhost\<이름>`)에 두 build를
  게시했습니다. 잠금이 잡혔고 버전은 `rename_new`로 확정됐으며, 다시 읽은 버전이 대조를 통과했습니다. 다른 기기의 SMB·NFS 마운트와 네트워크 너머의
  잠금은 재지 않았습니다.
- 다른 계정의 열람(#21, kit 0.31.0의 CI 측정). CI는 세 OS에서 두 번째 OS 계정(Linux `useradd`, macOS `sysadminctl`, Windows `net user`)을 만들고,
  모든 계정이 열 수 있는 폴더에 게시한 버전을 그 계정으로 읽었습니다(`latest.json`, channel 페이지, manifest의 모든 파일을 해시로). 게시한 계정만
  여는 폴더(POSIX `0700`, Windows는 사용자 임시 폴더)에서는 거절됐고, POSIX에서는 게시가 `others_cannot_read`를 경고했습니다. Windows에서는
  ACL을 읽지 않으므로 경고하지 않습니다. Windows의 두 번째 계정은 그 계정의 로그온 토큰으로 읽었고, 루프백 SMB 공유로도 읽었습니다. 이것은
  같은 기기의 다른 계정이 파일을 읽는지입니다. 다른 기기의 독자가 브라우저로 여는 것은 #24에서 소유자가 확인합니다.
- 무결성. 해시 체인·서명이 없고 불변성은 규약입니다.
- 표식 판정의 틈. 판정은 잠금 없이 두 표식을 읽습니다. 판정과 첫 부수 효과 사이에 다른 프로세스가 표식을 바꾸는 틈은 남습니다. journal 쓰기는
  잠금 안에서 다시 판정해 그 틈을 줄이지만, run이 시작한 뒤의 코드 스냅샷·스크립트가 직접 쓰는 파일은 run이 시작할 때의 판정을 따릅니다(run
  잠금을 잡은 뒤의 판정, SDK 쓰기는 호출마다 판정, D). run 기록(`run.json`)은 kit 0.8.0부터 쓸 때마다 표식의 형식을 다시 보지만 잠금 없이 봅니다. 계속 읽지 못하는 표식(권한이 막은 파일, 고리를 이루는 링크)은
  판정마다 교체의 재시도 예산(약 2초)을 다 쓰고 `invalid`가 됩니다(판정 한 번의 측정은 [#13 표식 게이트 기록](verification/2026-10-08-issue-13-gate.md)).
  aelix 확장의 `tool_execution_end` hook은 프로젝트 찾기와 telemetry의 부수 쓰기에서 그 판정을 동기로 두 번 하므로, 그런 프로젝트에서는 도구
  호출마다 약 4초를 기다립니다(판정 수에서 낸 값이고, aelix 세션에서 재지 않았습니다).
- 사람의 파일인 `analytics.json`. 가장 가까운 표식이 프로젝트라([설계](design/RECORD-WRITER-AND-MIGRATION.md) D13·4.3절), 프로젝트 안의 하위
  디렉터리에 표식이 아닌 `analytics.json`(예: `data/exports/analytics.json`의 `{"pageviews": 10}`)이 있으면 그 디렉터리에서 부른 명령은 위쪽
  프로젝트가 아니라 그 디렉터리를 판정합니다: 쓰기는 `marker_invalid`로 거절되고(kit 0.7.0 전에는 위쪽 프로젝트에 썼습니다), `status`는 그
  디렉터리를 빈 프로젝트로 읽습니다. JSON이 아니거나 객체가 아니거나 `schema` 문자열이 없는 `analytics.json`의 hint는 그것이 사람의 파일일 수 있다는
  것과, 위쪽 프로젝트의 루트를 이름으로 고르는 법이나 파일 이름을 바꾸는 것을 알립니다. 루트는 진입점마다 그 진입점의 방법으로 고릅니다:
  `analytics`·`bin/analytics`·SDK·aelix는 `AELIX_ANALYTICS_PROJECT=ROOT`, aelix는 `/analytics use ROOT`나 `--analytics-project ROOT`도,
  `python -m aelix_analytics`는 `--project ROOT`입니다(`analytics --project ROOT …`는 usage와 2).
- 전환 엔진과 명령의 한계(엔진은 #13의 둘째 PR, 명령은 kit 0.8.0의 셋째 PR. 실행하지 않은 조합은 [엔진의 측정 기록](verification/2026-10-08-issue-13-migration.md)과 [명령의 측정 기록](verification/2026-10-09-issue-13-writer.md)의 `not_run`).
  - 중단 뒤의 보장은 프로세스가 강제로 끝나는 경우(`os._exit`, SIGKILL)에 대한 것입니다. 표식 전의 내구 쓰기(`flush_handle`·`flush_dir`)는 전원
    손실 뒤에도 사본이 디스크에 있게 하려는 목표이고 시험하지 않았습니다. Windows는 디렉터리를 flush하지 않고(방법을 확인하지 않음), 이름 바꾸기와
    링크는 write-through가 아니어서 표식 직후 전원이 끊기면 표식이 없을 수 있습니다(같은 호출이 이어 씀).
  - 링크를 지원하지 않는 목적지 파일 시스템(FAT·exFAT)에서 사본은 직접 쓰기입니다(D19). 그 쓰기에서 파일을 만든 직후 정체성을 적기 전에
    끊기면 이 전환의 것인지 알 수 없어 `destination_mismatch(occupied)`로 거절합니다(사람이 확인해 지움). 표식은 kit 0.8.0부터 직접 쓰지 않고
    `rename_new`로 게시하므로 반쯤 쓴 `analytics.json`이 남지 않습니다(B). macOS 26.6.2의 디스크 이미지(fskit)에서 잰 것: MS-DOS(FAT32)와 exFAT
    모두 링크가 `ENOTSUP`이었고, `renamex_np(RENAME_EXCL)`는 이미 있는 이름에 `EEXIST`(두 파일 그대로)였으며, 없는 이름은 FAT32에서 rename했고
    exFAT에서 `ENOTSUP`였습니다(그래서 exFAT 목적지는 `no_exclusive_rename`). 그런 볼륨에서 macOS는 확장 속성(이 세션이 만든 모든 파일에 붙은
    `com.apple.provenance`)을 가진 파일·디렉터리마다 AppleDouble 파일 `._<이름>`을 옆에 만듭니다(일반 파일). 전환은 그것을 운영체제 메타
    파일로 보므로(B, 2026-10-09 소유자 결정과 보정) FAT32 목적지는 `rename_new`로 커밋하고 다시 부르면 `already_migrated`(다른 사본 없음)이며,
    커밋한 목적지에서 `status`·`record`·`run`이 됩니다. exFAT 목적지는 복사 전에 `no_exclusive_rename`입니다. 두 볼륨 모두 첫 ledger 줄이 끊긴
    전환 디렉터리에 macOS가 `._progress.jsonl`을 썼고, 다시 부른 전환은 그 디렉터리를 지우고 새로 시작했습니다(FAT32 커밋, exFAT
    `no_exclusive_rename`). 같은 볼륨에서 일반 파일 `._x`만 있는 폴더에는 init이 프로젝트를 만들었고, 폴더 `._d`가 있는 폴더는 init과 전환이
    거절했습니다. 잠금 뒤의 재판정이 다른 이유로 거절하면 hint는 "nothing was written" 대신 복사한 것이
    없다는 것과 이 시도가 남긴 것(목적지·`.analytics/`·잠금 파일 가운데 이 호출이 만든 것)과 그것을 지우거나 원인을 없앤 뒤 다시 부르라고
    적습니다([측정 기록](verification/2026-10-09-issue-13-writer.md)의 `foreign_fs`). Linux·Windows의 FAT·exFAT과 실제 이동식 매체는 실행하지 않았습니다.
  - 임시 파일이 이 전환의 것인지는 ledger로 정합니다(임시 파일마다 정체성을 적는 줄은 없음). 그래서 S6의 짧은 창이 둘 남습니다: `begin` 줄
    뒤 임시 파일을 만들기 전에 프로세스가 끝났는데 그 사이 다른 프로세스가 정확히 그 이름을 만든 경우, 그리고 이 전환의 `O_EXCL`이 그 이름에서
    남의 파일을 만나 거절한 뒤 그 사실을 적는 `failed` 줄을 쓰기 전에 프로세스가 끝났거나 그 줄을 쓰지 못한 경우입니다. 둘 다 다음 호출이
    그 파일을 이 전환의 임시 파일로 보고 지웁니다. 다른 쓰기가 이 전환이 새로 고른 임시 이름(`.mig-<해시 8자>-<n>.part` 등)에 그 틈에 만들어야
    생깁니다.
  - 내용 없는 전환 디렉터리(B)를 지우는 macOS의 `rmdir`은 그 안의 `._` 이름의 일반 파일과 링크를 함께 지웁니다(APFS에서 확인, 폴더 `._d`나
    다른 항목이 있으면 `ENOTEMPTY`). 판정은 링크 `._x`를 내용으로 보아 그런 디렉터리를 지우지 않으므로, 지워지는 링크는 잠금 뒤의 판정과
    `rmdir` 사이에 다른 프로세스가 그 디렉터리에 만든 것뿐입니다.
  - POSIX `flock`은 네트워크 파일 시스템의 클라이언트 사이에서 보장되지 않습니다(지원 범위 밖). Windows는 강제로 끝난 프로세스의 잠금을
    프로세스가 끝난 뒤에 늦게 풀 수 있어, 그 사이에는 `source_busy`·`destination_busy`가 납니다. 다시 부르면 됩니다(CI의 Windows 레그에서
    kill한 run의 잠금으로 관찰, 실행 37795999482 시도 2).
  - 목적지가 이름의 대소문자·정규화를 접는지는 전환 디렉터리에 만든 시험 파일 하나로 정하고, 그 아래 디렉터리도 같다고 봅니다(Windows의
    디렉터리별 대소문자 구별이 새 하위 디렉터리에 이어지는지는 확인하지 않음).
  - 런처·`bin/analytics`는 `.analytics/`의 검색 권한이 없는 디렉터리를 kit처럼 전환 목적지로 보지만, 권한이 없어 볼 수 없는 다른 경우(그
    디렉터리 자체를 읽을 수 없음 등)까지 kit과 같은지는 확인하지 않았습니다.
  - Windows에서 다른 프로그램이 공유 없이 연 원본 파일은 열 때의 Windows 오류(WinError 32)로 `source_unreadable(in_use)`입니다. 읽는 중에
    다른 프로그램이 잠근 바이트 범위(WinError 33)를 만나면 C 런타임의 읽기가 Windows 오류를 넘기지 않아 `permission`으로 보입니다(코드에서
    읽음, 실행하지 않음).
  - 사본의 권한 비트와 수정 시각은 운영체제가 허락하는 만큼 옮기고(목적지 루트와 `.analytics/`에는 옮기지 않음), 확장 속성·ACL은 옮기지 않습니다.
    원본 재확인 뒤 끊긴 전환을 이으며 사본의 폴더에 남은 이 전환의 임시 파일을 지우면 그 폴더의 수정 시각이 바뀌고, 읽기 전용 폴더는 지우는
    동안 잠시 쓰기 가능으로 했다 되돌리므로 그 사이에 프로세스가 끝나면 쓰기 가능으로 남습니다. 그 뒤의 이어 쓰기는 원본을 읽지 않아 폴더의 권한과
    시각을 다시 옮기지 않습니다(바이트는 그대로).
- 원자성·복구·멱등성. 한 프로젝트의 run은 직렬화되지만, 강제 종료된 run은 `incomplete`로 남고 되돌리지 않습니다.
  프로젝트 밖에서 같은 파일을 건드리는 다른 프로세스는 막지 않습니다.
- 결정성과 다른 환경 재현. 재실행은 같은 환경을 가정하고 환경 지문을 비교하지 않습니다.
- Workspace의 반출 정책·가림. Workspace에는 데이터 미리보기와 로그가 그대로 들어갑니다. 공유본(D2 미리보기, D3 저장 build)은 별도 허용 범위·검사를
  적용합니다. 바꿔 말한 내용·사용자 글의 임의 base64·픽셀 속 글자·선택한 코드의 API키 같은 비밀은
  탐지하지 않으며, 모르는 기기의 경로는 일반 패턴 경고까지만 할 수 있습니다. 실제 다른 독자의 기기에서의 수용은 미실행입니다(CI의 브라우저 검사는 D5).
- 규모 한도. 명시적 상한이 없고 큰 데이터에서는 느려집니다.
- 스크립트가 가로챈 중단과 한 번만 중단하는 규칙의 비용(모든 플랫폼). 취소와 제한 시간은 kit의 처리기를 거쳐서만
  스크립트에 닿습니다(D1).
  - SIGINT를 무시하거나 예외를 올리지 않는 자기 처리기를 설치한 스크립트는 취소로 멈추지 않습니다. 확장이 기다리는
    10초 안에 끝나면 자기 결과(`ok`·`error`)가 남고, 넘기면 강제로 끝나 `incomplete`로 남습니다. POSIX에서 SIGINT를 기본
    동작으로 되돌린 스크립트는 요청 자체로 끝나 `running`으로 남고 `incomplete`로 보입니다(이전 구현과 같습니다).
    Windows에서는 SIGINT를 무시하거나 기본 동작으로 둔 스크립트에 묻지 않습니다 — 기본 동작이면 묻는 것이 프로세스를 끝냅니다.
  - 제한 시간의 시그널(POSIX SIGALRM, Windows SIGINT)을 가로챈 스크립트는 멈추지 않을 수 있습니다. 기록은 `timeout`입니다.
  - 구간마다 한 번만 중단하므로 `BaseException`을 잡는 스크립트나, 중단을 보통 오류로 바꿔 잡는 라이브러리를 부른
    스크립트는 다시 중단되지 않습니다. 시그널이 finalizer 안에서 처리되어도 그 한 번이 거기서 쓰입니다: Python의
    `__del__`이나 weakref 콜백 안이면 CPython이 예외를 보고하고 버리고, 닫지 않은 gzip writer나 쓰는 중인 zip 멤버처럼 I/O 객체 자신의
    finalizer 안이면 개발 모드가 아닌 한 보고 없이 버립니다. 이미 중단을 삼킨 스크립트는 터미널에서
    SIGKILL(`kill -9`)이나 Ctrl+\(SIGQUIT)로 끝낼 수 있으며, 기록은 `running`으로 남아 `incomplete`로 보입니다.
  - 시그널을 확인하지 않고 도는 C 확장 호출은 반환할 때까지 멈추지 않습니다.
  - 남은 창: 스크립트가 남긴, 예외를 올리는 처리기가 kit 처리기의 첫 명령에서 먼저 돌면 kit 처리기는 한 문장도 실행하지
    못합니다. 취소는 그 예외의 traceback에서 찾아 셉니다. 구간이 올린 예외와 구간을 떠나는 중에 처리기들이 올린 예외
    모두, 그리고 거기서 `__context__`·`__cause__`·예외 그룹의 구성원(뒤의 구성원부터)으로 이어지는 예외를 봅니다. 구간이
    올린 예외에서 64개까지, 처리기들이 올린 예외 하나하나에서 또 64개까지 봅니다. 그래서 스크립트가 그 예외를 잡고
    계속 돌거나, `except` 밖에서 새 예외를 올리거나, 그 가운데 하나에서 그보다 많은 예외 뒤에 두면(긴 연결, 큰 예외
    그룹의 앞쪽 구성원) 빠집니다. Windows에서는 그 구간의 타이머가 제한 시간의 SIGINT를 낸
    뒤에 이렇게 끊긴 취소를 세지 않습니다. 그 run은 어차피 `timeout`입니다.
    kit의 타이머가 낸 제한 시간은 구간이 끝날 때 시각으로 셉니다. kit의 타이머가 아닌 SIGALRM이 그 지점에서 끊기면
    세지 않습니다. 그런 처리기로 16개가 넘는 시그널이 연달아 오면 kit의 처리기를 되돌리지 못하고 run 기록을 잃을 수 있습니다.
- 한 프로세스에서 run을 여러 번 하는 호스트(시험, SDK 사용)에서 스크립트가 남긴 스레드의 출력. 마지막 run의 스트림만
  붙잡아 두므로, 더 오래된 run의 스트림으로 쓴 글은 마지막으로 비운 뒤에 그 스트림이 수거되면 잃을 수 있습니다.
  CLI는 run이 하나이므로 해당하지 않습니다. 같은 프로세스에서 CLI를 여러 번 부르는 호스트에서는, 앞선 run이 남긴
  스레드가 그 run의 stdout 버퍼로 쓰므로 뒤의 run의 결과 줄 가운데에 끼어들 수 있습니다. 그런 호스트에서 Windows의
  제한 시간이 있는 구간이 타이머 스레드를 시작하는 바로 그 순간에 취소가 처리되면(CPython 3.14, 또는 profile·trace
  함수가 설치된 경우) CPython의 스레드 시작 잠금이 잡힌 채 남을 수 있고, 그 뒤로 그 프로세스에서 시작한 스레드는
  돌지 않습니다. 뒤의 run의 제한 시간도 그렇고, 그 뒤에 데몬이 아닌 스레드를 시작한 호스트는 끝나지 못합니다
  (Windows의 타이머를 macOS·Linux에서 흉내 내어 재현했고, Windows 자체에서는 실행하지 않았습니다).
- 스크립트가 직접 만들어 비우지 않은 출력 스트림(자기 stdout 버퍼를 감싼 래퍼 등)의 글은 그 스트림이 비워지거나
  수거될 때 쓰이며, 그때가 run 뒤이면 run의 로그가 아니라 CLI의 stdout으로 갑니다(이전 구현과 같습니다).
- UTF-8로 쓸 수 없는 이름. POSIX는 UTF-8이 아닌 바이트를 짝 없는 surrogate로 넘깁니다. run이 읽거나 쓰는 그런 이름의
  파일(예: Windows에서 만든 압축 파일을 푼 Linux의 데이터 파일), run 동안 다른 프로세스가 프로젝트 안에 만들거나 지운
  그런 이름의 파일, 그런 경로에 있는 인터프리터는 run의 마지막 기록을 쓰지 못하게 해 run이 `running`으로 남아
  `incomplete`로 보이고, 그런 `AELIX_ANALYTICS_SESSION`은 CONTEXT.md가 바뀐 뒤의 맥락 동기화에서 JSON 줄 없이 traceback으로
  끝납니다(이전 구현과 같습니다). 정적 입력 스캔은 짐작일 뿐이므로 그런 이름을 입력으로 넣지 않습니다(F1). 그런 이름을
  기록에 어떻게 담을지(이스케이프, 치환, 거절)는 정하지 않았습니다. Windows(NTFS)도 짝 없는 surrogate가 든 이름을 짝 없는
  UTF-16 단위로 담고 같은 str로 돌려주므로 같은 경우가 생깁니다: 정적 입력 스캔이 그런 이름을 빼고 run을 `ok`로 기록하는
  것을 Windows에서도 확인했습니다(측정). run이 그런 이름의 파일을 읽거나 쓰는 경우는 Windows에서 실행하지 않았습니다.
- 경로 정체성의 한계(E, ADR-0006 9절, [측정 기록](verification/2026-10-06-issue-36-path-identity.md)).
  - 링크 대상의 절대 경로로 직접 읽었거나 링크 뒤의 `..`로 경계를 벗어나 읽은 파일은 프로젝트 밖 경로입니다. 링크 뒤의 `..`를
    글자로 접지 않는 것은 POSIX의 의미이고, Windows는 Win32가 여는 대로 글자로 접은 경로로 판정합니다(시험이 둘을 나눠 고정).
  - 같은 대상에 닿는 경계가 여럿이면 코드 포인트 순으로 가장 앞인 경계의 경로입니다. 그래서 경로가 더 앞인 다른 링크(`aaa/`)가
    `data/raw/`와 같은 디렉터리를 가리키면 그 파일은 `aaa/…`로 기록되고 `outside_data` 경고를 받습니다. 데이터셋 목록에는
    `data/raw`에서 찾은 것으로 남고 경로는 `aaa/…`입니다.
  - `analytics_query`는 실제 위치로 판정하므로 `data/` 안에서 밖을 가리키는 링크 아래의 데이터셋은 view에 있지만 질의가
    거절됩니다(hint가 이유를 말하고, run의 `analytics.read`는 읽습니다). `data/` 자체가 링크인 것은 읽습니다.
  - 밖을 가리키는 링크 아래도 run마다 조회하므로 큰 디렉터리(그 안의 중첩 링크까지)를 링크하면 그만큼 느려지고, run 동안 다른
    프로세스가 그 아래에서 바꾼 파일도 출력으로 기록됩니다(프로젝트 안 디렉터리와 같음). 경계 아래의 경로를 처음 정하는 명령
    (`status`, import 등)도 링크를 찾는 조회를 한 번 합니다.
  - 조회가 걷지 않는 경계(최상위 제외 디렉터리 안, 조회 뒤 run 중에 생긴 링크)는 그 경로가 건넌 경계로만 정하므로, 다른 경계가
    같은 대상에 닿아도 그 경계의 경로가 될 수 있습니다.
  - run 중의 링크 변경. 실행 전 조회와 기록 단계 조회의 경계(이름 공간 경로, 대상)가 다르면 run이 링크를 만들거나 지우거나 다른
    대상으로 바꾼 것입니다. 새 경계 아래의 파일은 스크립트가 시작한 시각 — run의 stdout 로그를 열 때 파일 시스템이 찍은 수정
    시각 — 이후에 수정됐을 때만 출력(`created`·`modified`)이고 그 밖의 파일은 비교하지도 해시하지도 않습니다. 사라진 경계 아래에
    있던 파일은 실제 파일이 없어졌을 때만 `deleted`입니다. 그래서 그 대상이 프로젝트와 다른 시계(네트워크·클라우드 볼륨)나 더 거친
    시각(FAT 2초, HFS+ 1초)을 쓰면 run이 쓴 파일을 놓치거나 run 직전에 바뀐 파일을 출력으로 적을 수 있고, run 동안 다른 프로세스가
    새 경계 아래에서 바꾼 파일도 출력입니다. 링크를 거친 판정은 기억하지 않지만 보통 디렉터리까지의 판정과 디렉터리 목록은 스크립트
    동안 기억하므로, run이 그 아래를 읽은 뒤 그 디렉터리를 링크로 바꾸고 다시 읽으면 두 읽기가 처음 읽기의 경로 하나로 합쳐져 나중
    바이트만 남습니다(연 파일은 그때의 것).
  - 기록 교체는 링크 자체를 바꿉니다(의도한 규칙, 세 OS의 시험이 고정). 신뢰 목록만 대상이 있는 링크면 그 대상을 교체합니다.
    append 쓰기(journal·telemetry·queries)는 링크를 따라갑니다(시험). 막아야 하면 새 Issue로 다룹니다.
  - 디렉터리 목록을 읽을 수 없으면 입력한 철자를 둡니다. run 중에 대소문자만 바꿔 다시 만든 파일은 옛 철자로 남을 수 있습니다.
    목록을 다시 읽을지는 디렉터리의 수정 시각으로 정하므로(바뀐 지 2초가 안 되면 시각을 믿지 않음, E), 파일 시스템의 시계가
    kit의 시계와 2초 넘게 다르면(네트워크·클라우드 볼륨, 실행하지 않음) 그사이 대소문자만 바꾼 이름이 옛 철자로 남을 수 있습니다.
    한 디렉터리에서 목록에 없는 새 이름을 많이 읽는 run은 그 목록을 처음 여덟 번 뒤로는 점점 드물게 다시 읽으므로(파일마다 다시
    읽으면 파일 수의 제곱만큼 느려집니다), 그사이 만든 철자와 다른 철자로 읽은 새 파일은 읽은 철자로 남을 수 있습니다. 하드 링크는 이름마다 다른 경로입니다(이전과 같음). bind mount처럼 링크가 아닌 별칭은 루트에 닿는 경우와, 조회가 걸은
    디렉터리와 파일 키가 같은 경우에만 같은 곳으로 봅니다.
  - 대소문자·정규화를 무시하는지는 플랫폼이 아니라 실행 중 같은 디렉터리 항목인지로 정합니다. NTFS·ext4는 NFC와 NFD를 다른
    이름으로 둡니다(그 OS에서는 별칭이 없습니다, 2026-10-02 조사 실행 36899933022에서 측정).
  - kit 0.5.0 전의 기록은 고쳐 쓰지 않습니다(F1). 옛 기록의 절대 경로와 **상대** 경로(macOS에서 저장되지 않은 철자로 기록된
    스크립트·입력 경로)는 읽기 모델이 같은 함수로 철자를 맞춰 추론 대응(`basis: inferred`)합니다(E "옛 kit의 경로",
    [2026-10-06 소유자 결정](https://github.com/handochan/aelix-analytics/issues/12#issuecomment-6009076270)).
  - 대소문자를 구별하는 APFS 볼륨(디스크 이미지)은 개발 기기에서 실행했습니다(측정 기록). 실행하지 않은 것: Linux의 casefold
    디렉터리(ext4 `+F`), HFS+, 네트워크·클라우드 볼륨, `st_ino`가 0인 파일 시스템(경로로 판정하는 대비책은 단위 시험만), bind mount
    별칭.
- 줄 끝([ADR-0007](decisions/0007-line-endings.md), kit 0.4.0부터, [#42](https://github.com/handochan/aelix-analytics/issues/42)). 저장소는 LF이고(루트
  `.gitattributes`의 `* text=auto eol=lf`와 바이너리 형식의 `binary`; 기록 예제 `tests/fixtures/records/`는 `* -text`), kit이 쓰는 텍스트(B)는
  모든 플랫폼에서 UTF-8·LF입니다([측정 기록](verification/2026-10-06-issue-42-line-endings.md)). 남은 한계:
  - kit 0.4.0 전에 Windows에서 쓴 기록·템플릿 사본·inline 스크립트·Workspace·run 로그는 CRLF로 남고 그대로 읽습니다. 고쳐 쓰지 않으며,
    새 이벤트를 LF로 이어 써 journal에 두 줄 끝이 섞일 수 있습니다(그런 journal의 읽기는 `mixed-version` 예제가 시험합니다). 옛 kit이
    같은 프로젝트에 다시 쓰면 CRLF 줄이 다시 섞일 수 있습니다(`lab.json`(`/1`)에는 쓰는 kit의 하한 표식이 없습니다).
  - 사용자 파일, 스크립트가 버퍼·파일 기술자로 쓴 바이트, 자식 프로세스의 출력, aelix의 write·edit 도구가 쓴 `CONTEXT.md`·스크립트는
    바이트 그대로라 CRLF일 수 있습니다. 그래서 Windows의 run 로그에는 스크립트의 `print`(LF)와 자식 프로세스의 CRLF가 섞일 수
    있습니다. Workspace에 복사하는 서드파티 `plotly.min.js`도 바이트 그대로입니다(지금 번들된 파일에는 CR이 없습니다).
  - `line_endings_only`(E)는 CRLF와 LF의 차이만 알아봅니다. 기록할 때 줄 끝이 섞여 있던 파일, 단독 CR, 64 MiB를 넘거나 앞 8 KiB에
    NUL이 있는 파일, 읽는 동안 바뀐 파일은 사유 없이 `changed`입니다. 상류 후보의 stale, 참조의 `content_changed`, 출력의 현재 상태,
    재실행 비교(`inputs_same`, 출력·차트의 바이트)는 바이트로만 판정합니다.
  - CLI의 표준 출력(결과 JSON 줄과 안내)은 파일이 아니라 스트림이어서 플랫폼의 줄 끝(Windows CRLF)입니다. CLI run 뒤 스크립트가
    남긴 스레드가 출력하는 글은 LF라 한 스트림에 두 줄 끝이 섞일 수 있습니다(확장은 LF에서 나누고 그 앞의 CR을 버리며, 런처는
    바이트를 그대로 넘깁니다).
  - 기존 프로젝트에는 `.gitattributes`를 만들지 않습니다(#13의 전환 보고서가 제안). git의 줄 끝 변환을 거쳐 플랫폼을 오간 그
    프로젝트의 텍스트 입력과 스크립트는 `changed (line endings only)`로 보입니다. 새 프로젝트의 `.gitattributes`는 다른 git 저장소 안에
    만들면 그 하위 트리에 한해 상위 저장소의 줄 끝 규칙을 덮습니다(B).
  - 이미 있는 Windows 체크아웃은 `.gitattributes`를 담은 커밋을 받아도 git이 바뀌지 않은 작업 파일을 다시 쓰지 않아 CRLF로 남고,
    거기서 빌드한 wheel과 `env.kit_sha256`은 다른 플랫폼과 다릅니다. 한 번 다시 체크아웃합니다([기여 가이드](../CONTRIBUTING.md#현재-개발-검증)).
  - 오래된 Windows 편집기는 LF 파일을 한 줄로 보일 수 있습니다(실행하지 않음). 실제 altair 차트, Windows 클라이언트 판, 사람이 두
    기계 사이에서 git으로 프로젝트를 옮기는 인계는 실행하지 않았습니다. 측정한 Windows 구성은 F의 하나입니다.
- aelix 한 세션의 프로젝트 전환. 한 확장이 두 프로젝트를 번갈아 다룰 때 각 도구 호출의 journal·telemetry·맥락 블록은 그때
  활성인 프로젝트의 것이고 다른 프로젝트의 파일은 바뀌지 않았습니다(시험, aelix 0.1.1). 도구 호출이 도는 중에 `/analytics use`로
  바꾸면 그 호출의 telemetry는 끝날 때 활성인 프로젝트에 기록되고 시작한 프로젝트에는 남지 않습니다(시험이 고정합니다.
  이전 구현과 같습니다. [#32](https://github.com/handochan/aelix-analytics/issues/32)).
- kit 밖 Python의 안내(#170). bash 결과 끝의 한 줄은 알림이지 기록이 아닙니다: 그 실행은 run으로 기록되지 않고(코드 스냅샷·입력·차트 없음,
  telemetry의 `python_via_bash` 표시뿐), 모델이 다시 실행하지 않으면 그대로입니다. 판정의 한계는 C5에 있습니다(경로로 부른 Python에는 붙지 않고
  인자 속 낱말 `python`이나 `pip install`에도 붙음). 저장소 도구 `tools/usage_report.py`는 이 줄(첫 번 248자, 그 뒤 109자)을 재지 않습니다. aelix 0.1.1은 `tool_result` 처리기들의 patch를 등록 순서대로 쌓으므로, 이 확장 뒤에 등록된
  확장이 결과의 `content`를 통째로 바꾸면 그 줄이 빠질 수 있습니다. 실제 aelix 로더와 harness로 한 세션의 결과에 붙는 것을 시험했고, 실제
  모델이 그 줄을 보고 다시 실행하는지는 측정하지 않았습니다.
- Windows의 한계. [측정 기록](verification/2026-09-24-issue-8-platforms.md)과 [Windows 인벤토리 기록](verification/2026-10-02-issue-8-windows-inventory.md)에서 실행한 것과
  추론한 것을 구별해 적습니다. 측정한 Windows 구성은 F에 있는 하나입니다. 긴 경로·콘솔·환경의 한계는 끝의
  [#38](https://github.com/handochan/aelix-analytics/issues/38) 항목들입니다.
  - (측정) `taskkill /T`는 부모가 이미 끝난 자손에 닿지 않습니다. 그런 자손이 파이프를 쥐고 있으면 확장은 정해진 시간만
    기다리고 돌아오며 자손은 남습니다. 확장은 이를 정리 성공으로 적지 않고 stderr에 남깁니다.
  - (관찰과 시험) `taskkill /T`는 트리를 먼저 나열한 뒤 끝내므로, 그 사이 스스로 끝난 프로세스(먼저 끝난 자식을 따라 끝난
    런처 등)를 끝내지 못했다며 실패할 수 있습니다(관찰: Windows CI run 37330266186, 종료 코드 255, "There is no running
    instance of the task"). 그래서 taskkill이 128(래퍼를 찾지 못함, 위 항목)이 아닌 0이 아닌 코드로 끝나면, 확장은 그
    출력(stdout과 stderr)을 숫자로만 읽습니다. 이유 문구는 시스템 언어로 쓰이므로 읽지 않습니다. `/T`에서 taskkill은 다룬
    프로세스마다(래퍼 포함) 그 pid와 부모 pid를 적은 줄을 남기고, 끝내지 못한 것에는 이유 한 줄을 덧붙입니다. 출력이 모두
    이런 줄이고, 그 가운데 래퍼의 pid가 있고(taskkill이 이 트리를 훑었다는 뜻), 적힌 프로세스가 — 끝냈다고 보고한 것까지,
    taskkill은 끝나기를 기다리지 않으므로 — 모두 끝났는지 2초까지 다시 보아 모두 끝났으면 실패로 알리지 않습니다. 확장
    자신의 pid는 빼고 봅니다. 래퍼의 부모라 taskkill이 래퍼의 줄에 적지만 트리에 들지 않고, 이 판정을 하는 동안 늘 돌고
    있기 때문입니다. 출력에 그런 줄이 아닌 것이 있거나(숫자를 담았어도 프로세스를 가리키지 않는 호출 전체의 실패 등),
    래퍼가 적히지 않았거나, 적힌 프로세스가 하나라도 남았거나 볼 수 없으면(다른 사용자의 프로세스) 전처럼 stderr에 남기고
    래퍼를 직접 끝냅니다. 다시 보는 것은 taskkill이 적은 프로세스뿐이고 트리 전체가 아닙니다. taskkill이 찾지 못한 자손은
    위 항목의 한계 그대로이고, 이렇게 넘긴 실패는 taskkill이 성공했을 때와 같은 만큼만 보장합니다. stderr 줄의 형식은 그
    CI run에서 관찰했고, stdout 줄의 형식과 래퍼도 제 줄을 받는다는 것은 알려진 taskkill 출력에서 추론했습니다(추론이
    틀리면 경고가 남는 쪽으로 갑니다). 이 판정은 taskkill의 출력과 프로세스 표를 흉내 낸 시험으로 고정했습니다. 시험의
    stderr는 그 CI run의 것 그대로이고, stdout은 남아 있지 않아(확장은 stderr만 알립니다) 그 형식대로 지었습니다.
    Windows에서 같은 경쟁을 일부러 일으켜 측정하지는 않았습니다([#38](https://github.com/handochan/aelix-analytics/issues/38)).
  - (측정) GIL을 쥔 채 도는 C 코드 안의 주 스레드에는 그 호출이 반환할 때까지 취소가 닿지 않습니다. 요청 파일을 보는
    것이 Python 스레드이기 때문입니다. 파국적 정규식을 도는 run은 확장이 기다리는 10초 안에 멈추지 않아 강제로 끝났고
    `incomplete`로 남았습니다. POSIX에서는 C 수준 시그널 처리기가 GIL 없이 돌고 `_sre`가 시그널을 확인하므로 닿습니다.
    이 한계는 확장의 취소와 Windows의 제한 시간의 것입니다: 콘솔의 Ctrl+C는 같은 이유로 닿아, 정규식을 도는 run이
    `cancelled`로 기록됐습니다(측정, 의사 콘솔).
  - (측정) SIGINT 이벤트를 보지 않는 대기(자식 프로세스를 기다리는 `subprocess` 호출 등)는 취소가 와도 그 대기가 끝날
    때까지 이어집니다. 120초 자는 자식을 기다리는 run이 10초 뒤 강제로 끝나 `incomplete`로 남았습니다. 콘솔의 Ctrl+C에서는
    같은 콘솔의 자식이 그 Ctrl+C로 끝나 대기가 풀렸고 run은 `cancelled`였습니다(측정, 의사 콘솔). 대기 자체가 그 이벤트를
    보는 것은 아니므로, 자기 프로세스 그룹이나 콘솔 없이 시작한 자식, Ctrl+C를 무시하는 자식, 그 밖의 대기는 콘솔의 Ctrl+C에도
    그 대기가 끝날 때까지 이어진다고 봅니다(실행하지 않았습니다).
  - (추론) Windows의 제한 시간도 Python 스레드가 SIGINT로 올리므로, 위 두 경우에 같은 이유로 닿지 않는다고 봅니다.
    실행하지 않았습니다.
  - 강제 종료는 `cancelled`가 아니라 `incomplete`입니다(D1).
  - (추론) 교체 중인 기록을 그 순간 여는 reader는 거절될 수 있고, 그러면 그 기록을 없는 것으로 읽습니다.
  - (추론) SIGINT가 무시·기본 동작인지 확인하는 것과 올리는 것은 두 호출이라, 그 사이에 스크립트가 기본 동작으로 바꾸면
    프로세스가 끝납니다.
  - aelix가 끝날 때 아직 멈추는 중인 명령은 그 뒤 강제로 끝내지 않습니다. 요청 디렉터리는 kit이 볼 수 있도록 임시
    디렉터리에 남습니다(POSIX에서는 SIGINT를 이미 보낸 상태입니다).
  - [#38](https://github.com/handochan/aelix-analytics/issues/38)의 1–8번. 베타까지 고치지 않습니다. 2026-10-03 소유자 결정
    ([#39](https://github.com/handochan/aelix-analytics/issues/39), [베타까지의 플랫폼 보강](BETA-QUALITY-GATES.md#베타까지의-플랫폼-보강))에
    따라 B 단계 PR이 그 코드를 건드리거나 지원 구성의 시나리오에서 기록 손실이 새로 확인될 때만 다룹니다. 항목마다 무엇이
    일어나는지, 측정한 구성(추론이면 그 근거), 기록을 잃는지, 대신 할 일을 적습니다. 사용자 안내는
    [사용 안내](USER-GUIDE.md#windows에서-쓸-때)에도 있습니다. 측정은 PR #35에서 했습니다(측정 커밋 `4eb0955`, kit 0.1.0; 앞선 실행은
    항목에 적음). 그 뒤 이 항목을 고친 변경은 없습니다. 항목은 지금 이름으로 적습니다: 측정 때의 `/lab`·`/lab note`·`lab.save`·
    `LAB_PROJECT`는 지금의 `/analytics`·`/analytics record`·`analytics.save`·`AELIX_ANALYTICS_PROJECT`입니다. 콘솔 항목은 사람이
    누른 키가 아니라 의사 콘솔의 입력과 도우미 프로세스의 콘솔 이벤트로 측정했고, 경우마다 한 번 실행했습니다.
  - (측정, #38-1) 프로젝트 루트가 MAX_PATH(260)를 넘으면 그 루트를 작업 디렉터리로 하는 프로세스는 시작하지 않습니다
    (CreateProcess, WinError 267). 확장이 kit을 자식으로 시작하는 일(`run_kit`)과 환경 동기화는 `spawn_failed`로 답합니다. 그래서
    `analytics_query`·`analytics_import`·`analytics_run`·`/analytics render`와, 리포트가 아직 없을 때의 `/analytics open`도
    `spawn_failed`로 답합니다(이 명령들이 `run_kit`을 거친다는 것은 코드에서 읽음). `/analytics init`은 표식(kit 0.8.0부터 `analytics.json`, 그 전에는 `lab.json`)을 만들고
    프로젝트를 활성화한 뒤 `spawn_failed`로 답합니다. `analytics_init` 도구와 `/analytics demo`도 같은 순서로 만들고 활성화한 뒤
    환경 동기화에서 `spawn_failed`로 답합니다(코드에서 읽음). `/analytics record` 뒤의 리포트 빌드는 알리지 않고 시작하지 않습니다.
    `/analytics record`와 맥락 블록은 aelix 프로세스 안에서 돌아 됩니다. `analytics_record` 도구도 같은 기록과 리포트 예약을
    거치므로 기록은 되고 리포트는 알리지 않고 다시 만들어지지 않습니다(코드에서 읽음).
    구성: LongPathsEnabled=1, 루트 300자. 루트가 그 환경의 `python.exe`를 MAX_PATH 안에 둘 만큼 짧으면(루트 230자, 계산한
    인터프리터 경로 255자; 이 시험의 kit은 루트 밖에서 체크아웃의 인터프리터로 돌았습니다) run이 260자를 넘는 파일을 써도
    기록·리포트가 됐습니다(출력 312자, 차트 파일 344·353자, 가장 깊은 파일은 코드 사본 365자).
    기록: 잃지 않습니다. 시작하지 못한 kit 명령은 아무것도 실행하지 않고, `/analytics record`의 기록은 journal에 남습니다. 갱신되지
    않는 것은 리포트(파생물)입니다.
    대신: 프로젝트를 짧은 경로에 만듭니다. 이미 그런 루트이면 더 짧은 디렉터리에서 설치본 `analytics`를 부릅니다. 런처는 uv를
    작업 디렉터리 없이 시작하므로, 짧은 디렉터리에서 루트를 디렉터리 인자로 준 `analytics init <루트>`(실제 uv 동기화, 환경의
    인터프리터 경로 325자)와 같은 곳에서 `AELIX_ANALYTICS_PROJECT`를 그 루트로 둔 `analytics status`가 됐습니다(설치본
    `analytics.exe`). 프로젝트 변수를 쓴 것은 `status`뿐입니다. `init`은 그 변수가 아니라 디렉터리 인자로 대상을 받습니다(인자가
    없으면 거절). 그 밖의 명령은 이 길로 실행하지 않았습니다. 그 루트를 작업 디렉터리로 한 프로그램은 같은 오류로 시작하지
    않았습니다(측정한 것은 Python 하나).
    깊은 루트를 지원할지 분명한 문구로 거절할지는 #38의 미결정이고, 동결로 베타까지 그대로입니다.
  - (측정, #38-2) LongPathsEnabled=0이면 Python이 260자를 넘는 경로에 파일을 만들지 못합니다. 루트 230자에는 프로젝트를 만들 수
    없었습니다(앞선 실행 36986490189; 맥락 사본 `.lab/context/…`이 230+52자로 260을 넘는다는 것은 계산). 만들 수 없는 300자
    루트에 kit의 `init`은 JSON 줄 없이 traceback으로, `/analytics init`은 `internal error`로 끝났습니다(만들 수 없는 경로로의
    `init`이 traceback인 것은 모든 플랫폼이 같습니다). 루트 203자에서는 프로젝트 만들기·데이터 가져오기·리포트가 됐습니다. 이
    경로의 kit은 체크아웃의 인터프리터로 돌아 그 깊이에 프로젝트의 uv 환경을 만들지 않았습니다. 루트 아래의 프로젝트 환경
    (`.venv`)의 파일도 200자 안팎의 루트에서는 260자를 넘을 것으로 봅니다(추론, 실행하지 않음). 그 루트에서 260자를 넘는 출력을
    쓰는 run은 kit이 Python으로 쓰는 차트 파일(오류에 적힌 경로 279자)을 만들지 못해(`FileNotFoundError`) `error`로 기록됐습니다.
    그 앞에서 `analytics.save`가 쓴 285자 경로의 데이터셋은 디스크에 있었습니다. `analytics.save`는 DataFrame을 Polars로 쓰고(코드에서
    읽음), Polars는 그 경로에 파일을 만들었습니다. 그러나 run의 출력 목록은 비어 있었고, 그 데이터셋의 누락을 알리는 경고는
    없었습니다. run의 경고 둘은 차트에 관한 것이었고(`error`인 run의 차트는 리포트 갤러리에서 빠진다는 것, 차트의 데이터가
    기록되지 않았다는 것), `finalize_errors`는 없었습니다.
    구성: 레지스트리를 0으로 바꾼 뒤 새 프로세스에서 0으로 읽힘(러너의 값은 1).
    기록: 출력 기록을 잃습니다. 그 파일은 어느 run의 출력으로도 기록되지 않습니다. kit은 출력을 실행 전후의 파일 목록과 각
    파일의 상태로 찾고, 상태를 읽지 못한 파일은 말없이 건너뜁니다(코드에서 읽음). 그 파일은 목록에는 들지만 Python이 260자를
    넘는 그 경로의 상태를 읽지 못해 빠졌다고 봅니다(`os.stat`의 실패 자체는 관찰하지 않았습니다). 그래서 run이 `ok`로 끝나도
    그런 파일은 출력 목록에서 빠진다고 봅니다(추론).
    대신: 0이면 run이 쓰는 모든 경로(`data/derived/…`, `runs/<id>/charts/…`)가 260자 안에 들게 루트와 스크립트·데이터셋·차트
    이름을 짧게 둡니다. 관리자가 LongPathsEnabled를 1로 둘 수도 있습니다. 1에서는 1번의 루트 230자 run이 312자 경로의 출력과
    344·353자의 차트 파일을 기록했고(가장 깊은 파일은 365자의 코드 사본), 루트가 MAX_PATH를 넘으면 1번은 남습니다. 이미 이렇게
    끝난 run의 파일은 기록되지 않은 파일이니, 경로를 줄여 다시 실행해 기록을 남깁니다. 고치지 않는 기록 손실이라 사용 안내에도
    적었고, 동결로 베타까지 그대로입니다.
  - (측정, #38-3) 콘솔의 Ctrl+Break(SIGBREAK)는 uv를 곧바로 `0xC000013A`로 끝내므로 설치본 `analytics`가 kit의 기록보다 먼저
    돌아옵니다: 셸에 돌아온 순간 그 run은 `running`이고, kit은 나중에 `cancelled`를 기록하며(자는 kit은 그 잠이 끝난 뒤),
    kit의 결과 줄은 프롬프트 뒤에 나옵니다(의사 콘솔에서 읽음). 프롬프트 뒤에 시작한 run은 첫 run이 끝난 뒤에야
    시작했습니다(첫 run의 끝보다 0.7초 뒤): kit이 끝날 때까지 프로젝트의 run 잠금을 쥐고 있기 때문이라고 봅니다. kit이 끝난
    뒤 남은 프로세스는 없었습니다.
    구성: 의사 콘솔에서 3.12·3.11 설치본, 고전 콘솔에서 3.12 설치본.
    기록: 잃지 않습니다(`cancelled`). 다만 프롬프트가 돌아온 때의 기록은 아직 `running`입니다.
    대신: 콘솔의 취소는 Ctrl+C입니다. Ctrl+Break를 눌렀으면 kit의 결과 줄이 나올 때까지 콘솔을 닫거나 같은 프로젝트의 다음 run을
    시작하지 않습니다. 그 사이에 콘솔을 닫으면 4번처럼 된다고 봅니다(추론). 동결로 베타까지 그대로입니다.
  - (측정, #38-4) run이 도는 중에 의사 콘솔을 닫으면(`ClosePseudoConsole`, 콘솔 닫기 이벤트) 기록은 `incomplete`로 남았습니다.
    남은 프로세스는 없었습니다. kit의 처리기가 돌았는지는 관찰하지 않았습니다.
    구성: 의사 콘솔, 3.12 설치본, 쉬지 않고 도는 스크립트. 고전 콘솔의 창을 닫는 것과 사람이 창을 닫는 것은 실행하지 않았고,
    같다고 봅니다(추론).
    기록: 그 run의 기록을 잃습니다. 기록은 run을 시작할 때 쓴 `running`(제목, 스크립트와 그 스냅샷, 시작 시각)에서 끝나 입력·출력·
    차트·오류가 없습니다(코드에서 읽음). 강제 종료된 run처럼 되돌리거나 고치지 않습니다.
    대신: run이 도는 콘솔을 닫지 않습니다. 멈출 때는 Ctrl+C를 누르고 결과 줄을 기다립니다. 닫혔으면 스크립트를 다시 실행합니다.
    프로세스가 모두 끝났으므로 run 잠금도 풀린다고 봅니다(추론, 닫은 뒤의 run은 실행하지 않았습니다). 고치지 않는 기록 손실이라
    사용 안내에도 적었고, 동결로 베타까지 그대로입니다.
  - (측정, 한 번, #38-5) 스크립트가 자식을 시작하는 바로 그때(`CreateProcess` 안) 콘솔의 Ctrl+C가 오면 run은 `cancelled`로
    기록되고 런처는 3으로 끝나지만, 그 Ctrl+C 뒤에 콘솔에 붙은 자식은 그것을 받지 못해 run이 끝난 뒤에도 남았습니다(자식 하나를
    시작한 스크립트 뒤에 python.exe 프로세스 둘이 남음).
    구성: 앞선 실행 36993060072(`2b69cf1`)의 의사 콘솔, 3.12 설치본, 120초 자는 Python 자식. POSIX에서는 실행하지 않았습니다.
    기록: run의 기록은 남지만, 남은 자식이 run 뒤에 하는 일은 어느 run의 기록에도 들지 않습니다(측정한 자식은 자기만 했으므로
    그 뒤의 쓰기는 추론).
    대신: 자식 프로세스를 시작하는 스크립트를 Ctrl+C로 멈춘 뒤에는 남은 프로세스를 명령줄로 가려 끝냅니다. PowerShell(Windows
    PowerShell 5.1과 PowerShell 7)에서
    `Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Select-Object ProcessId, ParentProcessId, CommandLine`으로 보고,
    `CommandLine`이 그 스크립트가 시작한 자식의 명령인 프로세스만 `Stop-Process -Id`로 끝냅니다. Python이 아닌 자식은
    `python.exe` 대신 그 프로그램의 이름으로 찾습니다. aelix나 다른 작업의 프로세스는 끝내지 않습니다. aelix와 설치본
    `analytics`도 Python으로 돌아 이름만으로는 가려지지 않습니다. 이 명령은 Windows에서 실행하지 않았습니다(개발 기기의 pwsh로
    구문만 확인). 고치지 않는 기록 손실이라 사용 안내에도 적었고, 동결로 베타까지 그대로입니다.
  - (추론, #38-6) 콘솔의 시간 창. 두 번째 Ctrl+C가 CRT·CPython이 처리기를 다시 설치하는 짧은 창에 오면 kit(기록은 `running`으로
    남아 `incomplete`)이나 런처가 끝날 수 있고, uv가 자기 처리기를 설치하기 전에 온 Ctrl+C는 Ctrl+Break처럼 uv를 끝내며,
    kit이 import하는 동안 온 Ctrl+C는 run 없이 traceback으로 끝납니다(POSIX에서 130을 관찰, Windows는 `0xC000013A`로 예상).
    기록: 첫 경우에 kit이 끝나면 4번처럼 그 run의 기록을 잃습니다. 둘째는 3번처럼 프롬프트가 kit의 기록보다 먼저 돌아오고(그때
    uv가 kit을 아직 시작하지 않았으면 run이 없습니다), 셋째는 run을 만들지 않습니다.
    대신: Ctrl+C는 한 번 누르고 결과 줄을 기다립니다. 결과 줄 없이 끝났으면 `analytics status`로 그 run의 상태를 봅니다.
    추론으로 남긴 이유: 창이 짧아 하네스가 그 순간에 이벤트를 맞출 방법이 없고, 콘솔 측정은 경우마다 한 번이었습니다. 동결
    동안에는 그 창을 겨냥하는 하네스를 만들지 않고, 베타까지 그대로입니다. POSIX 쪽의 같은 창과 늦은 두 번째 Ctrl+C는
    [#32](https://github.com/handochan/aelix-analytics/issues/32)에 있습니다.
  - (측정, #38-7) PowerShell이 `analytics status`의 출력을 변수에 담으면(`$o = & analytics.exe status`) 그 UTF-8 바이트를 콘솔
    코드 페이지로 읽어 한국어가 깨집니다: 코드 페이지 437과 949에서 그랬습니다. 콘솔에 바로 쓰일 때는 바릅니다(F). cmdlet에
    파이프로 넘겨 문자열로 받을 때도 같다고 봅니다(추론; 개발 기기 macOS의 pwsh 7.6.5에서 437로 두고 `ForEach-Object`·
    `Select-String`으로 받으면 깨졌습니다). PowerShell 7.4부터 외부 프로그램끼리의 파이프와 `>` 리디렉션은 바이트를 그대로
    넘깁니다(PowerShell 문서 about_Redirection; 개발 기기의 pwsh 7.6.5에서 437로 두고도 바이트가 같았습니다).
    구성: pwsh 7.6.6, 의사 콘솔. Windows PowerShell 5.1은 실행하지 않았습니다.
    기록: 잃지 않습니다. kit이 쓰는 바이트와 기록은 UTF-8 그대로이고, 깨지는 것은 PowerShell이 읽은 글뿐입니다.
    대신: 받기 전에 같은 세션에서 `[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new()`를 둡니다. PowerShell은 외부
    프로그램의 출력을 이 값으로 읽고, 이 값을 바꾸면 그 콘솔의 출력 코드 페이지도 바뀝니다(PowerShell 7.6과 .NET의 소스에서
    읽음). kit의 출력은 바뀌지 않습니다. PowerShell 안에서 실행한 `chcp 65001`은 .NET이 이미 읽어 둔 값을 바꾸지 않으므로 효과가
    없을 수 있습니다(같은 소스). 이 해결은 Windows에서 실행하지 않았습니다(추론). 개발 기기 macOS의 pwsh 7.6.5에서 이 값을
    437로 두면 캡처가 측정과 같은 글자(`∞╜ÿ∞åö δ╢ä∞ä¥`)로 깨지고, 이 줄 뒤에는 바르게 읽혔습니다. 출력 인코딩의 결정은 #38의
    미결정이고, 동결로 베타까지 그대로입니다.
  - (추론, #38-8) Windows에서 확장이 kit에게 넘기는 환경은 플랫폼의 기본 변수(`SystemRoot`·`TEMP`·`USERPROFILE`·`APPDATA` 등)와
    허용 목록(`PATH`·`HOME`·`USER`·`LOGNAME`·`LANG`·프록시 등과 비밀이 아닌 `UV_*`)뿐입니다. 그래서 `USERNAME`·`HOMEDRIVE`·
    `HOMEPATH`와 사용자가 둔 `PYTHONUTF8` 등이 빠집니다(코드에서 읽음). `getpass.getuser()`는 `LOGNAME`·`USER`·`LNAME`·`USERNAME`
    순서로 읽고 없으면 `pwd`를 찾으므로, 이를 부르는 스크립트는 `analytics_run`에서 실패하고 `analytics run`(런처는 호출자의 환경을
    넘깁니다)에서는 될 수 있습니다. `PYTHONUTF8`에 기대어 인코딩 없이 텍스트를 여는 스크립트는 `analytics_run`에서 로캘의
    인코딩으로 읽을 수 있습니다.
    기록: 잃지 않습니다. 실패한 run은 `error`로 기록됩니다. 다만 인코딩 없이 텍스트를 여는 스크립트는 실패하지 않고 로캘의
    코덱으로 다른 글자를 읽은 채 `ok`로 끝날 수 있습니다(추론). 그 run은 기록되지만 결과가 틀립니다.
    대신: aelix를 시작하기 전에 `USER`를 둡니다(PowerShell: `$env:USER = $env:USERNAME`). 확장은 `USER`를 넘기고
    `getpass.getuser()`는 그것을 `USERNAME`보다 먼저 읽습니다. 텍스트 파일은 `encoding="utf-8"`처럼 인코딩을 적어 엽니다.
    추론으로 남긴 이유: aelix 통합 시험은 Windows에서도 `analytics_run`을 부르지만, 그 스크립트에 사용자 이름이나 `PYTHONUTF8`을
    읽는 것이 없습니다. 동결 동안 그 시험을 더하지 않습니다. 확장의 환경 허용 목록은 #38의 미결정이고, 베타까지 그대로입니다.
- 작업 디렉터리의 같은 이름. `python -m`은 작업 디렉터리를 `sys.path`의 맨 앞에 둡니다. 그래서 kit을 부르는 작업 디렉터리(확장은
  프로젝트 루트, `analytics`·`bin/analytics`는 부른 곳)에 `aelix_analytics/` 디렉터리가 있으면 그것이 실행 루트보다 먼저 import됩니다.
  이전의 `labkit/`도 같았습니다.
- 설치본과 사본(ADR-0004).
  - 사본 하나만 설정하는 확인(A)은 두 사본이 모두 이 버전 이상일 때만 됩니다. 이 확인이 없는 이전 버전의 체크아웃을
    aelix의 extensions 디렉터리에 symlink한 채 설치본을 더하면 두 사본이 모두 설정되어, 도구 호출마다 telemetry가 두 번
    기록되고 맥락 블록이 두 번 붙습니다. 설치본을 쓰면 symlink를 지웁니다([사용 안내](USER-GUIDE.md#설치본wheel으로-쓰기)).
  - aelix를 다시 설치하면 그 환경에 더한 이 wheel이 빠집니다: `uv tool install --force aelix`는 측정했고, 같은 명령을
    `--with` 없이 실행하는 `install.sh`는 추론입니다. 다시 설치해야 합니다. aelix 0.1.1은 `aelix extension install`로 설치한 확장을 기록해
    다시 설치와 대화형 시작에서 되살린다고 적지만(release note, `aelix extension restore`) 실행하지 않았습니다. `--with`로 넣은 wheel은 그
    기록을 거치지 않습니다(그 기록은 `aelix extension install`이 씀, 코드에서 읽음).
  - wheel을 zip import로 쓰는 설치는 지원하지 않습니다. `kit_dir()`이 거절합니다: zip 안의 kit도 자식에서 실행되지만
    `env.kit_sha256`에 빈 입력의 해시를 기록하고, aelix 프로세스는 `core`를 파일로 로드합니다. 실행 중인 run이
    import하는 kit을 그 자리에서 업그레이드하는 경우는 시험하지 않았습니다.
  - `analytics`라는 이름의 다른 명령이 PATH에 있으면 PATH 순서가 어느 것이 도는지 정합니다. 체크아웃의 `bin/analytics`와
    설치본의 `analytics`가 한 프로젝트를 번갈아 다루면 run마다 `env.kit_sha256`이 다를 수 있습니다.
  - (추론) CPython 3.11 호스트의 `asyncio.wait_for`는 기다리던 자식이 끝나는 바로 그 순간 온 취소를 삼킵니다. 그 도구
    호출은 취소 대신 결과를 돌려주며, 자식의 기록은 이미 끝나 있습니다. aelix가 그 결과를 어떻게 다루는지는 확인하지
    않았습니다.
  - 설치본을 업그레이드한 뒤 aelix를 다시 시작하지 않으면 aelix 프로세스는 이전 확장·`core`를, kit의 자식은 새 kit을
    씁니다. `/reload`로는 바뀌지 않습니다. kit의 버전은 run 기록(`env.kit_version`·`kit_sha256`)과 표식(만들 때의
    버전: `analytics.json`의 `kit_version`·`min_writer_version`, 그 전의 `lab.json`의 `kit_version`)에만 적힙니다. journal 이벤트와 데이터셋 메타데이터에는 버전이 없으므로, 그동안 aelix 프로세스의 이전 `core`가
    쓴 journal 이벤트(`/analytics record`·`analytics_record`, 맥락 동기화)는 기록으로 구별할 수 없습니다. 업그레이드한 뒤에는 aelix를 다시
    시작합니다.
  - 런처의 신호 처리기는 `main()`이 시작할 때 설치됩니다. 인터프리터가 시작하는 동안 온 Ctrl+C는 traceback이나
    SIGINT로 런처를 끝낼 수 있습니다(시작한 자식은 아직 없습니다). 실행하지 않았습니다. Windows에서 자식을 시작하는 순간
    온 Ctrl+C를 다시 보내지 않는 것은 F에 있습니다.
  - 에이전트가 aelix의 bash 도구로 설치본의 `analytics`를 부르면 그 기록은 작성자 `human`으로 남고, 확장의 telemetry도 이를
    따로 표시하지 않습니다(체크아웃의 `bin/analytics`도 이미 그렇습니다).
- 실행하지 않은 것(`not_run`). 코드가 있다는 사실을 동작 증거로 쓰지 않고, Aelix 호스트가 Windows를 지원하더라도 이 확장의
  Windows 지원으로 옮겨 적지 않습니다. 이유와 함께 적습니다([측정 기록](verification/2026-10-02-issue-8-windows-inventory.md)).
  - 사람이 보이는 콘솔 창에서 누른 키, Windows Terminal·OpenConsole을 호스트로 한 콘솔: 호스트 러너에는 창이 있는 대화형
    세션이 없어, 키 대신 의사 콘솔의 입력과 도우미 프로세스의 콘솔 이벤트로 측정했습니다(위).
  - POSIX의 실제 터미널에서 설치본 런처·실제 uv·kit으로 보내는 Ctrl+C의 회귀 시험: 조사에서 macOS의 pty로 한 번 실행했지만
    (`18f7293`의 설치본, `cancelled`·종료 코드 3, 로컬 조사 증거) 측정 커밋에서는 다시 돌리지 않았고 Linux에서는 실행하지
    않았습니다. 그 pty 하네스는 #32로 넘겼습니다(저장소 시험은 런처의 동작을 stand-in uv로 시험합니다).
  - 시스템 로캘 ko-KR(ANSI·OEM 코드 페이지 949), 한국어 표시 언어, 한국어 사용자 프로필 경로: 러너는 ANSI 1252·OEM 437이고
    시스템 로캘은 재부팅해야 바뀝니다. 콘솔 코드 페이지 949는 측정했습니다(F).
  - Windows의 실제 aelix 세션, 어느 플랫폼에서든 모델과의 실제 aelix 세션: aelix 통합 시험은 aelix의 로더와 hook·도구를 직접
    부르고 모델을 쓰지 않습니다.
  - 다른 사용자의 프로세스에 대한 `WindowsProcessControl.alive`: 러너에 다른 사용자의 세션이 없습니다.
  - 실제 opener(`os.startfile`의 실제 연결, `open`, `xdg-open`): 열린 창을 CI에서 확인할 수 없어 opener를 바꿔 넣어
    시험합니다. 설치본으로 실제 uv를 쓴 `analytics demo`와 README의 `--with-executables-from` 설치는 시험에 넣지 않았습니다.
  - 측정한 구성 밖의 Windows: 클라이언트 판(같은 build의 Windows 11 24H2 포함)과 Windows 10, Server 2022, 표준 사용자 토큰,
    Developer Mode를 끈 기본 설정, x64 밖의 아키텍처. 그 밖의 플랫폼에서도 측정한 조합(F) 밖의 아키텍처, CPython 3.11·3.12 밖의
    설치 환경과 측정하지 않은 패치 릴리스. 저장소 CI는 GitHub 호스트 러너의 이미지 하나씩(Windows는 관리자이며 Developer Mode가
    켜진 `windows-2025`)만 쓰고, 러너의 설정 가운데 바꿔 가며 측정한 것은 LongPathsEnabled뿐입니다. 다른 판·이미지·계정·설정과
    아키텍처는 이번 측정에 넣지 않았습니다. 배포본의 설치 시험은 선언한 하한(3.11)과 3.12에서만 돌고, 3.13·3.14는 개발 기기의
    저장소 시험만입니다.
  - LongPathsEnabled=0에서 위의 긴 경로 경로 밖의 동작: 0은 러너의 설정이 아니어서, 1에서 측정한 경로들만 마지막 단계에서
    새 프로세스로 한 번 더 돌렸습니다.
  - Windows에서 정규식·자식 대기 중에 오는 제한 시간(위의 추론): 그 순간에 제한 시간을 맞추는 시험을 두지 않았고, 같은
    Python 스레드 경로인 확장의 취소에서 추론했습니다.
  - aelix나 run이 도는 동안의 업그레이드: 실행 중인 프로세스 아래에서 설치본을 바꾸는 하네스가 없습니다. 업그레이드한 뒤에는
    aelix를 다시 시작합니다(위).
  - 콘솔의 시간 창(위의 추론): 측정은 경우마다 한 번이고, 그 창을 겨냥해 맞출 방법이 없습니다.
  - 네트워크·클라우드 볼륨(SMB, OneDrive), FAT·exFAT·ReFS, 백신의 간섭: 러너의 디스크는 로컬 NTFS입니다.
  - 콘솔 파일 기술자에 바이트를 직접 쓰는 출력, 고전 콘솔의 글 순서·인코딩: 하네스는 고전 콘솔의 화면을 읽지 않고, 측정한
    출력은 Python의 콘솔 경로를 지난 것입니다(F).
  - 위에서 (추론)으로 적은 Windows 항목: 교체 중인 기록의 reader, SIGINT 확인과 올림 사이의 경쟁, 한 프로세스에서 run을 여러
    번 하는 호스트의 스레드 시작 잠금(macOS·Linux에서 흉내 내어 재현): 모두 짧은 경쟁 창이라 그 순간을 겨냥해 맞출 방법이
    없습니다.
  - 위의 항목에서 "실행하지 않았습니다"로 적은 나머지: Windows에서 run이 UTF-8이 아닌 이름의 파일을 읽거나 쓰는 것, 자기 프로세스 그룹이거나 콘솔 없이 시작했거나 Ctrl+C를 무시하는 자식을
    기다리는 run에 오는 콘솔의 Ctrl+C, POSIX에서 자식을 시작하는 순간의 Ctrl+C, `[Console]::OutputEncoding`을 UTF-8로 둔
    PowerShell의 캡처, 확장의 자식 환경에서 빠지는 변수(`getpass`), 런처의 콘솔 출력: 이 PR이 그 경우의 시험을 두지 않았고,
    후속(#36·#38·#32)이 다룹니다.
  - aelix의 `install.sh`: 이 저장소의 시험은 aelix를 `uv tool install`과 `uv run --with`로만 설치합니다(`install.sh`가 이
    wheel을 빼는 것은 위의 추론).
  - Windows에서 다른 프로세스가 보내는 SIGTERM: Windows에는 처리기에 SIGTERM을 보낼 방법이 없습니다.
  - Developer Mode만 켜거나 관리자 권한만으로 만든 링크, `mklink`·`New-Item`으로 만든 링크: 시험은 관리자이며 Developer Mode가 켜진
    러너에서 `os.symlink`와 `_winapi.CreateJunction`으로 링크를 만들었습니다(조상 디렉터리를 가리키는 junction도 kit 0.5.0의 시험이
    만듭니다).


### D3. 사적 공유 build와 완료 결박 (kit 0.26.0, #20 PR3)

`analytics build`와 명시적 `/analytics build`는 read/evidence의 같은 투영·검사 경로를 사용해 새
`.analytics/publications/<publication_id>/`를 만듭니다. SDK나 상시 모델 도구는 추가하지 않습니다.
표식 허용 판정을 최초 부수 효과 전에 하고, 프로젝트별 build 잠금 안에서 system-origin CONTEXT 동기화→기록 읽기→파일→manifest→완료 이벤트 순서로 진행합니다.
build 잠금은 최대 30초 기다리고, 그래도 다른 build가 쥐고 있으면 아무것도 쓰지 않고 `build_busy`로 끝납니다(kit 0.29.0부터, #21 OQ3. 그 전에는 상한 없이 기다림).
`--verify`가 사본의 파일 목록이 manifest와 다르다고 거절할 때는 manifest에 없는 파일(`unlisted`)과 없는 파일(`missing`)을 앞 20개까지 적습니다.
AppleDouble 파일(`._*`, 일반 파일)은 `.DS_Store`·`desktop.ini`·`Thumbs.db`처럼 OS 메타데이터로 따로 셉니다(kit 0.29.0, macOS가 FAT·exFAT·일부 공유에 만듦).
기존 분석·모델 실행을 부르지 않고, 이미 준비된 환경을 사용합니다. Reader format은6이며 publication 첫 기록의 writer floor는0.26.0입니다.
기존 TypedRef enum·Report fingerprint·50KiB journal 한도는 유지합니다. 큰 제외 목록은 명시적으로 거절될 수 있습니다.

새 manifest 가족은 `analytics.publication/1`입니다. [ADR-0014](decisions/0014-publication-record-contract.md)의 필수 필드·정상/음성 shape를
[기록 schema](schemas/analytics-records.schema.json)와 [예제](../tests/fixtures/publication-binding.json)에 함께 둡니다.
`included`·`sources[].item`·`derived_from[].item`은 category와 기존 `key_name`의 16자리 hex를 쓰고 내부 snapshot/TypedRef의 정확한 ID와 구별합니다.
제외 ID는 private 완료 이벤트의 `details.exclusions`에만 남깁니다. 원문이나 내부 identity 알고리즘을 바꾸지 않습니다.

`publication` 이벤트가 커밋 지점입니다. 결과가 불확실하면 journal 잠금 안에서 동일 ID/manifest 해시를 다시 읽습니다.
완료가 확인되면 `binding_recovered`, 없으면 `publication_not_recorded`/`binding=unbound`, 읽지 못하면 `binding=unknown`입니다.
결박 시작 뒤 폴더를 삭제하지 않습니다. 결박 전 실패만 자기 생성 폴더의 동일 inode를 확인해 정리를 시도하며 실패 위치를 보존합니다.
강제 종료 뒤 폴더만 있으면 미완료입니다. 재시도는 새 ID이며 Report의 요청 재시도 계약을 추가하지 않습니다.

`analytics build --list`는 완료 이벤트와 유효 이름의 폴더를 결박 seq 순으로 합칩니다. `recording_status=complete|incomplete` 및 사유
(`not_final`·`no_completion_event`, 또는 unsupported/ambiguous 판정)을 현재 `folder_status=same|changed|missing`과 구별합니다.
읽지 못한 관찰은 `folder_checked=false`와 사유, null 상태로 표시합니다. 같은 renderer가 확인되고 content 해시가 같은 앞 build에만 `same_content_as`를 적습니다.
`analytics_status`의 publication 참조도 정체성의 `reference_state`와 기록/폴더 상태를 나란히 표시합니다.
Workspace의 같은 표시는 [C20](#c20-workspace의-publication-기록과-폴더-관찰-kit-0260-20-pr3)에 있습니다.

`analytics build --verify FOLDER_OR_ZIP`는 manifest/실제 파일·링크·이름·해시를 대조합니다. 원본 프로젝트가 없으면 stdlib Python3.11+로 실행하고
`project_binding_checked=false`, `recording_status=null`을 반환합니다. 프로젝트 안에서는 동일 ID의 유일한 지원 완료 이벤트와도 대조합니다.
환경·캐시·잠금·기록을 만들지 않습니다. 실제 누출 정책의 입력인 원본 제외 목록을 갖지 않으므로 verify는 누출 검사를 다시 수행하는 명령이 아닙니다.

`--zip PATH`와 `--zip-of ID --zip PATH`는 결박된 폴더만 운반하며 받은 경로·resolve 경로가 프로젝트 밖이고 없을 때 배타 생성합니다.
이름 순·1980시각·UTF8 flag·권한·압축 조건을 고정하고 다시 열어 검사합니다. 다른 zlib 판의 압축 bytes 일치는 보장하지 않습니다.
ZIP 실패는 완료 build를 되돌리지 않고 결과가 `ok=false`여도 `recording_status=complete`를 보존하며 종료1입니다. 처리한 중단은130입니다.
ZIP·폴더는 자동 정리/덮어쓰기하지 않습니다. Report·묶음 범위는 아래 D4, 독자 환경의 검증은 D5입니다.

PR3의 남은 한계(구현 리뷰 I7–I9): 기존 프로젝트의 `.gitignore`에 `.analytics/publications/`가 빠져 있어도 build는 경고하지 않습니다.
새 템플릿에는 이 제외가 있으며 기존 프로젝트의 경고는 후속 범위입니다. 프로젝트 안이나 aelix의 `--verify`는 원래 완료 기록과도
대조하므로 받은 ZIP의 바이트만 검사하려면 프로젝트 밖에서 실행해야 합니다(독자 흐름은 PR5·#21에서 조율).
seq를 해석할 수 없는 손작성 publication 완료 줄은 `unsupported` 대신 `record_absent`로 표시될 수 있습니다. 성공으로 판정하지 않으며
표시 사유의 정합화는 후속 범위입니다.

### D4. Report·묶음 범위의 공유본 (kit 0.27.0, #20 PR4)

[공유 build 설계](design/PUBLICATION-BUILD.md) §5.1·§6.2·§7.5·§12.4와 [ADR-0014](decisions/0014-publication-record-contract.md) 결정 4의 구현입니다.
D2의 미리보기와 D3의 build가 같은 경로를 씁니다.

- **선택**: `--report REPORT_ID[@REVISION_ID]`(여러 번)이면 범위는 `reports`, `--scope project --report …`이면 그 버전을 넣은 프로젝트 사본,
  `--collection REPORT_ID@REVISION_ID`이면 묶음 버전과 그 `complete` 구성원의 정확한 버전입니다. REVISION_ID를 빼면 그 Report의 head를 고르고,
  출력의 `scope.reports`에 고른 `report_id@revision_id`를 적습니다. 없는 Report·버전, `--scope reports`만 준 요청, `--collection`과 `--report`·
  `--scope`의 조합, 묶음이 아닌 버전의 `--collection`, 고른 버전의 `--exclude`는 `scope_invalid`입니다. `--exclude`는 `report_id@revision_id`도 받습니다.
- **닫힘**: Report 범위는 프로젝트 제목, 고른 버전, 그 `based_on.refs`의 결박된 대상(정확한 버전)과 그 부속까지입니다. CONTEXT는 Report가
  인용할 때만 들어가며, 사본의 기준 CONTEXT 버전 이름은 띠·manifest에 남고 "(not included in this publication)"을 붙입니다. 고르지 않은 다른
  Report 버전은 인용돼도 `not_included`(`out_of_scope`)이고, 저장 시도(prepared·incomplete)는 버전이 아니라 담지 않습니다.
- **버전 단위로만**: 고른 버전은 모든 파일이 manifest가 기록한 바이트일 때만 담습니다. 다음은 `report_not_shareable`과
  `details.reason`(·`file`)으로 멈춥니다: `not_saved`(저장 시도), Report 판정의 problem(`completion_mismatch` 등), `missing`·`content_changed`,
  `withdrawn`(`--allow-withdrawn` 없이), `format`(PDF·Office·기타 검사할 수 없는 바이트), `scripts`·`remote_resources`(HTML·SVG), `link`(HTML·SVG의
  상대 참조가 그 버전의 파일·id가 아님), `path`(이식할 수 있는 패키지 경로가 아님). 고친 새 Report 버전을 저장해 고르는 것이 길입니다.
  브라우저가 이름으로 다루므로 `.css`·`.html`·`.htm`·`.xhtml`·`.xht`·`.svg` 이름의 파일은 첫 바이트와 관계없이 그 형식으로 검사하고,
  `.xml`·`.xsl`·`.xslt`는 `format`입니다. XML 선언으로 시작하는 HTML도 HTML로 검사합니다. 검사기가 해석하지 못하는 SVG(DOCTYPE 등)는 `inspection_failed`입니다.
  본문·첨부에 사본 밖 대상의 ID·문장·경로가 남으면 D2의 누출 검사대로 `leak_found`입니다.
- **필드**: 제목, `created_at`, 작성 역할, entry, 기준 시점 상태(`current`·`withdrawn`), Version n of N, `based_on`의 `as_of_seq`·
  `context_version`과 참조 판정, summary·purpose·change_reason·content_status(2026-10-26 소유자 결정 OD1)입니다. scope·generation·알 수 없는
  선택 필드·`request_id`·`request_fingerprint`·`previous_revision`은 담지 않습니다. 묶음은 구성원의 member_key·status·reason과
  `n of N complete · 실패 · 미생성`을 보이고(OD2) 구성원별 scope는 담지 않습니다. 구성원 관계는 근거로 세지 않습니다.
- **배치**: `reports/<키>/index.html`(띠, 버전·상태·근거·묶음 표·원본 다운로드), 원본은 `reports/<키>/content/<보존 경로>`(이름 그대로, 링크는
  URL 인코딩), 본문 문서는 주입한 ReportRenderer(kit CLI는 Workspace와 같은 StaticReportRenderer)가 바이트와 `{보존 경로: content/…}`만 받아
  만든 `reports/<키>/preview/report.html`입니다. 그 문서는 사용자 문서처럼 검사하며(스크립트·원격 참조 금지) `allow-scripts` 없는 sandbox
  iframe과 별도 페이지 링크로 엽니다. HTML entry는 검사를 통과한 원본을 같은 iframe으로, SVG·그림 entry는 `<img>`로 보입니다.
  띠는 보고서 중심 사본에 `Report "…" · Version n · saved … · based on records up to eN`을 더하고, 철회 버전은 띠·목록·페이지에 `Withdrawn`을 적습니다.
  고른 버전 뒤에 저장된 버전이 있으면 "A later version existed when this copy was built — not included"입니다(build 때의 관측).
- **기록**: manifest `scope`는 `kind`(`project`·`reports`, 묶음도 `reports`)와 고른 버전마다 `report_id`·`revision_id`·`version`·`state`·
  `manifest_sha256`·`files[{path, sha256, package_path}]`입니다. 완료 이벤트는 고른 버전마다 `report_revision` 참조(`includes`·`declared`·`author`·
  manifest digest)를 더합니다. `--verify`는 고른 파일이 manifest가 기록한 사본인지도 대조합니다. 0.26.0 이하의 kit은 Report 사본의 manifest를
  검사하지 못합니다(`--list`의 폴더 상태가 정확하지 않을 수 있음). writer floor는 바뀌지 않습니다.
- **한계**: 완료 이벤트는 ADR-0014 결정 3대로 사본의 기준 CONTEXT 버전을 `includes` 참조로 남깁니다. Report 범위에서 그 본문이 없어도
  같으며, 이 참조는 사본의 기준을 기록한 것입니다(manifest `included`가 실제 포함을 말함). HTML의 `ping` 속성 주소는 원격 참조로
  세지 않습니다(그림 검사기와 같은 경계). 사본 밖 run의 경로와 같은 이름의 Report 파일(예: 프로젝트의 `outputs/…`를 그대로 담은 Report)은 누출 검사가 멈춥니다. 그 run을
  `based_on`으로 인용하거나 이름을 바꾼 새 버전을 저장합니다. Markdown 본문의 그림은 StaticReportRenderer가 다운로드로만 보입니다. 독자 환경은 D5입니다.

### D5. 독자 환경과 브라우저 (kit 0.28.0, #20 PR5)

[공유 build 설계](design/PUBLICATION-BUILD.md) §7.4·§7.6·§12.6·§12.7과 그 "PR5 구현 구체화"의 구현과 검증입니다. 측정과 M 규모의 수치는
[검증 기록](verification/2026-10-27-issue-20-reader.md)에 있습니다.

- **페이지**: kit 페이지마다 CSP meta(`default-src 'self'`, `connect-src 'none'`, `object-src`·`base-uri`·`form-action 'none'`, script는 `'self'`와 머리
  inline script의 해시, style은 `'self' 'unsafe-inline'`, img는 `'self' data:`)와 `data:` 아이콘이 있습니다(2026-10-27 소유자 결정. kit 0.32.1부터 그 아이콘은 Aelix 마크, [C23](#c23-aelix-마크-kit-0321-204)). 사용자 HTML·
  renderer 문서를 여는 iframe은 `sandbox="allow-same-origin"`이고 `allow-scripts`는 없습니다(같은 결정). 검사기는 sandbox의 다른 값을 거절합니다.
  머리 inline script는 `publication.js`가 실행되지 않았으면 "could not load" 안내를 보입니다. 불러오지 못한 그림·payload·자원은
  "Missing from this copy: <패키지 경로>"로 바뀝니다. 그림 페이지는 만든 run으로, run 페이지는 코드 스냅샷과 입력·출력으로 잇습니다(사본 안의 것만).
- **원본 없는 위치**(세 OS CI): 저장한 사본을 한국어·공백이 든 경로로 옮기고 프로젝트를 지운 뒤 `file://`과 HTTP의 두 단계 하위 경로
  (`/a/b/<publication_id>/`)에서 모든 파일과 모든 페이지의 참조를 따라갑니다. 모든 요청이 그 하위 경로 안에서 200입니다. 자원 해석의 증거이며
  접근 권한의 증거가 아닙니다. ZIP은 Python `zipfile`, Linux·macOS의 `unzip`, macOS의 `ditto -x -k`, Windows의 `Expand-Archive`로 풀어
  파일 바이트와 `--verify`를 대조합니다(한국어 이름 포함).
- **브라우저 E2E**(`tests/test_publication_browser.py`, CI는 Linux 레그의 Chromium): 모든 kit 페이지를 `file://`과 HTTP 하위 경로로 열어 사본
  밖 요청 0·콘솔 오류 0·그림이 불러와짐·plotly가 그려짐, 발견 → 그림 → run → 코드로 이동한 뒤 뒤로 가기로 같은 anchor 복귀, frame의 sandbox,
  JS 꺼짐(띠·목록·"needs JavaScript"), 그림·payload·CSS·`publication.js`를 지운 사본의 안내, Report 본문 frame을 확인합니다. Firefox·WebKit은
  손으로 돌리며(`AELIX_ANALYTICS_TEST_BROWSER=chromium,firefox,webkit`), CI의 판정이 아닙니다.
- **누출 검사**: 포함한 run의 사본 코드 스냅샷 안에서는 같은 스크립트 경로의 run들이 기록한 그림 이름(`script::id`의 id)을 누출로 보지 않습니다.
  스크립트는 자기가 만드는 그림의 이름을 담기 때문입니다. 그림을 만들기 전에 끝난 run의 코드도 같습니다. 사본에 넣지 않은 그 그림(§5.2의
  "그 run의 다른 그림")은 계속 빠지고, 페이지·payload·다른 파일과 다른 스크립트의 코드에서는 그 이름이 여전히 금지입니다(2026-10-27 소유자 결정 두 가지).
  금지 토큰(사본 밖 항목의 ID·이름·경로)이 같은 글 안에서 포함된 항목의 ID(run ID, 그림의 `visualization_id`, Report ID·버전, CONTEXT 버전)
  안에만 나오면 그 ID로 봅니다. 같은 스크립트를 같은 초에 두 번 실행하면 run `X`와 `X-2`가 생기는데, 그동안은 `X-2`만 담은 사본이 멈췄습니다.
  `X`가 따로 나오거나 `<run_id>/<그림>` 같은 키 안에 나오면 여전히 멈춥니다(같은 날 소유자 결정). 두 예외 모두 환경 필드(`session`·`request_id`·
  `env.platform` 등)에는 적용하지 않습니다. 사본 밖 기록의 문장은 포함한 글의 한 줄과 통째로 같을 때만 빠집니다(이전 CONTEXT 버전이 기준 버전과
  같은 줄을 담는 경우). 금지 목록은 정책마다 한 번 정규화해 색인합니다. 판정은 전과 같고 검사 시간이 글 길이에 비례합니다(M fixture의 토큰 9,352개).
- **닫힘**: run이 읽은 가져온 데이터셋은 두 프로필에서 그 run과 함께 들어갑니다(5.3의 "run이 인용한 데이터셋의 이름", evidence는 메타데이터).
  그래서 read 사본에도 run 페이지에 그 데이터셋 이름과 "Attached:" 링크가 보입니다.
- **한계**: 0.27.0 이하의 `--verify`는 0.28.0 사본을 거절합니다(frame의 `sandbox="allow-same-origin"`을 실행 가능한 HTML로 봄). 형식 ID는 그대로입니다.
  `<meta charset>`이 없는 사용자 HTML은 엔진이 다른 인코딩으로 읽을 수 있습니다(사용자 바이트는 바꾸지 않음). iframe 문서가 빠졌는지는
  페이지가 판정하지 못합니다(옆의 대체 글). OS 보관 도구로 연 확인(Windows 탐색기·macOS 보관 유틸리티), Safari·모바일, 실제 다른 독자의 열람은
  CI 밖이며 소유자·#24의 몫입니다.

### D6. 폴더 게시 (kit 0.30.0, #21 PR-2)

[폴더 게시 설계](design/PUBLISH-FOLDER.md) §4·§6·§8의 구현입니다. 결정은 [ADR-0009](decisions/0009-first-publish-target.md)이고, 대상의 판정·표식·channel 규칙과
포트 확장은 kit 0.29.0(PR-1)입니다. channel 페이지의 도착 확인, `--switch-to`, 저장한 대상(`--target`)은 kit 0.31.0의 [D7](#d7-channel-페이지되돌리기저장한-대상-kit-0310-21-pr-3)입니다.

- **명령**: `analytics publish --build <publication_id> --to <폴더> [--channel <이름>] [--reassign-channel]`, `analytics publish --list`. 분석 라이브러리를
  쓰지 않으므로 런처의 Python으로 돕니다(`build --list`와 같음). 출력은 JSON이고 끝에 "Anyone who can open <폴더> can read every version in it."을 stderr에
  적습니다. "team only"라고 쓰지 않으며 권한을 바꾸지 않습니다.
- **순서**: 대상 판정(읽기만) → 결박 조회 → 시작 기록 → 대상 폴더·잠금(30초) → 다시 판정 → 표식 → 관리 디렉터리 → 이전 흔적 → 전송 → 확인 → 확정 →
  최종 확인 → 전환 → 정리 → receipt. 판정에서 거절되거나 결박이 없으면(`not_bound`) 대상과 기록을 바꾸지 않고 끝납니다. 그 뒤의 모든 끝은 receipt와
  짝을 이룹니다.
- **대조**: 결박(`publication` 이벤트)과 `verify_package(binding=)`, manifest의 ID로 합니다. 전송은 결박과 같은 manifest 바이트가 적은 파일만 링크를 따라가지
  않고 `.staging/<attempt_id>/`에 복사합니다. build 폴더의 manifest가 바뀌었으면 `build_changed`, 다른 파일이 바뀌었으면 확인에서 멈춥니다.
- **버전**: `rename_dir_new`로 확정하고 옮긴 위치에서 다시 대조합니다. 같은 ID의 버전이 이미 있으면 대조해 맞으면 재사용(`steps.transfer: reused`),
  다르면 `version_differs`로 그대로 둡니다. 버전을 고치거나 지우지 않습니다.
- **전환**: `latest.json`이 없거나 이 build의 결박 seq가 지금 최신보다 클 때만 바꿉니다(`not_newer`). 시작할 때 본 최신과 다르면 `superseded`입니다.
  `latest.json` → channel 페이지 순서로 교체하고 각 포인터의 상태(`old`·`new`·`other`·`missing`·`unknown`)를 receipt에 적습니다. 교체 뒤 다시 읽은
  `latest.json`이 다른 게시의 버전이면 그 버전을 페이지에 그리지 않고 `superseded`입니다. 두 포인터가 다르면(앞 시도가 그 사이에 멈춤) `not_newer`로 끝나는
  다음 게시가 `latest.json`이 가리키는 버전을 이 프로젝트의 결박(없으면 history의 `package_sha256`)으로 대조한 뒤에만 페이지를 다시 그리고 그 결과를
  `observations.channel_page_repair`에 적습니다. channel 페이지가 최신 버전으로 옮기는 규칙은 D7입니다.
- **build 읽기**: build 폴더 아래 어느 단계의 링크도 따라가지 않습니다(POSIX는 디렉터리 기준 열기, Windows는 단계마다 확인). receipt의 `refs`는 시작 기록과
  같습니다. 줄 상한을 넘으면 목록(`failure.paths`·`observations`의 목록·`access.posix.blocked`·`reports`)을 20 → 5 → 0개로 줄이고 처음 개수를 남깁니다.
- **channel**: 지정하지 않으면 이 프로젝트의 channel, 없으면 제목의 slug(없으면 `project-<project_id 앞 8자>`)입니다. 다른 프로젝트의 channel은
  `--reassign-channel`로만 넘겨받고 receipt에 이전 소유자를 적습니다. publisher가 쓰지 않은 파일이 있는 channel은 넘겨받지 않습니다(`channel_owned`).
- **기록**: 시작 기록 `publish_attempt`와 `publish_receipt`(필드는 설계 §6, schema의 `publish_attempt_details`·`publish_receipt_details`). 첫 기록 전에 표식의
  `min_writer_version`을 0.30.0으로 올리므로 0.29.0 이하 kit은 그 프로젝트에 쓰지 못합니다. 두 kind는 게시 계열이라 공유 사본에 들어가지 않고
  `content_seq`를 늘리지 않으며(필드를 갖춘 줄만. 필드가 빠진 줄은 정상 이벤트가 아니어서 셉니다), 그 `details`의 절대 경로와 `file://` URL은 뒤의 build가
  금지 값으로 씁니다. 결과는 `published`·`not_newer`·`superseded`·
  `failed`·`interrupted`·`unknown`이고, 단계 가운데 하나라도 `unknown`이면 `unknown`입니다. 이 kit이 이해하는 `analytics.event/2` 줄만 결과로 읽습니다.
- **결과가 기록되지 않은 시도**: 시작 기록만 있는 시도는 성공으로 읽지 않습니다(`--list`의 `recording_status: incomplete`, Workspace Timeline의 "Publish
  result not recorded"). 같은 대상의 다음 게시가 그 흔적(소유 기록·staging·버전·포인터)을 한 번 receipt에 적고, 이전 기록은 고치지 않습니다. receipt를
  쓰지 못하면 대상의 주소와 `receipt_not_recorded`를 함께 내고 실패로 끝납니다.
- **정리**: 자기 소유 기록과 staging, 이름에 자기 `attempt_id`가 든 임시 파일은 끝날 때 지웁니다. 다른 시도의 것(channel 폴더의 임시 파일 포함)은
  기기·호스트·사용자(해시)가 모두 같고 그 프로세스가 끝났거나, 24시간 넘게 갱신이 없을 때만 지웁니다. 전환이 끝난 뒤(접근 관찰·정리)의 중단·오류는
  결과를 바꾸지 않고 `observations.after_switch`에 적습니다.
- **channel 순서**: `--reassign-channel`로 다른 프로젝트의 channel을 넘겨받을 때만 build 순서를 비교하지 않습니다. 자기 channel에서는 그 옵션이 있어도
  더 오래된 build는 `not_newer`입니다. 잘못된 `--channel` 이름은 시작 기록 전에 거절합니다.
- **한계**: 동시 게시의 순서, 네트워크 잠금, 동기화 폴더의 전파는 보장하지 않습니다(G). 링크·플래그 있는 rename이 둘 다 없는 볼륨(exFAT 등)에는 새 대상을
  만들지 못합니다. 실제 다른 독자의 열람은 #24입니다.

### D7. channel 페이지·되돌리기·저장한 대상 (kit 0.31.0, #21 PR-3)

[폴더 게시 설계](design/PUBLISH-FOLDER.md) §7·§8·§9.2·§9.3의 구현입니다. 게시의 단계·기록은 D6 그대로입니다.

- **명령**: `analytics publish --switch-to <publication_id> (--to <폴더> | --target <이름>) [--channel <이름>]`,
  `analytics publish --save-target <이름> --to <폴더>`, `analytics publish --list [--to <폴더> | --target <이름>]`. `--build`도 `--to` 대신
  `--target`을 받습니다. `--switch-to`는 `--reassign-channel`을 받지 않습니다(`publish_input_invalid`).
- **channel 페이지**: kit이 그리는 정적 HTML이고 스크립트는 kit의 것 하나뿐입니다(CSP의 `script-src`가 그 해시). 최신 버전의 entry(`index.html`)가 직접
  불러오는 스타일시트와 이미지 가운데 그 버전의 manifest에 있는 파일을 불러 보고(스타일시트는 `media="not all"`이라 이 페이지에 적용되지 않음), 모두
  `load`이면 `location.replace`로 그 버전에 옮깁니다. 하나라도 `error`이거나 15초 안에 답이 없거나 그런 파일이 없으면 옮기지 않고 "The newest
  version may not have fully arrived on this device."와 이전 버전 링크를 보입니다. 최신 버전의 스크립트를 이 페이지에서 실행하지 않고 네트워크 API를
  쓰지 않습니다. 스크립트가 꺼진 독자는 `<noscript>`의 meta refresh로 옮깁니다. 버전 목록은 이웃 버전과 `renderer`·`content_sha256`이 같으면
  "same content"라고 적고, 가리키는 버전이 가장 새 build가 아니면 "This channel points to an older build, chosen by switching."을 보입니다.
  확인하는 자원 종류는 Chromium·Firefox·WebKit × `file://`·HTTP 하위 경로에서 잰 것입니다(파일이 있으면 `load`, 없으면 `error`). 파일이 있는지만 보고
  내용이 다 왔는지는 보지 않습니다(G).
- **되돌리기**: `--switch-to`(값은 `publication_id` 형식이어야 함)는 파일을 옮기지 않고 대상에 있는 그 버전을 그 자리에서 대조한 뒤 전환만 합니다. 이 프로젝트에 그 build의 결박이 있으면
  결박으로, 없으면(다른 기기의 사본) channel history의 `package_sha256`과 manifest의 ID로 대조합니다(receipt `binding: channel_history`, 참조
  `basis: declared`). 둘 다 있는데 다르면 시작 기록 전에 거절합니다(`version_differs`). 고를 수 있는 것은 이 프로젝트 channel의 history에 있는 버전이나
  결박이 있고 대상에 확정된 버전이고, 그 밖은 시작 기록 전에 `not_bound`·`not_on_target`입니다. build 순서는 비교하지 않고, 시작한 뒤 다른 게시가 최신을
  바꿨으면 `superseded`입니다. receipt는 `action: switch`이고(글은 "Switched <대상> to <id>"), `transfer`·`check`·`commit`은 `not_started`, `final_check`가 그 대조입니다. 그 뒤
  이 프로젝트의 더 새 build를 게시하면 channel은 다시 앞으로 갑니다(되돌리기는 고정이 아님). 넘겨받은 channel에서 history에 남은 다른 프로젝트의
  버전으로 되돌렸다면 build 순서를 비교할 수 없어 다음 게시는 `not_newer`입니다(설계 8절). 그때는 이 프로젝트의 버전으로 먼저 되돌립니다.
- **저장한 대상**: `--save-target`은 폴더를 판정만 하고(대상에 아무것도 만들지 않음) `.analytics/publish-targets.json`(`analytics.publish_targets/1`,
  `targets`: 이름 → 절대 경로)에 적습니다. 프로젝트의 `.gitignore`에 `.analytics/publish-targets.json` 줄이 없으면 저장하지 않습니다(`targets_not_ignored`).
  kit 0.31.0이 만든 프로젝트에는 그 줄이 있고, 이전 프로젝트와 전환한 프로젝트에는 사람이 더합니다. 이름은 영문자·숫자로 시작하는 64자까지의
  영문자·숫자·`.`·`_`·`-`입니다. 그 줄 뒤에 `!`로 되돌리는 줄이 있으면 저장하지 않습니다. 없는 이름은 `target_unknown`, 읽을 수 없는 파일은
  `saved_targets_invalid`입니다(`--list`는 시도를 보이고 그 오류를 `saved_targets_error`에 적습니다). 저장한 폴더와 그 실제 위치(링크를 푼 것)는
  게시에 쓰지 않았어도 뒤의 build가 공유 사본의 금지 값으로 씁니다. 그 파일을 읽을 수 없으면 build는 멈추지 않고 저장한 폴더를 금지 값에 넣지
  않습니다(게시한 폴더는 게시 기록에서 따로 금지 값이 됩니다).
- **다른 계정의 읽기(설계 9.2)**: receipt의 `access.posix`는 대상까지의 폴더와 버전 아래의 group·other 권한 비트를 관찰합니다(`others_can_read`·
  `blocked`, `group_can_read`·`group_blocked`). other가 읽지 못해 보이면 결과에 경고 `others_cannot_read`를 더하고 stderr에 적습니다. 권한을 바꾸지
  않고, Windows의 ACL은 읽지 않습니다(`windows_acl: not_checked`).
- **목록**: `--list`는 저장한 대상(`saved_targets`)과, 폴더나 이름을 주면 그 대상의 channel(이름·소유 상태·`latest`·history)을 함께 보입니다. 대상을
  바꾸지 않습니다. 시도의 행에는 시작 기록의 `channel`이 있습니다.
- **결과가 기록되지 않은 시도의 흔적**: 그 시도의 포인터는 시작 기록이 적은 channel에서, 적지 않았으면 이 프로젝트의 channel마다 찾습니다.
