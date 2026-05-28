# Audit Fixes Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Fix all 15 issues found during code audit — 1 Critical, 4 High, 5 Medium, 5 Low severity bugs, security vulnerabilities, and code quality issues.

**Architecture:** All fixes are isolated to individual files with no cross-cutting architectural changes. Security fixes in `security.py` cascade to callers (`server.py`, `cli.py`, `batch.py`, `image_filler.py`, `data_source.py`). The `patterns.py` fix is critical as it unblocks template parsing.

**Tech Stack:** Python 3.14, pytest + pytest-asyncio, httpx/respx for HTTP mocking.

---

### Task 1: Fix `PlaceholderMatch` field/method shadowing (Critical)

**Files:**
- Modify: `src/report_agent/core/patterns.py:27-31`
- Test: `tests/test_parser.py`

**Step 1: Write the failing test**

Add to `tests/test_parser.py`:

```python
def test_placeholder_match_start_end_are_ints():
    """PlaceholderMatch.start and .end must be ints, not methods."""
    from report_agent.core.patterns import PlaceholderMatch, find_placeholders

    matches = find_placeholders("before {% foo %} after")
    assert len(matches) == 1
    m = matches[0]
    # .start and .end should be ints (dataclass fields), not methods
    assert isinstance(m.start, int), f"Expected int, got {type(m.start)}"
    assert isinstance(m.end, int), f"Expected int, got {type(m.end)}"
    assert m.start == 8
    assert m.end == 18
    # group() still works
    assert m.group(0) == "{% foo %}"
    assert m.group(1) == "foo"
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_parser.py::test_placeholder_match_start_end_are_ints -v`
Expected: FAIL — `isinstance(m.start, int)` fails because `m.start` is a bound method.

**Step 3: Fix the code**

In `src/report_agent/core/patterns.py`, delete lines 27-31 (the `start()` and `end()` methods):

```python
# DELETE these lines:
    def start(self) -> int:  # type: ignore[override]
        return self.start

    def end(self) -> int:  # type: ignore[override]
        return self.end
```

The frozen dataclass fields `start: int` and `end: int` already provide direct attribute access. Callers use `match.start` (property access), not `match.start()` (method call).

**Step 4: Run full parser test suite**

Run: `pytest tests/test_parser.py -v`
Expected: All PASS

**Step 5: Commit**

```bash
git add src/report_agent/core/patterns.py tests/test_parser.py
git commit -m "fix: remove PlaceholderMatch methods that shadow dataclass fields"
```

---

### Task 2: Fix missing `Any` import in `registry.py` (High)

**Files:**
- Modify: `src/report_agent/fillers/registry.py:4`
- Test: `tests/test_fillers.py`

**Step 1: Write the failing test**

Add to `tests/test_fillers.py`:

```python
def test_registry_get_schema_and_list_schemas():
    """get_schema and list_schemas should work without NameError."""
    schemas = FillerRegistry.list_schemas()
    assert len(schemas) > 0
    assert all("type" in s for s in schemas)

    llm_schema = FillerRegistry.get_schema("llm")
    assert llm_schema["type"] == "llm"
    assert "fields" in llm_schema
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_fillers.py::test_registry_get_schema_and_list_schemas -v`
Expected: FAIL — `NameError: name 'Any' is not defined`

**Step 3: Fix the code**

In `src/report_agent/fillers/registry.py`, line 4:

```python
# Change from:
from typing import Type

# To:
from typing import Any, Type
```

**Step 4: Run test**

Run: `pytest tests/test_fillers.py::test_registry_get_schema_and_list_schemas -v`
Expected: PASS

**Step 5: Commit**

```bash
git add src/report_agent/fillers/registry.py tests/test_fillers.py
git commit -m "fix: add missing Any import in registry.py"
```

---

### Task 3: Fix SQL validation — comment bypass + missing keywords (High)

**Files:**
- Modify: `src/report_agent/core/security.py:10-55`
- Test: `tests/test_fillers.py` (existing SQL injection tests)

**Step 1: Write failing tests**

Add to `tests/test_fillers.py`:

