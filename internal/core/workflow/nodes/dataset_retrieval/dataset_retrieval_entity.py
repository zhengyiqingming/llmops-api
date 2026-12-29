#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Time : 2026/8/6 16:45
@Author : 751363075@qq.com
@File : dataset_retrieval_entity.py
"""
from uuid import UUID

from internal.core.workflow.entities.node_entity import BaseNodeData
from pydantic import BaseModel, Field, field_validator

from internal.core.workflow.entities.variable_entity import VariableEntity, VariableValueType, VariableType
from internal.entity.dataset_entity import RetrievalStrategy
from internal.exception import FailException


class RetrievalConfig(BaseModel):
    """检索配置"""
    retrieval_strategy: RetrievalStrategy = RetrievalStrategy.SEMANTIC  # 检索策略
    k: int = 4  # 最大召回策略
    score: float = 0  # 得分阈值


class DatasetRetrievalNodeData(BaseNodeData):
    """知识库检索节点数据"""
    dataset_ids: list[UUID]  # 关联的知识库id列表
    retrieval_config: RetrievalConfig = RetrievalConfig()  # 检索配置
    inputs: list[VariableEntity] = Field(default_factory=list)  # 输入变量信息
    outputs: list[VariableEntity] = Field(
        default_factory=lambda: [
            VariableEntity(name="combine_documents", value={"type": VariableValueType.GENERATED})
        ]
    )

    # 用户可能传入任何值:
    # data = DatasetRetrievalNodeData(
    #     dataset_ids=[uuid1, uuid2],
    #     outputs=[VariableEntity(name="custom_output")]  # 用户自定义
    # )
    # 经过验证后，outputs 会被强制改为：
    # outputs = [VariableEntity(name="combine_documents", value={"type": VariableValueType.GENERATED})]
    @field_validator("outputs", mode="before")
    @classmethod
    def validate_outputs(cls, value: list[VariableEntity]):
        return [
            VariableEntity(name="combine_documents", value={"type": VariableValueType.GENERATED}),
        ]

    @field_validator("inputs")

    @classmethod
    def validate_inputs(cls, value: list[VariableEntity]):
        """校验输入变量信息"""
        # 1.判断是否只有一个输入变量，如果有多个则抛出错误
        if len(value) != 1:
            raise FailException("知识库节点输入变量信息出错")

        # 2.判断输入变量的类型及字段名称是否出错
        query_input = value[0]
        if query_input.name != "query" or query_input.type != VariableType.STRING or query_input.required is False:
            raise FailException("知识库节点输入变量名字/变量类型/必填属性出错")

        return value
