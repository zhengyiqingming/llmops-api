#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Time : 2026/5/8 8:54
@Author : 751363075@qq.com
@File : token_buffer_memory.py
"""
import tiktoken
from dataclasses import dataclass

from langchain_core.messages import AnyMessage, HumanMessage, AIMessage, trim_messages, get_buffer_string
from sqlalchemy import desc

from internal.entity.conversation_entity import MessageStatus
from internal.model import Conversation, Message
from pkg.sqlalchemy import SQLAlchemy
from langchain_core.language_models import BaseLanguageModel


@dataclass
class TokenBufferMemory:
    """基于token技术的缓冲记忆组件"""
    db: SQLAlchemy  # 数据库实例
    conversation: Conversation  # 会话模型
    model_instance: BaseLanguageModel  # BaseLanguageModel是所有大语言模型基类

    def get_history_prompt_messages(
            self,
            max_token_limit: int = 2000,
            messages_limit: int = 10,
    ) -> list[AnyMessage]:
        """根据传递的token限制+消息条数限制获取指定会话模型的历史消息列表"""
        # 1.判断会话模型是否存在，如果不存在则直接返回空列表
        if self.conversation is None:
            return []

        # 2.查询该会话的消息列表，并且使用时间进行倒序，同时匹配答案不为空、匹配会话id、没有软删除、状态是正常
        messages = self.db.session.query(Message).filter(
            Message.conversation_id == self.conversation.id,
            Message.answer != "",
            Message.is_deleted == False,
            Message.status.in_([MessageStatus.NORMAL, MessageStatus.STOP, MessageStatus.TIMEOUT]),
        ).order_by(desc("created_at")).limit(messages_limit).all()
        messages = list(reversed(messages))

        # 3.将messages转换成Langchain消息列表
        prompt_messages = []
        for message in messages:
            prompt_messages.extend([
                self.model_instance.convert_to_human_message(message.query, message.image_urls),
                AIMessage(content=message.answer),
            ])

        # 4. 构造一个临时的 token 计算函数
        def py_token_counter(messages: list) -> int:
            try:
                # 尝试获取 cl100k_base 编码（GPT-3.5/4 标准）
                encoding = tiktoken.get_encoding("cl100k_base")
            except Exception:
                encoding = tiktoken.get_encoding("gpt2")

            num_tokens = 0
            for message in messages:
                # 每条消息自带一些元数据开销（role, name等），近似加 4 个 token
                num_tokens += 4

                content = message.content

                # 纯文本：直接 encode
                if isinstance(content, str):
                    num_tokens += len(encoding.encode(content))

                # 多模态：content 是 list，逐块处理
                elif isinstance(content, list):
                    for block in content:
                        if isinstance(block, str):
                            num_tokens += len(encoding.encode(block))
                        elif isinstance(block, dict):
                            block_type = block.get("type", "")
                            if block_type == "text":
                                text = block.get("text", "")
                                if isinstance(text, str):
                                    num_tokens += len(encoding.encode(text))
                            elif block_type in ("image_url", "image"):
                                # 图片按固定 token 估算，避免 base64 撑爆上下文
                                num_tokens += 85
                            else:
                                # 其他块类型兜底
                                num_tokens += 10

                # 其他类型兜底
                else:
                    num_tokens += len(encoding.encode(str(content)))

            num_tokens += 2  # 每一个回复还有总体的启动 token
            return num_tokens

        # 5.调用LangChain继承的trim_messages函数剪切消息列表
        return trim_messages(
            messages=prompt_messages,
            max_tokens=max_token_limit,
            token_counter=py_token_counter,  # 传入精确计算器
            strategy="last",  # 保留最新的数据，裁切最早的数据
            start_on="human",
            end_on="ai",
        )

    def get_history_prompt_text(
            self,
            human_prefix: str = "Human",
            ai_prefix: str = "AI",
            max_token_limit: int = 2000,
            messages_limit: int = 10,
    ) -> str:
        """根据传递的数据获取指定会话历史消息提示文本（短期记忆的文本形式，用于文本生成模型）"""
        # 1.根据传递的信息获取历史消息列表
        messages = self.get_history_prompt_messages(max_token_limit, messages_limit)

        # 2.调用langchain集成的get_buffer_string()函数将消息列表转换成文本
        return get_buffer_string(messages, human_prefix, ai_prefix)
