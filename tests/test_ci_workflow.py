"""The repository CI and the contributing guide name the same commands and pins (Issue #22).

.github/workflows/ci.yml is read as text: the repository has no YAML library, and what drifts is a
string inside a command. Only commands count: each step's `run:` value and the lines of the guide's
```sh blocks, a `#` comment dropped, so a command commented out is a command gone. What this keeps the
same:

- the pytest and pytest-timeout the isolated legs install (`--with pytest==…`) and the ones uv.lock
  holds, so updating the lock cannot leave those legs on other versions, and the guide's commands;
- the aelix version: one in every leg, the same in the guide's and the READMEs' commands (English and
  Korean, Issue #209) and in every other command of theirs and the user guide's that installs aelix,
  inline ones included (Issue #221). The model harness and the human run keep their own aelix, one
  version in both, and name the three packages a pre-release aelix pins (Issue #219);
- the aelix legs: every test module that skips itself without aelix (a module-level
  `pytest.importorskip("aelix_coding_agent")`) is in both legs, and the guide's command runs the same
  files. A module left out runs nowhere: the development environment has no aelix, so it skips there
  too (tests/test_checkpoint_extension.py was left out until #22). The legs are CPython 3.12 and 3.11,
  each isolated from the checkout's environment (`--isolated --no-project`) with the thread timeout;
- the uv version every setup-uv step sets up, and the one the guide names;
- the operating systems: every job's matrix is the three the guide's table names, with no `include:`
  or `exclude:`, and pull requests trigger on opened, synchronize and reopened only;
- the required checks the guide names (the main ruleset's) are the names the jobs report, every job's:
  a renamed job would leave a required check waiting forever, and a new job would not be required;
- the guide's verification commands are the CI's: each is a step's command, give or take the reporting
  options (`--output`, `--junitxml`, `--basetemp`, `-ra`) and the environment it sets.
"""
import ast
import importlib.util
import re
import shlex
import sys
import tomllib
from pathlib import Path

