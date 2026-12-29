#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""工作流配置 Pydantic v2 迁移回归测试"""
from uuid import uuid4

import pytest

from internal.core.workflow.entities.node_entity import NodeType
from internal.core.workflow.entities.variable_entity import VariableEntity
from internal.core.workflow.entities.workflow_entity import WorkflowConfig
from internal.exception import ValidateErrorException


def _build_workflow_kwargs(**overrides):
    """构建一个最小的合法工作流配置（开始 -> 结束）"""
    start_id = uuid4()
    end_id = uuid4()
    nodes = [
        {
            "id": start_id,
            "node_type": NodeType.START.value,
            "title": "开始",
            "description": "",
            "position": {"x": 0, "y": 0},
            "inputs": [VariableEntity(name="query")],
        },
        {
            "id": end_id,
            "node_type": NodeType.END.value,
            "title": "结束",
            "description": "",
            "position": {"x": 200, "y": 0},
            "outputs": [VariableEntity(name="output")],
        },
    ]
    edges = [
        {
            "id": uuid4(),
            "source": start_id,
            "source_type": NodeType.START.value,
            "target": end_id,
            "target_type": NodeType.END.value,
        }
    ]
    kwargs = {
        "account_id": uuid4(),
        "name": "test_workflow",
        "description": "工作流描述",
        "nodes": nodes,
        "edges": edges,
    }
    kwargs.update(overrides)
    return kwargs


class TestWorkflowConfig:
    """验证工作流配置在 Pydantic v2 下的整体校验行为"""

    def test_valid_workflow_config(self):
        """合法配置应完成节点/边实例化并通过图校验"""
        config = WorkflowConfig(**_build_workflow_kwargs())

        assert config.name == "test_workflow"
        assert len(config.nodes) == 2
        assert len(config.edges) == 1
        # 节点应被还原为对应子类，且保留子类字段
        assert config.nodes[0].node_type == NodeType.START.value
        assert config.nodes[0].inputs[0].name == "query"
        assert config.nodes[1].outputs[0].name == "output"

    def test_invalid_workflow_name(self):
        """工作流名称只允许字母/数字/下划线，且以字母或下划线开头"""
        with pytest.raises(ValidateErrorException):
            WorkflowConfig(**_build_workflow_kwargs(name="1-invalid"))

    def test_empty_description(self):
        """工作流描述不能为空"""
        with pytest.raises(ValidateErrorException):
            WorkflowConfig(**_build_workflow_kwargs(description=""))

    def test_too_long_description(self):
        """工作流描述长度不能超过1024"""
        with pytest.raises(ValidateErrorException):
            WorkflowConfig(**_build_workflow_kwargs(description="a" * 1025))

    def test_empty_nodes(self):
        """节点列表不能为空"""
        with pytest.raises(ValidateErrorException):
            WorkflowConfig(**_build_workflow_kwargs(nodes=[]))

    def test_empty_edges(self):
        """边列表不能为空"""
        with pytest.raises(ValidateErrorException):
            WorkflowConfig(**_build_workflow_kwargs(edges=[]))

    def test_duplicated_start_node(self):
        """开始节点只允许存在一个"""
        kwargs = _build_workflow_kwargs()
        duplicated = dict(kwargs["nodes"][0])
        duplicated["id"] = uuid4()
        duplicated["title"] = "开始2"
        kwargs["nodes"] = kwargs["nodes"] + [duplicated]

        with pytest.raises(ValidateErrorException):
            WorkflowConfig(**kwargs)