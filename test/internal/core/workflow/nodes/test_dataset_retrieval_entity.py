#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""知识库检索节点 Pydantic v2 迁移回归测试"""
from uuid import uuid4

import pytest

from internal.core.workflow.entities.node_entity import NodeType
from internal.core.workflow.entities.variable_entity import VariableEntity
from internal.core.workflow.nodes.dataset_retrieval.dataset_retrieval_entity import (
    DatasetRetrievalNodeData,
)
from internal.exception import FailException


class TestDatasetRetrievalNodeData:
    """验证知识库检索节点数据在 Pydantic v2 下的校验行为"""

    def test_outputs_forced_to_combine_documents(self):
        """无论传入什么outputs，都会被强制覆盖为combine_documents"""
        node = DatasetRetrievalNodeData(
            id=uuid4(),
            node_type=NodeType.DATASET_RETRIEVAL,
            title="知识库检索",
            dataset_ids=[uuid4()],
            inputs=[VariableEntity(name="query")],
            outputs=[VariableEntity(name="custom_output")],
        )

        assert len(node.outputs) == 1
        assert node.outputs[0].name == "combine_documents"

    def test_inputs_must_have_exactly_one_query(self):
        """输入变量有且仅有一个query"""
        with pytest.raises(FailException):
            DatasetRetrievalNodeData(
                id=uuid4(),
                node_type=NodeType.DATASET_RETRIEVAL,
                title="知识库检索",
                dataset_ids=[uuid4()],
                inputs=[],
            )

    def test_inputs_query_must_be_required_string(self):
        """输入变量类型/必填属性错误时应抛出异常"""
        with pytest.raises(FailException):
            DatasetRetrievalNodeData(
                id=uuid4(),
                node_type=NodeType.DATASET_RETRIEVAL,
                title="知识库检索",
                dataset_ids=[uuid4()],
                inputs=[VariableEntity(name="query", required=False)],
            )

    def test_default_outputs(self):
        """未显式传入outputs时，默认输出combine_documents"""
        node = DatasetRetrievalNodeData(
            id=uuid4(),
            node_type=NodeType.DATASET_RETRIEVAL,
            title="知识库检索",
            dataset_ids=[uuid4()],
            inputs=[VariableEntity(name="query")],
        )

        assert node.outputs[0].name == "combine_documents"