#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""变量实体 Pydantic v2 迁移回归测试"""
import pytest

from internal.core.workflow.entities.variable_entity import (
    VARIABLE_DESCRIPTION_MAX_LENGTH,
    VariableEntity,
    VariableType,
    VariableValueType,
)
from internal.exception import ValidateErrorException


class TestVariableEntity:
    """验证变量实体在 Pydantic v2 下的字段校验行为"""

    def test_default_values(self):
        """默认构造应得到字符串类型、必填、literal 内容"""
        variable = VariableEntity(name="query")

        assert variable.name == "query"
        assert variable.type == VariableType.STRING
        assert variable.required is True
        assert variable.value.type == VariableValueType.LITERAL
        assert variable.value.content == ""

    def test_validate_name_rejects_invalid_name(self):
        """变量名必须以字母/下划线开头，仅包含字母数字下划线"""
        with pytest.raises(ValidateErrorException):
            VariableEntity(name="1abc")

    def test_validate_name_accepts_valid_name(self):
        """合法变量名可通过校验"""
        variable = VariableEntity(name="_valid_name_1")
        assert variable.name == "_valid_name_1"

    def test_description_truncated(self):
        """描述信息应被截断到最大长度"""
        variable = VariableEntity(
            name="query",
            description="a" * (VARIABLE_DESCRIPTION_MAX_LENGTH + 100),
        )
        assert len(variable.description) == VARIABLE_DESCRIPTION_MAX_LENGTH

    def test_empty_ref_node_id_converted_to_none(self):
        """引用节点id为空字符串时应转换为None"""
        variable = VariableEntity(
            name="query",
            value={
                "type": VariableValueType.REF,
                "content": {"ref_node_id": "", "ref_var_name": "query"},
            },
        )

        assert variable.value.type == VariableValueType.REF
        assert variable.value.content.ref_node_id is None
        assert variable.value.content.ref_var_name == "query"