#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""语言模型 Provider Pydantic v2 迁移回归测试"""
import pytest

from internal.core.language_model.entities.model_entity import ModelType
from internal.core.language_model.entities.provider_entity import Provider, ProviderEntity
from internal.exception import NotFoundException


def _build_openai_provider() -> Provider:
    """构建一个真实的 OpenAI Provider（读取 providers/openai 下的 yaml 配置）"""
    provider_entity = ProviderEntity(
        name="openai",
        label="OpenAI",
        description="OpenAI公司提供的模型",
        supported_model_types=[ModelType.CHAT, ModelType.COMPLETION],
    )
    return Provider(name="openai", position=1, provider_entity=provider_entity)


class TestProvider:
    """验证 Provider 的 after 校验器能正确填充模型实体与模型类映射"""

    def test_model_entity_map_filled(self):
        """Provider 初始化后应读取 positions.yaml 并填充模型实体映射"""
        provider = _build_openai_provider()

        assert set(provider.model_entity_map.keys()) == {"gpt-4o", "gpt-4o-mini"}
        assert provider.get_model_entity("gpt-4o").model_name == "gpt-4o"
        assert provider.get_model_entities()

    def test_model_class_map_filled(self):
        """Provider 初始化后应动态导入 Chat/Completion 模型类"""
        provider = _build_openai_provider()

        chat_class = provider.get_model_class(ModelType.CHAT)
        completion_class = provider.get_model_class(ModelType.COMPLETION)

        assert chat_class.__name__ == "Chat"
        assert completion_class.__name__ == "Completion"

    def test_get_unknown_model_entity_raise(self):
        """获取不存在的模型实体应抛出 NotFoundException"""
        provider = _build_openai_provider()

        with pytest.raises(NotFoundException):
            provider.get_model_entity("not-exists")

    def test_get_unknown_model_class_raise(self):
        """获取不存在的模型类型应抛出 NotFoundException"""
        provider = _build_openai_provider()

        with pytest.raises(NotFoundException):
            provider.get_model_class("not-exists")