"""A cache key from code, blind to comments, docstrings and layout.

roof.py and offset_sweep.py cache each chunk's results under a hash of the code that made them
(7.6 GB and 0.5 GB for the roof run, about an hour to remake).  Hashing the files' text made a
comment edit throw the caches away: on 2026-12-14 renaming the ZYT to "ZYT-Samsung" in night.py's
docstring did.  This hashes each piece's syntax tree with its docstrings removed instead, so only a
change to what the code does gives a new key.  A string the code uses (a label, say) is still part
of the tree: a change to one gives a new key, which is the safe side.
"""
import ast
import hashlib
import inspect
import textwrap


def _tree(src):
    t = ast.parse(textwrap.dedent(src))
    for n in ast.walk(t):
        if (isinstance(n, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.body
                and isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Constant)
                and isinstance(n.body[0].value.value, str)):
            n.body = n.body[1:] or [ast.Pass()]
    return ast.dump(t, annotate_fields=False, include_attributes=False)


def key(*parts, extra=()):
    """parts: functions, classes or modules (their source is hashed); extra: values, by repr."""
    h = hashlib.sha1()
    for p in parts:
        src = open(p.__file__).read() if inspect.ismodule(p) else inspect.getsource(p)
        h.update(_tree(src).encode())
    h.update(repr(tuple(extra)).encode())
    return h.hexdigest()[:12]
