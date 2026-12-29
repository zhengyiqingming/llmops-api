#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Time : 2026/8/5 16:45
@Author : 751363075@qq.com
@File : llm_entity.py
"""
from typing import Any

from internal.core.workflow.entities.node_entity import BaseNodeData
from pydantic import Field, field_validator

from internal.core.workflow.entities.variable_entity import VariableEntity, VariableValueType
from internal.entity.app_entity import DEFAULT_APP_CONFIG


class LLMNodeData(BaseNodeData):
    """大语言模型节点数据"""
    prompt: str  # 大语言模型节点提示词
    language_model_config: dict[str, Any] = Field(
        alias="model_config",
        default_factory=lambda: DEFAULT_APP_CONFIG["model_config"],
    )
    inputs: list[VariableEntity] = Field(default_factory=list)  # 输入列表信息
    outputs: list[VariableEntity] = Field(
        default_factory=lambda: [
            VariableEntity(name="output", value={"type": VariableValueType.GENERATED}),
        ]
    )

    @field_validator("outputs", mode="before")

    @classmethod
    def validate_outputs(cls, value: list[VariableEntity]):
        return [
            VariableEntity(name="output", value={"type": VariableValueType.GENERATED})
        ]