PACK = Path(__file__).resolve().parents[1]
WORKFLOW = (PACK / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
GUIDE = (PACK / "CONTRIBUTING.md").read_text(encoding="utf-8")
READMES = [(PACK / rel).read_text(encoding="utf-8") for rel in ("README.md", "README.ko.md")]


def locked(name: str) -> str:
    lock = tomllib.loads((PACK / "uv.lock").read_text(encoding="utf-8"))
    versions = {package["version"] for package in lock["package"] if package["name"] == name}
    assert len(versions) == 1, (name, versions)
    return versions.pop()


def uncommented(command: str) -> str:
    return "" if command.lstrip().startswith("#") else re.sub(r"\s+#.*$", "", command).strip()


def commands(markdown: str) -> list[str]:
    """The shell commands of a document's ```sh blocks, a line continued with `\\` joined to the next."""
    out = []
    for block in re.findall(r"```sh\n(.*?)```", markdown, re.S):
        out += [uncommented(line) for line in block.replace("\\\n", " ").splitlines()]
    return [command for command in out if command]


def workflow_commands() -> list[str]:
    """Every step's `run:` value: the one line, or each line of a `|` block (indented past `run:`)."""
    out, block = [], None
    for line in WORKFLOW.splitlines():
        if block is not None and (not line.strip() or len(line) - len(line.lstrip()) > block):
            out.append(line)
            continue
        block = None
        found = re.match(r"^(\s*(?:- )?)run: (.*)$", line)
        if found and found.group(2).strip() in ("|", ">"):
            block = len(found.group(1))
        elif found:
            out.append(found.group(2))
    return [command for command in map(uncommented, out) if command]


RUN = "\n".join(workflow_commands())
CODE = "\n".join(line for line in WORKFLOW.splitlines() if not line.lstrip().startswith("#"))


def listed_tests(command: str) -> set[str]:
    return {word for word in command.split() if re.fullmatch(r"tests/test_\w+\.py", word)}


def aelix_legs(lines: list[str]) -> list[str]:
    return [line for line in lines if "--with aelix==" in line and "-m pytest" in line]


ISOLATED = ("--isolated", "--no-project", "-p no:cacheprovider", "--timeout-method=thread")


def needs_aelix() -> set[str]:
    out = set()
    for path in sorted((PACK / "tests").glob("test_*.py")):
        for node in ast.parse(path.read_text(encoding="utf-8")).body:
            call = node.value if isinstance(node, (ast.Expr, ast.Assign, ast.AnnAssign)) else None
            if (isinstance(call, ast.Call) and ast.unparse(call.func) == "pytest.importorskip" and call.args
                    and isinstance(call.args[0], ast.Constant) and str(call.args[0].value).startswith("aelix")):
                out.add(f"tests/{path.name}")
    return out


def test_the_isolated_legs_install_the_locked_pytest():
    for name in ("pytest", "pytest-timeout"):
        pin = rf"--with {re.escape(name)}==([^\s`]+)"
        assert set(re.findall(pin, RUN)) == {locked(name)}, name
        assert set(re.findall(pin, GUIDE)) == {locked(name)}, name


def test_one_aelix_version_in_the_ci_the_guide_and_the_readme():
    pins = set(re.findall(r"aelix==([^\s`]+)", RUN))
    assert len(pins) == 1, pins
    assert set(re.findall(r"aelix==([^\s`]+)", "\n".join(commands(GUIDE)))) == pins
    for readme in READMES:
        assert set(re.findall(r"aelix==([^\s`]+)", "\n".join(commands(readme)))) == pins


USER_GUIDE = (PACK / "docs" / "USER-GUIDE.md").read_text(encoding="utf-8")
# A pre-release aelix pins these three to its own version. Once they have final releases (0.1.0,
# 2026-11-25), uv before 0.12 takes that pre-release only for a requirement named on its command line,
# so a command that installs aelix 0.1.0b2 without them finds no solution (Issue #219).
AELIX_PARTS = ("aelix-agent-core", "aelix-ai", "aelix-coding-agent")
# uv's options that take a value as the next word (`--opt value`; `--opt=value` is one word).
VALUED = {"--with", "--with-executables-from", "--with-requirements", "--with-editable", "--python", "-p",
          "--from", "--index", "--default-index", "--index-url", "--extra-index-url", "--python-platform", "-w"}
REQUIREMENT = re.compile(r"([A-Za-z0-9][A-Za-z0-9._-]*)(?:\[([A-Za-z0-9_,-]+)\])?(?:==(\S+))?")


def inline_commands(markdown: str) -> list[str]:
    """A document's inline code that is a uv command (`uv …`), as a table cell or a sentence has it."""
    return re.findall(r"`(uv [^`]+)`", markdown)


def uv_requirements(command: str) -> list[tuple[str, frozenset, str | None]]:
    """The requirements a uv command installs, read as uv reads it, each (name, extras, `==` version or
    None): `uv tool install`'s package and its `--with`s, `uv run`'s `--with`s up to the program it
    starts, `uv pip install`'s packages. Any other command (`uv tool upgrade aelix`) installs none."""
    words = shlex.split(command)
    if words[1:3] in (["tool", "install"], ["pip", "install"]):
        n, packages = 3, (1 if words[2:3] == ["install"] and words[1] == "tool" else len(words))
    elif words[1:2] == ["run"]:
        n, packages = 2, 0
    else:
        return []
    if words[:1] != ["uv"]:
        return []
    found = []
    while n < len(words):
        option, equals, value = words[n].partition("=")
        if words[n].startswith("-"):
            if not equals and option in VALUED:
                n += 1
                value = words[n] if n < len(words) else ""
            if option == "--with":
                found.append(value)
        elif packages:
            found.append(words[n])
            packages -= 1
        else:
            break  # uv run's program: what follows is its own
        n += 1
    out = []
    for word in found:
        match = REQUIREMENT.fullmatch(word)
        if match:
            out.append((match.group(1).lower(), frozenset(filter(None, (match.group(2) or "").split(","))),
                        match.group(3)))
    return out


def aelix_requirements(command: str) -> tuple[str | None, frozenset, dict] | None:
    """The aelix a uv command installs — its version (None when not pinned) and extras — and the other
    requirements it names, {name: version}. None for a command that installs no aelix."""
    requirements = uv_requirements(command)
    aelix = [(extras, version) for name, extras, version in requirements if name == "aelix"]
    if not aelix:
        return None
    [(extras, version)] = aelix
    return version, extras, {name: v for name, _, v in requirements if name != "aelix"}


def tool(name: str):
    spec = importlib.util.spec_from_file_location(f"ci_{name}", PACK / "tools" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # dataclasses look their module up there
    spec.loader.exec_module(module)
    return module


def test_every_aelix_command_installs_the_ci_s_aelix():
    """Each CI step, and each ```sh line and inline `uv …` of the guide, the READMEs and the user
    guide, that installs aelix installs the one version the CI's legs run, the supported host (Issue
    #221), with no package of aelix's family at another version beside it. A person's line in the
    READMEs and the user guide installs aelix's [tui] extra, its interactive screen. docs/SUPPORT.md is
    left out: its rows quote the commands of past evidence."""
    [pin] = set(re.findall(r"aelix==([^\s`]+)", RUN))
    sources = {"ci.yml": workflow_commands(),
               "tests/test_packaging.py": [shlex.join(["uv", "tool", "install", packaging_aelix()])]}
    for name, text in (("CONTRIBUTING.md", GUIDE), ("README.md", READMES[0]), ("README.ko.md", READMES[1]),
                       ("docs/USER-GUIDE.md", USER_GUIDE)):
        sources[name] = commands(text) + inline_commands(text)
    for source, lines in sources.items():
        found = {line: requirements for line in lines if (requirements := aelix_requirements(line))}
        assert found, source
        for line, (version, extras, others) in found.items():
            assert version == pin, (source, line)
            other = {name: v for name, v in others.items() if name in AELIX_PARTS and v != pin}
            assert not other, (source, other, line)
            if source in ("README.md", "README.ko.md", "docs/USER-GUIDE.md") and line.startswith("uv tool install"):
                assert "tui" in extras, (source, line)


def packaging_aelix() -> str:
    """tests/test_packaging.py's AELIX, the requirement its end-to-end installs (and SUPPORT's rows) use."""
    tree = ast.parse((PACK / "tests" / "test_packaging.py").read_text(encoding="utf-8"))
    values = {node.targets[0].id: node.value for node in tree.body
              if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)}
    return f"aelix=={ast.literal_eval(values['AELIX_VERSION'])}"


def test_the_model_harness_names_what_its_aelix_pins():
    """The model harness and the human run keep their own aelix, the condition of the measurements
    recorded with them (Issue #221): one version in both, and, for a pre-release, the three packages it
    pins at that version among the options uv reads. The harness's dry run skips, not fails, when uv
    cannot resolve its command (tests/test_model_eval.py), so the CI would not show a missing one."""
    model_eval, human_e2e = tool("model_eval"), tool("human_e2e")
    lines = [shlex.join(model_eval.AELIX_COMMAND), shlex.join(model_eval.AELIX_PYTHON),
             shlex.join(["uv", "tool", "install", *human_e2e.WITH_AELIX])]
    for line in lines:
        version, _, others = aelix_requirements(line)
        assert version == model_eval.AELIX_VERSION, line
        if re.search(r"\d(a|b|rc)\d", version):  # a pre-release (PEP 440): 0.1.0b2, 1.0rc1; not 0.1.1.post1
            missing = {part for part in AELIX_PARTS if others.get(part) != version}
            assert not missing, (sorted(missing), line)


def test_the_aelix_check_reads_commands_as_uv_does():
    pins = " ".join(f"--with {part}==0.1.0b2" for part in AELIX_PARTS)
    want = {part: "0.1.0b2" for part in AELIX_PARTS}
    assert aelix_requirements(f"uv run --isolated --with aelix==0.1.0b2 {pins} python x.py") == (
        "0.1.0b2", frozenset(), want)
    # A family pin before aelix counts too; one after `uv run`'s program is the program's argument.
    assert aelix_requirements(f"uv run {pins} --with aelix==0.1.0b2 aelix")[2] == want
    assert aelix_requirements(f"uv run --with aelix==0.1.0b2 aelix {pins}")[2] == {}
    assert aelix_requirements(f"uv tool install --python 3.12 aelix==0.1.0b2 {pins} --with w.whl")[2] == {
        **want, "w.whl": None}
    assert aelix_requirements("uv run --with=aelix==0.1.1 python") == ("0.1.1", frozenset(), {})
    assert aelix_requirements('uv tool install --python 3.12 "aelix[tui]==0.1.1" --with aelix-analytics') == (
        "0.1.1", frozenset({"tui"}), {"aelix-analytics": None})
    # Unpinned, a family package at another version, a near version: each is seen as it is.
    assert aelix_requirements("uv tool install --python 3.12 aelix --with aelix-analytics")[0] is None
    assert aelix_requirements("uv tool install aelix==0.1.1 --with aelix-ai==0.1.0b2")[2] == {"aelix-ai": "0.1.0b2"}
    assert aelix_requirements("uv run --with aelix==0.1.0b2 --with aelix-ai==0.1.0b20 python")[2] == {
        "aelix-ai": "0.1.0b20"}
    # Commands that install no aelix.
    for line in ("uv tool install --python 3.12 aelix-analytics", "uv run --with aelix-ai==0.1.1 python",
                 "uv tool upgrade aelix", "uv tool uninstall aelix", "uv run --with pytest aelix"):
        assert aelix_requirements(line) is None, line


def test_every_module_that_needs_aelix_runs_in_the_aelix_legs():
    wanted = needs_aelix()
    assert "tests/test_checkpoint_extension.py" in wanted, wanted
    legs = aelix_legs(workflow_commands())
    assert sorted(re.search(r"--python (\S+)", leg).group(1) for leg in legs) == ["3.11", "3.12"], legs
    guide = aelix_legs(commands(GUIDE)) + [leg for readme in READMES for leg in aelix_legs(commands(readme))]
    assert len(guide) == 3, guide  # the guide's command and each README's
    for leg in legs + guide:
        files = listed_tests(leg)
        assert files == wanted, sorted(files ^ wanted)
        assert all((PACK / file).is_file() for file in files), files
        assert all(option in leg for option in ISOLATED), leg


def test_the_guide_names_the_uv_the_jobs_set_up():
    lines = WORKFLOW.splitlines()
    steps = [n for n, line in enumerate(lines) if "uses: astral-sh/setup-uv@" in line]
    assert len(steps) == 2, steps  # lint and platform
    versions = []
    for n in steps:  # the step's own `with:`: the lines up to the next step
        step = []
        for line in lines[n + 1:]:
            if line.lstrip().startswith("- "):
                break
            step.append(line)
        version = re.search(r"^\s+version: [\"']?([\d.]+)[\"']?\s*$", "\n".join(step), re.M)
        assert version, ("a setup-uv step without a pinned version", lines[n])
        versions.append(version.group(1))
    assert len(set(versions)) == 1, versions
    assert set(re.findall(r"uv `([\d.]+)`", GUIDE)) == set(versions)


def test_every_job_runs_on_the_three_systems_the_guide_names():
    matrices = re.findall(r"^\s+os: \[(.*)\]$", WORKFLOW, re.M)
    assert len(matrices) == 2, matrices  # platform and floor
    systems = {tuple(word.strip() for word in matrix.split(",")) for matrix in matrices}
    assert systems == {("ubuntu-24.04", "windows-2025", "macos-26")}, systems
    assert not re.search(r"^\s+(include|exclude):", CODE, re.M)
    assert re.search(r"pull_request:\n\s+types: \[(.*)\]", CODE).group(1) == "opened, synchronize, reopened"
    for system in ("ubuntu-24.04", "windows-2025", "macos-26"):
        assert f"`{system}`" in GUIDE, system


def job_names() -> set[str]:
    """The check names the jobs report: each job's `name:`, a matrix's systems put in for `matrix.os`."""
    systems = re.search(r"^\s+os: \[(.*)\]$", CODE, re.M).group(1).split(", ")
    names = set()
    for name in re.findall(r"^    name: (.+)$", CODE, re.M):
        names |= {name.replace("${{ matrix.os }}", system) for system in systems} if "matrix.os" in name else {name}
    return names


def test_the_required_checks_the_guide_names_are_names_the_jobs_report():
    rules = GUIDE[GUIDE.index("- main은 ruleset `main`"):]
    rules = rules[:rules.index("\n- ", 1)]
    named = set(re.findall(r"`((?:lint|platform|floor) · [^`]+)`", rules))
    assert named == job_names(), sorted(named ^ job_names())  # every job is a required check


REPORTING = ("--output", "--junitxml", "--basetemp")


def words(command: str) -> list[str]:
    """A command's words, the variables it sets, the reporting options and their values left out."""
    out, skip = [], False
    for word in command.split():
        if skip or re.fullmatch(r"[A-Z_]+=\S*", word):
            skip = False
            continue
        if word in REPORTING:
            skip = True
            continue
        out.append("python" if word == "python3.11" else word)
    return [word for word in out if word != "-ra"]


# The tools the CI's steps run; the guide's other commands (the evaluation fixtures, the model harness)
# are local tools of their own sections.
CI_TOOLS = ("uv sync", "pytest", "ruff check", "tools/check_docs.py", "tools/platform_smoke.py", "tools/usage_report.py")


def test_the_guides_verification_commands_are_the_cis():
    section = GUIDE[GUIDE.index("## 현재 개발 검증"):GUIDE.index("### 저장소 CI")]
    steps = [set(words(command)) for command in workflow_commands()]
    checked = 0
    for command in commands(section):
        if not any(tool in command for tool in CI_TOOLS) or "--tokenizer" in command:
            continue  # counting tokens with a downloaded tokenizer: a local measurement, not a CI step
        assert any(set(words(command)) <= step for step in steps), command
        checked += 1
    assert checked >= 9, checked
    assert 'AELIX_ANALYTICS_TEST_INSTALL: "1"' in CODE  # the guide's AELIX_ANALYTICS_TEST_INSTALL=1
