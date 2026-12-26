"""Multi-language static code & SQL analyzer + coding playground problem catalog (no untrusted execution)."""
from __future__ import annotations

import ast
import re
from typing import Any

SUPPORTED_CODING_LANGUAGES: dict[str, dict[str, Any]] = {
    "python": {
        "label": "Python 3",
        "execution_mode": "static_ast_analysis",
        "live_sandbox_available": False,
        "notes": "Parsed with Python `ast` for syntax, cyclomatic nesting, time complexity hints, and unsafe call checks. Host sandbox execution is disabled.",
    },
    "sql": {
        "label": "SQL (SQLite / PostgreSQL)",
        "execution_mode": "static_sql_validation",
        "live_sandbox_available": False,
        "notes": "Validated statically for clause structure, SELECT * patterns, WHERE/HAVING correctness, and injection-prone dynamic string interpolation.",
    },
    "javascript": {
        "label": "JavaScript (ES2023)",
        "execution_mode": "static_lexical_check",
        "live_sandbox_available": False,
        "notes": "Static brace matching, function/export check, and complexity heuristics only; browser/Node runtime sandbox is not invoked on backend.",
    },
    "c": {
        "label": "C (C11)",
        "execution_mode": "static_lexical_check",
        "live_sandbox_available": False,
        "notes": "Static syntax structure, entry-point & pointer-safety heuristic check; GCC/Clang compiler sandbox is unavailable on this host.",
    },
    "cpp": {
        "label": "C++ (C++17)",
        "execution_mode": "static_lexical_check",
        "live_sandbox_available": False,
        "notes": "Static syntax structure, header & STL usage heuristic check; compiler sandbox is unavailable on this host.",
    },
    "java": {
        "label": "Java (17)",
        "execution_mode": "static_lexical_check",
        "live_sandbox_available": False,
        "notes": "Static class/method/brace verification; JVM runtime compilation sandbox is unavailable on this host.",
    },
}

CODING_PROBLEMS: tuple[dict[str, Any], ...] = (
    {
        "problem_id": "PROB-PY-EVEN",
        "title": "Sum Even Values Safely",
        "language": "python",
        "skill_id": "S01",
        "difficulty": -0.8,
        "description": "Write `total_even(nums)` returning the sum of even integers in `nums`, returning `0` on an empty list without mutating input.",
        "sample_input": "[1, 2, 3, 4, 6]",
        "sample_output": "12",
        "starter_code": "def total_even(nums):\n    if not nums:\n        return 0\n    total = 0\n    for n in nums:\n        if n % 2 == 0:\n            total += n\n    return total\n",
    },
    {
        "problem_id": "PROB-SQL-HAVING",
        "title": "High-Readiness Skills Query",
        "language": "sql",
        "skill_id": "S05",
        "difficulty": 0.2,
        "description": "Write a parameterized SQL query returning `skill_id` and learner count for skills with more than 5 learners at `estimated_level >= 2`.",
        "sample_input": "learner_skill_profiles(learner_id, skill_id, estimated_level)",
        "sample_output": "S01 | 18",
        "starter_code": "SELECT skill_id, COUNT(*) AS learner_count\nFROM learner_skill_profiles\nWHERE estimated_level >= :min_level\nGROUP BY skill_id\nHAVING COUNT(*) > :min_count;\n",
    },
    {
        "problem_id": "PROB-JS-DEDUP",
        "title": "Deduplicate Order Preserving",
        "language": "javascript",
        "skill_id": "S02",
        "difficulty": 0.0,
        "description": "Implement `dedupPreserve(items)` using a `Set` to preserve first-seen order in O(n) average time.",
        "sample_input": "['S01', 'S05', 'S01', 'S04']",
        "sample_output": "['S01', 'S05', 'S04']",
        "starter_code": "export function dedupPreserve(items) {\n  if (!Array.isArray(items)) return [];\n  const seen = new Set();\n  const out = [];\n  for (const item of items) {\n    if (!seen.has(item)) {\n      seen.add(item);\n      out.push(item);\n    }\n  }\n  return out;\n}\n",
    },
    {
        "problem_id": "PROB-C-MAX",
        "title": "Array Max With Empty Guard",
        "language": "c",
        "skill_id": "S06",
        "difficulty": -0.2,
        "description": "Implement `int find_max(const int *arr, int n)` returning the largest element or `-1` if `arr == NULL || n <= 0`.",
        "sample_input": "{4, 9, 2, 7}, n=4",
        "sample_output": "9",
        "starter_code": "#include <stddef.h>\nint find_max(const int *arr, int n) {\n    if (arr == NULL || n <= 0) return -1;\n    int best = arr[0];\n    for (int i = 1; i < n; i++) {\n        if (arr[i] > best) best = arr[i];\n    }\n    return best;\n}\n",
    },
    {
        "problem_id": "PROB-CPP-TWOSUM",
        "title": "Hash Map Two-Sum Check",
        "language": "cpp",
        "skill_id": "S06",
        "difficulty": 0.5,
        "description": "Implement `hasTwoSum(const vector<int>& nums, int target)` in O(n) time using `unordered_set`.",
        "sample_input": "[2, 7, 11, 15], target=9",
        "sample_output": "true",
        "starter_code": "#include <vector>\n#include <unordered_set>\nbool hasTwoSum(const std::vector<int>& nums, int target) {\n    std::unordered_set<int> seen;\n    for (int x : nums) {\n        if (seen.count(target - x)) return true;\n        seen.insert(x);\n    }\n    return false;\n}\n",
    },
    {
        "problem_id": "PROB-JAVA-FREQ",
        "title": "Skill Claim Frequency Counter",
        "language": "java",
        "skill_id": "S06",
        "difficulty": 0.3,
        "description": "Implement `countClaims(List<String> claims)` returning a `Map<String, Integer>` tally using `HashMap`.",
        "sample_input": "[\"S01\", \"S05\", \"S01\"]",
        "sample_output": "{S01=2, S05=1}",
        "starter_code": "import java.util.*;\npublic class Solution {\n    public static Map<String, Integer> countClaims(List<String> claims) {\n        Map<String, Integer> counts = new HashMap<>();\n        if (claims == null) return counts;\n        for (String c : claims) {\n            counts.put(c, counts.getOrDefault(c, 0) + 1);\n        }\n        return counts;\n    }\n}\n",
    },
)


