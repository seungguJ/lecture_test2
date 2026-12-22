"""기능 · 테스트 ID 검사: 테스트 위 주석 두 줄 ↔ 매핑표(notes/FEATURE_MAP.md) ↔ 함수 이름.

규칙은 CLAUDE.md 「이름 규칙」의 「기능 · 테스트 ID」에 있다. Django 없이 글자만 읽는다.
"""

import re
from pathlib import Path

APP = Path(__file__).resolve().parents[2]
MAP_PATH = APP / "notes" / "FEATURE_MAP.md"
# 검사 도구 자신의 테스트는 ID를 붙이는 대상이 아니다
EXCLUDED = {"test_ids.py", "test_2_ids.py", "test_3_ids.py"}

DOMAINS = "CATALOG|PRICING|PICKUP|COMMON"
TYPES = "FUNC|REG|INT|PERF"
TEST_ID = rf"T-(?:{DOMAINS})-\d{{3}}-(?:{TYPES})-\d{{3}}"
FEATURE_ID = rf"F-(?:{DOMAINS})-\d{{3}}"

DEF_LINE = re.compile(r"^\s*(?:async\s+)?def (test_\w+)\(")
FEATURE_LINE = re.compile(rf"^\s*# 기능: (.+) \(([A-Z]+\d*|번호 없음)\) · ({FEATURE_ID}) · ({TEST_ID})\s*$")
CASE_LINE = re.compile(r"^\s*# 경우: (.+→.+?)\s*$")
MAP_ENTRY = re.compile(rf"^({TEST_ID}) → (test_\w+) \((.+)\)$")
# test_r4_… → R4, test_ok_… → OK, test_prio_… → PRIO. 그 밖(test_pages_open)은 번호가 없다
NAME_NUMBER = re.compile(r"^test_([a-z]+\d+|ok|prio)_")


def parse_tests(files):
    """{파일 이름: 소스} → (테스트 목록, 오류 목록)."""
    tests, errors = [], []
    for path, source in files.items():
        lines = source.splitlines()
        for index, line in enumerate(lines):
            found = DEF_LINE.match(line)
            if not found:
                continue
            name = found.group(1)
            where = f"{path}::{name}"
            feature = FEATURE_LINE.match(lines[index - 2]) if index >= 2 else None
            case = CASE_LINE.match(lines[index - 1]) if index >= 1 else None
            if not feature:
                errors.append(f"{where}: 함수 두 줄 위에 「# 기능:」 줄이 없거나 꼴이 다르다")
            if not case:
                errors.append(f"{where}: 함수 바로 위에 「# 경우: 입력 → 정답」 줄이 없다")
            if not (feature and case):
                continue
            text, number, feature_id, test_id = feature.groups()
            expected = NAME_NUMBER.match(name)
            expected = expected.group(1).upper() if expected else "번호 없음"
            if number != expected:
                errors.append(f"{where}: 주석 번호 {number}가 함수 이름의 번호({expected})와 다르다")
            if not test_id.startswith("T-" + feature_id[2:] + "-"):
                errors.append(f"{where}: {test_id}가 기능 {feature_id}의 테스트 ID가 아니다")
            tests.append({"where": where, "name": name, "feature": text, "number": number,
                          "feature_id": feature_id, "test_id": test_id, "case": case.group(1)})
    return tests, errors


def parse_map(text):
    """매핑표 → ({테스트 ID: 항목}, 오류 목록)."""
    entries, errors, features = {}, [], set()
    for line in text.splitlines():
        if not re.match(r"^\|\s*F-", line):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) != 7 or not re.fullmatch(FEATURE_ID, cells[0]):
            errors.append(f"매핑: 칸이 7개가 아니거나 기능 ID 꼴이 다르다: {line[:60]}")
            continue
        feature_id, feature, number, _, _, _, tests = cells
        if feature_id in features:
            errors.append(f"매핑: 기능 ID {feature_id}가 두 번 있다")
        features.add(feature_id)
        for item in filter(None, (part.strip() for part in tests.split("<br>"))):
            found = MAP_ENTRY.match(item)
            if not found:
                errors.append(f"매핑 {feature_id}: 「ID → 이름 (경우 → 정답)」 꼴이 아니다: {item[:60]}")
                continue
            test_id, name, case = found.groups()
            if "→" not in case:
                errors.append(f"매핑 {test_id}: 괄호 안에 「경우 → 정답」이 없다")
            if test_id in entries:
                errors.append(f"매핑: 테스트 ID {test_id}가 두 번 있다")
            entries[test_id] = {"name": name, "case": case, "feature_id": feature_id,
                                "feature": feature, "number": number}
    return entries, errors


