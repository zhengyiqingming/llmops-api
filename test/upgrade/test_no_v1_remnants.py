#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""升级回归防护：确保代码中不再出现 LangChain v0.2 / Pydantic v1 写法"""
import pathlib
import re

PROJECT_ROOT = pathlib.Path(__file__).parents[2]
SOURCE_ROOTS = [PROJECT_ROOT / "internal", PROJECT_ROOT / "pkg"]

DISALLOWED_PATTERNS = {
    "langchain_core.pydantic_v1": re.compile(r"langchain_core\.pydantic_v1"),
    "pydantic v1 validator": re.compile(r"@validator\("),
    "pydantic v1 root_validator": re.compile(r"@root_validator"),
    "pydantic v1 class Config": re.compile(r"^\s*class Config\s*:", re.MULTILINE),
    "pydantic v1 .dict()": re.compile(r"\.dict\(\)"),
    "langchain legacy import": re.compile(
        r"from langchain\.(embeddings|retrievers|chains|memory)"
    ),
    "pydantic v1 allow_population_by_field_name": re.compile(
        r"allow_population_by_field_name"
    ),
}


def _iter_py_files():
    for root in SOURCE_ROOTS:
        yield from root.rglob("*.py")


def test_no_langchain_v02_or_pydantic_v1_remnants():
    """源码中不允许出现 v0.2 / Pydantic v1 写法"""
    violations = []
    for path in _iter_py_files():
        if "__pycache__" in path.parts:
            continue
        content = path.read_text(encoding="utf-8")
        for name, pattern in DISALLOWED_PATTERNS.items():
            for match in pattern.finditer(content):
                line_no = content[: match.start()].count("\n") + 1
                violations.append(f"{name}: {path.relative_to(PROJECT_ROOT)}:{line_no}")

    assert not violations, "发现升级残留：\n" + "\n".join(violations)