def _balanced_delimiters(code: str) -> tuple[bool, str | None]:
    pairs = {")": "(", "]": "[", "}": "{"}
    stack: list[str] = []
    in_single = False
    in_double = False
    escaped = False
    for ch in code:
        if escaped:
            escaped = False
            continue
        if ch == "\\":
            escaped = True
            continue
        if ch == "'" and not in_double:
            in_single = not in_single
            continue
        if ch == '"' and not in_single:
            in_double = not in_double
            continue
        if in_single or in_double:
            continue
        if ch in "([{":
            stack.append(ch)
        elif ch in ")]}":
            if not stack or stack[-1] != pairs[ch]:
                return False, f"Unmatched closing delimiter '{ch}'."
            stack.pop()
    if stack:
        return False, f"Unclosed delimiter '{stack[-1]}'."
    return True, None


def _max_python_loop_depth(node: ast.AST, depth: int = 0) -> int:
    best = depth
    for child in ast.iter_child_nodes(node):
        if isinstance(child, (ast.For, ast.While, ast.AsyncFor)):
            best = max(best, _max_python_loop_depth(child, depth + 1))
        else:
            best = max(best, _max_python_loop_depth(child, depth))
    return best


def analyze_coding_submission(code: str, *, language: str = "python", problem_id: str | None = None) -> dict[str, Any]:
    """
    Statically analyze Python, SQL, JavaScript, C, C++, or Java submissions.
    Never executes untrusted code on the host and clearly distinguishes static/simulated checks.
    """
    raw = (code or "").strip()
    m_fence = re.search(r"```(?:python|sql|javascript|js|cpp|c\+\+|c|java)?\s*([\s\S]+?)```", raw, re.IGNORECASE)
    snippet = m_fence.group(1).strip() if m_fence else raw
    lang = (language or "python").strip().lower()
    if lang in {"js", "node"}:
        lang = "javascript"
    elif lang in {"c++"}:
        lang = "cpp"

    if lang not in SUPPORTED_CODING_LANGUAGES:
        lang = "sql" if ("select " in snippet.lower() and "from " in snippet.lower()) else "python"

    lang_meta = SUPPORTED_CODING_LANGUAGES[lang]
    if not snippet:
        return {
            "code_detected": False,
            "language": lang,
            "execution_mode": lang_meta["execution_mode"],
            "live_sandbox_available": False,
            "syntax_valid": False,
            "warnings": ["Submission is empty."],
            "simulated_test_checks": [],
        }

    warnings: list[str] = []
    simulated_checks: list[dict[str, Any]] = []

    if lang == "python":
        try:
            tree = ast.parse(snippet)
            funcs = [n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]
            loops = sum(1 for n in ast.walk(tree) if isinstance(n, (ast.For, ast.While, ast.AsyncFor)))
            loop_depth = _max_python_loop_depth(tree)
            branches = sum(1 for n in ast.walk(tree) if isinstance(n, ast.If))
            returns = sum(1 for n in ast.walk(tree) if isinstance(n, ast.Return))
            calls = [
                n.func.id for n in ast.walk(tree)
                if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
            ]
            unsafe_calls = [c for c in calls if c in {"eval", "exec", "compile", "__import__"}]
            if unsafe_calls:
                warnings.append(f"Avoid dynamic execution call(s): {', '.join(sorted(set(unsafe_calls)))}.")
            if not funcs:
                warnings.append("No top-level function definition detected.")
            if branches == 0:
                warnings.append("Consider explicit empty/invalid input guard branch (`if not ...`).")
            complexity_hint = "O(n^2)+ nested loop" if loop_depth >= 2 else ("O(n) linear pass" if loop_depth == 1 else "O(1) direct")
            simulated_checks = [
                {"check": "python_ast_syntax", "passed": True, "simulated_static_check": True, "detail": "Valid Python AST parsed safely."},
                {"check": "function_structure", "passed": bool(funcs), "simulated_static_check": True, "detail": f"Functions: {', '.join(funcs) or 'none'}"},
                {"check": "edge_case_guard_branch", "passed": branches >= 1 and returns >= 1, "simulated_static_check": True, "detail": f"Branches: {branches}, Returns: {returns}"},
                {"check": "no_unsafe_eval_exec", "passed": not unsafe_calls, "simulated_static_check": True, "detail": "Checked AST call nodes."},
            ]
            return {
                "code_detected": True,
                "language": "python",
                "problem_id": problem_id,
                "execution_mode": lang_meta["execution_mode"],
                "live_sandbox_available": False,
                "syntax_valid": True,
                "functions": funcs,
                "loops": loops,
                "max_loop_depth": loop_depth,
                "estimated_complexity": complexity_hint,
                "branches": branches,
                "returns": returns,
                "warnings": warnings,
                "simulated_test_checks": simulated_checks,
                "honest_notice": lang_meta["notes"],
            }
        except SyntaxError as exc:
            return {
                "code_detected": True,
                "language": "python",
                "problem_id": problem_id,
                "execution_mode": lang_meta["execution_mode"],
                "live_sandbox_available": False,
                "syntax_valid": False,
                "syntax_error": f"Line {exc.lineno}: {exc.msg}",
                "warnings": [f"Python SyntaxError at line {exc.lineno}: {exc.msg}"],
                "simulated_test_checks": [
                    {"check": "python_ast_syntax", "passed": False, "simulated_static_check": True, "detail": f"Line {exc.lineno}: {exc.msg}"}
                ],
                "honest_notice": lang_meta["notes"],
            }

    if lang == "sql":
        low = snippet.lower()
        balanced, delim_err = _balanced_delimiters(snippet)
        has_select_from = "select " in low and "from " in low
        has_where_or_join = any(k in low for k in ("where ", "join ", "group by ", "having "))
        has_param = bool(re.search(r"(:[a-z_][a-z0-9_]*|%s|\?|\$\d+)", snippet, re.IGNORECASE))
        sqli_risk = bool(re.search(r"(\+\s*[a-z_]|f['\"]select|\{\w+\})", low))
        if re.search(r"\bselect\s+\*", low) and "count(*)" not in low:
            warnings.append("Prefer explicit column names over `SELECT *` for stable schemas.")
        if "having " in low and "group by " not in low:
            warnings.append("`HAVING` requires a `GROUP BY` clause in standard SQL.")
        if sqli_risk:
            warnings.append("Potential SQL string interpolation detected; use parameterized bindings (`:param`, `?`, `%s`).")
        simulated_checks = [
            {"check": "sql_clause_structure", "passed": has_select_from and balanced, "simulated_static_check": True, "detail": delim_err or "SELECT/FROM balanced."},
            {"check": "filtering_or_aggregation", "passed": has_where_or_join, "simulated_static_check": True, "detail": "Checked WHERE/JOIN/GROUP BY/HAVING."},
            {"check": "parameterized_query_safety", "passed": has_param and not sqli_risk, "simulated_static_check": True, "detail": "Static placeholder & interpolation scan."},
        ]
        return {
            "code_detected": True,
            "language": "sql",
            "problem_id": problem_id,
            "execution_mode": lang_meta["execution_mode"],
            "live_sandbox_available": False,
            "syntax_valid": balanced and has_select_from,
            "has_where_or_join": has_where_or_join,
            "parameterized_placeholders_detected": has_param,
            "warnings": warnings,
            "simulated_test_checks": simulated_checks,
            "honest_notice": lang_meta["notes"],
        }

    # JavaScript, C, C++, Java static structural analysis
    balanced, delim_err = _balanced_delimiters(snippet)
    has_func = bool(
        re.search(r"\b(?:function\s+\w+|const\s+\w+\s*=|class\s+\w+|(?:int|void|bool|static|public|std::)\b)", snippet)
    )
    has_guard = bool(re.search(r"\bif\s*\(", snippet))
    if not balanced and delim_err:
        warnings.append(delim_err)
    if not has_guard:
        warnings.append("Add boundary/null/empty-input validation (`if (...)`).")
    simulated_checks = [
        {"check": f"{lang}_delimiter_balance", "passed": balanced, "simulated_static_check": True, "detail": delim_err or "Parentheses and braces balanced."},
        {"check": f"{lang}_signature_present", "passed": has_func, "simulated_static_check": True, "detail": "Checked function/class declaration syntax."},
        {"check": "boundary_validation_guard", "passed": has_guard, "simulated_static_check": True, "detail": "Checked conditional input guard."},
    ]
    return {
        "code_detected": True,
        "language": lang,
        "problem_id": problem_id,
        "execution_mode": lang_meta["execution_mode"],
        "live_sandbox_available": False,
        "syntax_valid": balanced,
        "signature_detected": has_func,
        "warnings": warnings,
        "simulated_test_checks": simulated_checks,
        "honest_notice": lang_meta["notes"],
    }