def check(files, map_text):
    """어긋남을 한 줄씩 돌려준다. 빈 목록이면 통과."""
    tests, errors = parse_tests(files)
    entries, map_errors = parse_map(map_text)
    errors += map_errors
    seen = set()
    for test in tests:
        test_id, where = test["test_id"], test["where"]
        if test_id in seen:
            errors.append(f"{where}: 테스트 ID {test_id}를 다른 테스트도 쓴다")
        seen.add(test_id)
        entry = entries.get(test_id)
        if entry is None:
            errors.append(f"{where}: {test_id}가 매핑에 없다")
            continue
        for key, label in [("name", "함수 이름"), ("case", "경우"), ("feature_id", "기능 ID"),
                           ("feature", "기능 이름"), ("number", "번호")]:
            if test[key] != entry[key]:
                errors.append(f"{where}: {label}이(가) 매핑과 다르다(주석 「{test[key]}」, 매핑 「{entry[key]}」)")
    for test_id in entries.keys() - seen:
        errors.append(f"매핑: {test_id}({entries[test_id]['name']})를 주석에 단 테스트가 없다")
    return errors


def test_files():
    """저장소의 테스트 파일 {앱 폴더 기준 경로: 소스}."""
    return {path.relative_to(APP).as_posix(): path.read_text(encoding="utf-8")
            for path in sorted(APP.glob("*/tests/test_*.py")) if path.name not in EXCLUDED}


def check_repository():
    return check(test_files(), MAP_PATH.read_text(encoding="utf-8"))


def problem_tests(problem):
    """문제 하나의 테스트 파일(test_N_features · test_N_problem) → (테스트 목록, 주석 오류 목록)."""
    prefix = f"test_{problem}_"
    return parse_tests({path: source for path, source in test_files().items()
                        if path.rsplit("/", 1)[-1].startswith(prefix)})


def problem_map_errors(problem):
    """문제 하나의 테스트 주석과 매핑표가 어긋나는 곳(끊어진 참조 · 중복 포함)."""
    prefix = f"test_{problem}_"
    files = {path: source for path, source in test_files().items() if path.rsplit("/", 1)[-1].startswith(prefix)}
    used = {test["feature_id"] for test in parse_tests(files)[0]}
    text = MAP_PATH.read_text(encoding="utf-8")
    # 「문제 N」 표 전체 + 이 문제의 테스트가 가리키는 「공통」 행
    common = [line for line in _section(text, "## 공통").splitlines() if any(f"| {i} |" in line for i in used)]
    return check(files, "\n".join([_section(text, f"## 문제 {problem} "), *common]))


def _section(text, heading):
    return text.split(heading)[1].split("\n## ")[0]


def problem_features_without_tests(problem):
    """매핑의 「문제 N」 표와 체크리스트(keep-N.md)에 있는 기능 ID 중 테스트가 없는 것."""
    section = _section(MAP_PATH.read_text(encoding="utf-8"), f"## 문제 {problem} ")
    keep = (APP / "notes" / f"keep-{problem}.md").read_text(encoding="utf-8")
    wanted = set(re.findall(rf"^\| ({FEATURE_ID}) \|", section, flags=re.M))
    wanted |= set(re.findall(rf"^\s*- (?:★ )?({FEATURE_ID}) ", keep, flags=re.M))
    tests, _ = problem_tests(problem)
    return sorted(wanted - {test["feature_id"] for test in tests})