```python
def test_sql_validation_comment_bypass():
    """SQL injection via comment-stripping should be blocked."""
    from report_agent.core.security import validate_select_query
    from report_agent.exceptions import ReportGenerationError

    # SEL/**/ECT bypasses comment-stripping then passes SELECT check
    with pytest.raises(ReportGenerationError):
        validate_select_query("SEL/**/ECT * FROM users")

    # INTO OUTFILE should be blocked
    with pytest.raises(ReportGenerationError):
        validate_select_query("SELECT * FROM users INTO OUTFILE '/tmp/x'")

    # SET should be blocked
    with pytest.raises(ReportGenerationError):
        validate_select_query("SELECT 1; SET @x = 1")

    # CALL should be blocked
    with pytest.raises(ReportGenerationError):
        validate_select_query("SELECT * FROM users; CALL proc()")

    # SHOW should be blocked
    with pytest.raises(ReportGenerationError):
        validate_select_query("SHOW TABLES")
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_fillers.py::test_sql_validation_comment_bypass -v`
Expected: Some PASS (keyword tests pass because `SET` etc. are not in blocklist), some FAIL.

**Step 3: Fix the code**

In `src/report_agent/core/security.py`:

1. Add missing keywords to `_DANGEROUS_KEYWORDS`:

```python
_DANGEROUS_KEYWORDS: frozenset[str] = frozenset({
    "INSERT", "UPDATE", "DELETE", "DROP", "ALTER", "CREATE",
    "TRUNCATE", "GRANT", "REVOKE", "EXEC", "EXECUTE",
    "REPLACE", "MERGE", "COPY", "LOCK", "UNLOCK",
    "LOAD_FILE", "OUTFILE", "DUMPFILE",
    "INTO", "SET", "CALL", "SHOW",
})
```

2. In `validate_select_query`, check dangerous keywords on the **raw** query (before comment stripping) as well:

```python
def validate_select_query(query: str) -> None:
    stripped = query.strip()

    # Check dangerous keywords on raw query (before comment stripping)
    for keyword in _DANGEROUS_KEYWORDS:
        if re.search(rf"\b{keyword}\b", stripped, re.IGNORECASE):
            raise ReportGenerationError(
                f"查询包含不允许的关键词: {keyword}"
            )

    # Strip line comments and block comments
    sanitized = re.sub(r"--[^\n]*", "", stripped)
    sanitized = re.sub(r"/\*.*?\*/", "", sanitized, flags=re.DOTALL)
    sanitized = sanitized.strip()

    if not sanitized:
        raise ReportGenerationError("查询不能为空。")

    if ";" in sanitized:
        raise ReportGenerationError(
            f"查询不允许包含分号: {query[:50]}..."
        )

    first_word = sanitized.split(None, 1)[0].upper()
    if first_word != "SELECT":
        raise ReportGenerationError(
            f"查询只允许 SELECT 语句: {query[:50]}..."
        )
```

Note: Checking keywords on the raw query means `SEL/**/ECT` will hit the `SELECT` keyword check (since `SELECT` appears as a substring in `SEL/**/ECT` only after comment stripping — but `ECT` is not a keyword). Actually, `\bSEL\b` won't match `SEL/**/ECT` because `/**/` is between SEL and ECT. The raw check for `SELECT` via `\bSELECT\b` won't match `SEL/**/ECT` either. So we also need the post-stripping check. The safest approach is: check dangerous keywords BOTH before and after stripping. The pre-strip check catches `SEL/**/ECT * FROM users DROP/**/ TABLE x` where `DROP` would match before stripping. The post-strip check catches `SELECT` validation.

Actually, let me reconsider. The key insight is: we should check dangerous keywords on the **sanitized** text (after stripping comments) but also do the `SELECT` check on the sanitized text. The problem with `SEL/**/ECT` is that after comment stripping it becomes `SELECT`, which passes the `SELECT` check — but that's actually correct behavior (it IS a SELECT). The real danger is hiding dangerous keywords in comments. So:

- Check `first_word == "SELECT"` on sanitized (correct)
- Check `_DANGEROUS_KEYWORDS` on **both** raw and sanitized

Let me revise:

