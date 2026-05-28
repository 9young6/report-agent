"""Safe calculation engine with AST validation."""

from __future__ import annotations

import ast
from typing import Any


_ALLOWED_NODES = frozenset(
    {
        ast.Expression,
        ast.BinOp,
        ast.UnaryOp,
        ast.Call,
        ast.Name,
        ast.Constant,
        ast.Load,
        ast.Add,
        ast.Sub,
        ast.Mult,
        ast.Div,
        ast.Pow,
        ast.Mod,
        ast.USub,
        ast.UAdd,
        ast.Compare,
        ast.Lt,
        ast.LtE,
        ast.Gt,
        ast.GtE,
        ast.Eq,
        ast.NotEq,
        ast.BoolOp,
        ast.And,
        ast.Or,
        ast.Not,
        ast.IfExp,
        ast.Subscript,
        ast.Slice,
        ast.Index,
        ast.Tuple,
        ast.List,
        ast.Dict,
        ast.Attribute,
        # Compatibility with older Python versions (< 3.14)
        *(getattr(ast, name) for name in ("Num", "Str", "NameConstant", "Bytes") if hasattr(ast, name)),
    }
)

_ALLOWED_BUILTINS = {
    "abs": abs,
    "round": round,
    "max": max,
    "min": min,
    "sum": sum,
    "len": len,
    "range": range,
    "True": True,
    "False": False,
    "None": None,
}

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
    "groupby", "agg", "apply",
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
})


def _validate_ast(tree: ast.AST) -> None:
    for node in ast.walk(tree):
        if type(node) not in _ALLOWED_NODES:
            raise SyntaxError(f"Disallowed AST node: {type(node).__name__}")

        # Block introspection via dunder attributes (e.g. __class__, __bases__)
        if isinstance(node, ast.Attribute) and node.attr.startswith("__"):
            raise SyntaxError(f"Disallowed attribute access: {node.attr}")

        # Restrict function calls to builtins whitelist or attribute methods
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name):
                if node.func.id not in _ALLOWED_BUILTINS:
                    raise SyntaxError(f"Disallowed function call: {node.func.id}")
            elif isinstance(node.func, ast.Attribute):
                if node.func.attr not in _ALLOWED_METHODS:
                    raise SyntaxError(f"Disallowed method call: {node.func.attr}")
            else:
                raise SyntaxError("Disallowed callable expression")


def validate_expression(expression: str) -> None:
    """Parse and validate that *expression* contains only allowed AST nodes.

    Raises:
        SyntaxError: If the expression contains a disallowed AST node.
    """
    tree = ast.parse(expression, mode="eval")
    _validate_ast(tree)


def safe_eval(expression: str, local_vars: dict[str, Any] | None = None) -> Any:
    """Evaluate *expression* safely with AST validation.

    The expression is parsed and its AST is checked against a whitelist of
    allowed nodes. It is then evaluated with a restricted globals namespace
    containing only a small set of safe built-ins.

    Args:
        expression: The Python expression to evaluate.
        local_vars: Optional dictionary of local variables available during
            evaluation.

    Returns:
        The result of evaluating the expression.

    Raises:
        SyntaxError: If the expression contains a disallowed AST node.
    """
    tree = ast.parse(expression, mode="eval")
    _validate_ast(tree)
    globals_ns: dict[str, Any] = {"__builtins__": {}}
    globals_ns.update(_ALLOWED_BUILTINS)
    return eval(compile(tree, "<string>", "eval"), globals_ns, local_vars or {})