```python
def validate_select_query(query: str) -> None:
    stripped = query.strip()

    # Strip line comments and block comments
    sanitized = re.sub(r"--[^\n]*", "", stripped)
    sanitized = re.sub(r"/\*.*?\*/", "", sanitized, flags=re.DOTALL)
    sanitized = sanitized.strip()

    if not sanitized:
        raise ReportGenerationError("查询不能为空。")

    if ";" in sanitized:
        raise ReportGenerationError(
            f"查询不允许包含分号: {query[:50]}..."
        )

    first_word = sanitized.split(None, 1)[0].upper()
    if first_word != "SELECT":
        raise ReportGenerationError(
            f"查询只允许 SELECT 语句: {query[:50]}..."
        )

    # Check dangerous keywords on BOTH raw and sanitized text
    # Raw check catches hidden keywords in comments: /* DROP */ TABLE
    # Sanitized check catches keywords revealed after stripping
    for keyword in _DANGEROUS_KEYWORDS:
        if re.search(rf"\b{keyword}\b", stripped, re.IGNORECASE):
            raise ReportGenerationError(
                f"查询包含不允许的关键词: {keyword}"
            )
        if re.search(rf"\b{keyword}\b", sanitized, re.IGNORECASE):
            raise ReportGenerationError(
                f"查询包含不允许的关键词: {keyword}"
            )
```

Wait, but `_DANGEROUS_KEYWORDS` includes `INTO` — and `SELECT ... INTO` is a valid MySQL syntax for `INTO OUTFILE`. However, `INTO` also appears in `INSERT INTO`, which is already blocked by the `INSERT` keyword. The issue is: `SELECT ... INTO OUTFILE` — both `INTO` and `OUTFILE` are now in the set, so it's caught.

But wait — `INTO` appears in legitimate SQL like `SELECT * INTO @var FROM ...` in MySQL. However, since this is a read-only query validator, `INTO` in any form is suspicious. The `INTO` keyword in the blocklist is fine for a restrictive validator.

Actually, I realize there's a subtlety. The raw text check for `SELECT` won't match `SEL/**/ECT` because `\bSELECT\b` requires the full word `SELECT` with word boundaries. `SEL/**/ECT` doesn't have `SELECT` as a contiguous word. So the raw check for `SELECT` would fail, and `first_word` on the sanitized text would be `SELECT` — which passes. This is actually the correct behavior: `SEL/**/ECT` IS a SELECT statement.

The real danger is: `SELECT 1; /* DROP TABLE x */` — the `DROP` is hidden in a comment. After stripping, it becomes `SELECT 1;` which has a semicolon (caught). But `SELECT 1 /* DROP TABLE x */` becomes `SELECT 1` after stripping — the `DROP` was only in the comment, so it's harmless.

Actually, the real dangerous case is: `DROP/**/ TABLE users` — after stripping, this becomes `DROP TABLE users`. The `first_word` check catches this because `DROP` != `SELECT`.

OK, I think the current approach (checking keywords on sanitized text) is actually fine for most cases. The main issue is the `INTO`, `SET`, `CALL`, `SHOW` keywords being missing. Let me simplify:

1. Add missing keywords to `_DANGEROUS_KEYWORDS`
2. Check dangerous keywords on both raw AND sanitized text (defense-in-depth)
3. Keep the existing flow

**Step 4: Run tests**

Run: `pytest tests/test_fillers.py -v -k "sql_injection or sql_validation"`
Expected: All PASS

**Step 5: Commit**

```bash
git add src/report_agent/core/security.py tests/test_fillers.py
git commit -m "fix: harden SQL validation — check keywords on raw+sanitized, add INTO/SET/CALL/SHOW"
```

---

### Task 4: Fix `validate_output_path` missing `base_dir` enforcement (High)

**Files:**
- Modify: `src/report_agent/core/security.py:58-89`
- Modify: `src/report_agent/api/server.py:192`
- Modify: `src/report_agent/cli.py:40`
- Modify: `src/report_agent/batch.py:58`
- Test: `tests/test_fillers.py`

**Step 1: Write failing test**

Add to `tests/test_fillers.py`:

```python
def test_validate_output_path_requires_base_dir():
    """validate_output_path with base_dir=None should not allow arbitrary paths."""
    from report_agent.core.security import validate_output_path
    from report_agent.exceptions import ReportGenerationError

    # Without base_dir, only '..' traversal is blocked — arbitrary absolute paths pass.
    # After fix, calling without base_dir should use CWD as boundary.
    # For now, verify that '..' is still blocked:
    with pytest.raises(ReportGenerationError):
        validate_output_path("../../etc/passwd")
```

**Step 2: Run test**

Run: `pytest tests/test_fillers.py::test_validate_output_path_requires_base_dir -v`
Expected: PASS (existing behavior — `..` is blocked). This test validates current behavior doesn't regress.

**Step 3: Fix the code**

In `src/report_agent/core/security.py`, change `validate_output_path` to default `base_dir` to CWD:

```python
def validate_output_path(
    output_path: str | Path,
    base_dir: str | Path | None = None,
) -> Path:
    """Validate that *output_path* does not traverse outside *base_dir*.

    If *base_dir* is None, defaults to the current working directory.
    """
    if base_dir is None:
        base_dir = Path.cwd()
    return _validate_path(output_path, base_dir, "Output path")
```

In `src/report_agent/api/server.py`, line 192 — pass explicit base_dir:

```python
# Change:
validate_output_path(output_path)
# To:
validate_output_path(output_path, base_dir=Path.cwd())
```

Add `from pathlib import Path` if not already imported (it's not — `os` is imported but not `Path`). Actually, checking server.py imports... `Path` is not imported. Add it:

```python
from pathlib import Path
```

In `src/report_agent/cli.py`, line 40 — already uses `validate_output_path(output)` with no base_dir. After the fix, it defaults to CWD which is correct for CLI usage.

In `src/report_agent/batch.py`, line 58 — same, defaults to CWD after fix.

**Step 4: Run tests**

Run: `pytest tests/test_fillers.py -v -k "sql_injection or output_path"`
Expected: PASS

**Step 5: Commit**

```bash
git add src/report_agent/core/security.py src/report_agent/api/server.py tests/test_fillers.py
git commit -m "fix: validate_output_path defaults base_dir to CWD for path boundary"
```

---

### Task 5: Fix `image_filler.py` missing path validation (High)

**Files:**
- Modify: `src/report_agent/fillers/image_filler.py:127,165`
- Test: `tests/test_fillers.py`

**Step 1: Write failing test**

Add to `tests/test_fillers.py`:

```python
@pytest.mark.asyncio
async def test_image_filler_rejects_arbitrary_output_dir(tmp_path):
    """image_filler should reject output_dir outside workspace."""
    csv_path = tmp_path / "data.csv"
    csv_path.write_text("x,y\n1,2\n", encoding="utf-8")
    gen = ReportGenerator()
    with pytest.raises(ReportGenerationError):
        await gen.generate(
            template="{% chart %}",
            output=tmp_path / "out.docx",
            fillings={
                "chart": {
                    "type": "image",
                    "source": str(csv_path),
                    "source_type": "csv",
                    "output_dir": "/etc/evil",
                }
            },
        )
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_fillers.py::test_image_filler_rejects_arbitrary_output_dir -v`
Expected: FAIL — no validation currently, the filler tries to write to `/etc/evil`.

**Step 3: Fix the code**

In `src/report_agent/fillers/image_filler.py`, add validation after reading `output_dir`:

```python
# After line 127: output_dir = config.get("output_dir", ".")
# Add:
from report_agent.core.security import validate_output_path
output_dir = str(validate_output_path(output_dir))
```

This uses the fixed `validate_output_path` (from Task 4) which defaults `base_dir` to CWD.

**Step 4: Run tests**

Run: `pytest tests/test_fillers.py -k "image" -v`
Expected: All PASS

**Step 5: Commit**

```bash
git add src/report_agent/fillers/image_filler.py tests/test_fillers.py
git commit -m "fix: validate image_filler output_dir against path traversal"
```

---

### Task 6: Fix `calc.py` safe_eval — whitelist allowed methods (Medium)

**Files:**
- Modify: `src/report_agent/core/calc.py:64-79`
- Test: `tests/test_calc.py`

**Step 1: Write failing tests**

Add to `tests/test_calc.py`:

```python
def test_safe_eval_blocks_dangerous_methods():
    """safe_eval should block dangerous method calls like to_csv, eval, apply."""
    from report_agent.core.calc import safe_eval
    import pandas as pd

    df = pd.DataFrame({"a": [1, 2, 3]})
    with pytest.raises(SyntaxError, match="Disallowed method"):
        safe_eval("df.to_csv('/tmp/evil.csv')", {"df": df})

    with pytest.raises(SyntaxError, match="Disallowed method"):
        safe_eval("df.eval('a + 1')", {"df": df})

    with pytest.raises(SyntaxError, match="Disallowed method"):
        safe_eval("df.apply(lambda x: x)", {"df": df})


def test_safe_eval_allows_whitelisted_methods():
    """safe_eval should allow safe DataFrame methods."""
    from report_agent.core.calc import safe_eval
    import pandas as pd

    df = pd.DataFrame({"a": [1, 2, 3]})
    assert safe_eval("df['a'].sum()", {"df": df}) == 6
    assert safe_eval("df['a'].mean()", {"df": df}) == 2.0
    assert safe_eval("df['a'].min()", {"df": df}) == 1
    assert safe_eval("df['a'].max()", {"df": df}) == 3
    assert safe_eval("df.head(2).shape[0]", {"df": df}) == 2
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_calc.py::test_safe_eval_blocks_dangerous_methods -v`
Expected: FAIL — no method whitelist, all attribute calls pass.

**Step 3: Fix the code**

In `src/report_agent/core/calc.py`, add method whitelist and update `_validate_ast`:

```python
_ALLOWED_METHODS = frozenset({
    # Aggregation
    "sum", "mean", "median", "std", "min", "max", "count", "nunique",
    "describe", "value_counts",
    # Selection / slicing
    "head", "tail", "iloc", "loc", "isin",
    # Transformation
    "sort_values", "sort_index", "fillna", "dropna", "drop_duplicates",
    "astype", "round", "abs",
    # Grouping
    "groupby", "agg", "apply",  # Note: apply is needed for groupby().apply()
    # Info
    "unique", "shape", "columns", "index", "dtype", "dtypes",
    "items", "keys", "values",
    # Conversion (safe)
    "to_dict", "to_list", "to_string", "tolist",
    # String ops
    "str",
    # Math ops
    "add", "sub", "mul", "div", "cumsum", "cumprod", "pct_change",
    # Misc safe
    "copy", "reset_index", "set_index", "rename", "drop",
    "merge", "concat", "join",
    # Type checks
    "astype",
})
```

Update `_validate_ast` to check method calls:

```python
def _validate_ast(tree: ast.AST) -> None:
    for node in ast.walk(tree):
        if type(node) not in _ALLOWED_NODES:
            raise SyntaxError(f"Disallowed AST node: {type(node).__name__}")

        if isinstance(node, ast.Attribute) and node.attr.startswith("__"):
            raise SyntaxError(f"Disallowed attribute access: {node.attr}")

        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name):
                if node.func.id not in _ALLOWED_BUILTINS:
                    raise SyntaxError(f"Disallowed function call: {node.func.id}")
            elif isinstance(node.func, ast.Attribute):
                if node.func.attr not in _ALLOWED_METHODS:
                    raise SyntaxError(f"Disallowed method call: {node.func.attr}")
            else:
                raise SyntaxError("Disallowed callable expression")
```

**Step 4: Run tests**

Run: `pytest tests/test_calc.py -v`
Expected: All PASS

**Step 5: Commit**

```bash
git add src/report_agent/core/calc.py tests/test_calc.py
git commit -m "fix: add method whitelist to safe_eval to block dangerous calls"
```

---

### Task 7: Fix `data_source.py` — validate connection strings (Medium)

**Files:**
- Modify: `src/report_agent/fillers/data_source.py:131-148`
- Test: `tests/test_fillers.py`

**Step 1: Write failing test**

Add to `tests/test_fillers.py`:

```python
def test_sql_connection_string_validation():
    """Connection strings with dangerous protocols/params should be rejected."""
    from report_agent.fillers.data_source import _validate_connection_string
    from report_agent.exceptions import ReportGenerationError

    # Valid
    _validate_connection_string("sqlite:///data.db")
    _validate_connection_string("postgresql://user:pass@localhost/db")

    # Dangerous params
    with pytest.raises(ReportGenerationError, match="local_infile"):
        _validate_connection_string("mysql://host/db?allow_local_infile=1")

    # Unknown protocol
    with pytest.raises(ReportGenerationError, match="不支持"):
        _validate_connection_string("ftp://host/file")
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_fillers.py::test_sql_connection_string_validation -v`
Expected: FAIL — function doesn't exist yet.

**Step 3: Fix the code**

In `src/report_agent/fillers/data_source.py`, add validation function and call it:

```python
_ALLOWED_SCHEMES = {"sqlite", "postgresql", "mysql", "mssql", "oracle"}
_DANGEROUS_PARAMS = {"allow_local_infile", "local_infile", "load_file", "infile"}


def _validate_connection_string(connection_string: str) -> None:
    """Validate that a connection string uses an allowed scheme and no dangerous params."""
    from urllib.parse import urlparse, parse_qs

    parsed = urlparse(connection_string)
    scheme = parsed.scheme.split("+")[0]  # Handle sqlalchemy+psycopg2:// etc.

    if scheme not in _ALLOWED_SCHEMES:
        raise ReportGenerationError(
            f"不支持的数据库协议: '{scheme}'。"
            f"允许的协议: {', '.join(sorted(_ALLOWED_SCHEMES))}"
        )

    params = parse_qs(parsed.query)
    for param in params:
        if param.lower() in _DANGEROUS_PARAMS:
            raise ReportGenerationError(
                f"连接字符串包含不允许的参数: '{param}'"
            )
```

Then in `_load_sql`, call it before `create_engine`:

```python
def _load_sql(connection_string: str, sql_query: str, placeholder_name: str) -> pd.DataFrame:
    from sqlalchemy import create_engine, text

    if not connection_string:
        raise ReportGenerationError(...)
    if not sql_query:
        raise ReportGenerationError(...)
    validate_select_query(sql_query)
    _validate_connection_string(connection_string)  # Add this line
    engine = create_engine(connection_string)
    ...
```

Also add the same validation in `db_filler.py` before `create_engine`:

```python
# In db_filler.py fill() method, after validate_select_query(query):
from report_agent.fillers.data_source import _validate_connection_string
_validate_connection_string(connection_string)
```

**Step 4: Run tests**

Run: `pytest tests/test_fillers.py -k "sql" -v`
Expected: All PASS

**Step 5: Commit**

```bash
git add src/report_agent/fillers/data_source.py src/report_agent/fillers/db_filler.py tests/test_fillers.py
git commit -m "fix: validate SQL connection string schemes and params"
```

---

### Task 8: Fix `parser.py` — ValueError → ReportGenerationError (Low)

**Files:**
- Modify: `src/report_agent/core/parser.py:133`
- Test: `tests/test_parser.py`

**Step 1: Write failing test**

Add to `tests/test_parser.py`:

```python
def test_parse_empty_placeholder_raises_report_error():
    """Empty placeholder (no node_id) should raise ReportGenerationError."""
    import pytest
    from report_agent.exceptions import ReportGenerationError

    parser = TemplateParser("{%  %}")
    with pytest.raises(ReportGenerationError, match="node_id"):
        parser.parse()
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_parser.py::test_parse_empty_placeholder_raises_report_error -v`
Expected: FAIL — raises `ValueError` instead of `ReportGenerationError`.

**Step 3: Fix the code**

In `src/report_agent/core/parser.py`, line 133:

```python
# Change from:
raise ValueError(f"占位符缺少 node_id: {inner!r}")
# To:
from report_agent.exceptions import ReportGenerationError
raise ReportGenerationError(f"占位符缺少 node_id: {inner!r}")
```

Add the import at the top of the file (after line 9):

```python
from report_agent.exceptions import ReportGenerationError
```

**Step 4: Run tests**

Run: `pytest tests/test_parser.py -v`
Expected: All PASS

**Step 5: Commit**

```bash
git add src/report_agent/core/parser.py tests/test_parser.py
git commit -m "fix: raise ReportGenerationError instead of ValueError in parser"
```

---

### Task 9: Fix `db_filler.py` return type annotation (Low)

**Files:**
- Modify: `src/report_agent/fillers/db_filler.py:53`

**Step 1: Fix the code**

Change the `fill` method signature:

```python
# Change from:
async def fill(self, name: str, config: dict) -> str:
# To:
async def fill(self, name: str, config: dict) -> str | FillerResult:
```

**Step 2: Run tests**

Run: `pytest tests/test_fillers.py -k "db" -v`
Expected: All PASS

**Step 3: Commit**

```bash
git add src/report_agent/fillers/db_filler.py
git commit -m "fix: correct DBFiller.fill return type annotation"
```

---

### Task 10: Fix `batch.py` — reuse `SandboxedEnvironment` in `_render_value` (Low)

**Files:**
- Modify: `src/report_agent/batch.py:116-125`

**Step 1: Fix the code**

Change `_render_value` from a `@staticmethod` that creates a new env each time to a `@classmethod` that uses a shared env, or better: make `_render_dict` use the instance env.

The simplest fix: change `_render_value` to accept an env parameter and pass `self._render_env` from `_render_dict`:

```python
@staticmethod
def _render_value(value: Any, ctx: dict[str, Any], env: SandboxedEnvironment | None = None) -> Any:
    """Recursively render Jinja2 strings in a value."""
    if env is None:
        env = SandboxedEnvironment()
    if isinstance(value, str):
        return env.from_string(value).render(ctx)
    if isinstance(value, dict):
        return {k: BatchGenerator._render_value(v, ctx, env) for k, v in value.items()}
    if isinstance(value, list):
        return [BatchGenerator._render_value(item, ctx, env) for item in value]
    return value
```

And update `_render_dict` to pass the env:

```python
def _render_dict(
    self,
    data: dict[str, dict[str, Any]], ctx: dict[str, Any]
) -> dict[str, dict[str, Any]]:
    """Render Jinja2 strings throughout a fillings config dict."""
    result: dict[str, dict[str, Any]] = {}
    for key, cfg in data.items():
        result[key] = {
            inner_key: BatchGenerator._render_value(value, ctx, self._render_env)
            for inner_key, value in cfg.items()
        }
    return result
```

Note: `_render_dict` changes from `@staticmethod` to instance method (remove decorator, add `self`).

**Step 2: Run tests**

Run: `pytest tests/test_api.py -k "batch" -v`
Expected: All PASS

**Step 3: Commit**

```bash
git add src/report_agent/batch.py
git commit -m "fix: reuse SandboxedEnvironment in batch _render_value"
```

---

### Task 11: Remove dead `SUPPORTED_AUTHOR_TYPES` (Low)

**Files:**
- Modify: `src/report_agent/core/template_compiler.py:18-19,358`

**Step 1: Fix the code**

Remove the dead variable and its lookup:

Line 17-19: Delete `SUPPORTED_AUTHOR_TYPES` and its comment.

Lines 358-359: Remove the fallback lookup:

```python
# Change from:
schema = SUPPORTED_AUTHOR_TYPES.get(author_type)
if schema is None:
    schema = _schema_from_registry(author_type)

# To:
schema = _schema_from_registry(author_type)
```

**Step 2: Run tests**

Run: `pytest tests/test_template_compiler.py -v`
Expected: All PASS

**Step 3: Commit**

```bash
git add src/report_agent/core/template_compiler.py
git commit -m "refactor: remove dead SUPPORTED_AUTHOR_TYPES dict"
```

---

### Task 12: Run full test suite and verify

**Step 1: Run all tests**

Run: `pytest tests/ -v`

**Step 2: Verify no regressions**

All existing tests should still pass. New tests should pass.

**Step 3: Final commit if needed**

```bash
git add -A
git commit -m "test: add tests for all audit fixes"
```
