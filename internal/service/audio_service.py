#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Time : 2025/12/22 14:46
@Author : 751363075@qq.com
@File    : audio_service.py
"""
import base64
import json
import logging
import os
from dataclasses import dataclass
from typing import Generator, Union
from uuid import UUID

import requests
from flask import current_app
from injector import inject
from werkzeug.datastructures import FileStorage

from internal.exception import FailException, NotFoundException
from pkg.sqlalchemy import SQLAlchemy
from .app_service import AppService
from .base_service import BaseService
from ..entity.app_entity import AppStatus
from ..entity.conversation_entity import InvokeFrom
from ..model import Account, Message, App, AppConfig, AppConfigVersion
from ..schema.audio_schema import MessageToAudioReq


@inject
@dataclass
class AudioService(BaseService):
    """语音服务，涵盖语音转文本、消息流式输出语音"""
    db: SQLAlchemy
    app_service: AppService

    def audio_to_text(self, audio: FileStorage) -> str:
        """将传递的语音转换成文本"""
        # 1.提取音频文件，并将音频文件转换成FileContent类型
        file_content = audio.stream.read()
        if not file_content:
            raise FailException("音频文件为空")

        # 2. 构造请求，直接调用 DeepSeek 的 ASR 接口
        api_key = os.environ.get("OPENAI_API_KEY")
        url = "https://api.deepseek.com/v1/tools/asr"
        headers = {"Authorization": f"Bearer {api_key}"}

        # 注意：DeepSeek 仅支持 16-bit PCM WAV 或 Ogg Opus。
        # 这里假设上游传入的已经是合规的 wav 文件。
        # 如果源文件是 mp3 等格式，需要先转码。
        files = {"file": ("recording.wav", file_content, "audio/wav")}

        try:
            response = requests.post(url, headers=headers, files=files, timeout=120)
            response.raise_for_status()
        except requests.exceptions.RequestException as e:
            logging.error(f"DeepSeek ASR 请求失败: {e}")
            raise FailException(f"语音识别服务调用失败: {e}")

        result = response.json()
        text = result.get("text")
        if text is None:
            logging.error(f"DeepSeek ASR 响应异常: {result}")
            raise FailException("语音识别返回结果缺少文本内容")

        return text

    def message_to_audio(self, message_id: UUID, account: Account) -> Generator:
        """将消息转换成流式事件输出语音"""
        # 1.根据传递的消息id获取消息并校验权限
        message = self.get(Message, message_id)
        if not message or message.is_deleted or message.answer.strip() == "" or message.created_by != account.id:
            raise NotFoundException("该消息不存在，请核实后重试")

        # 2.校验消息归属的会话状态是否正常
        conversation = message.conversation
        if conversation is None or conversation.is_deleted or conversation.created_by != account.id:
            raise NotFoundException("该消息会话不存在，请核实后重试")

        # 3.定义文本转语音启动配置、音色，默认为开启+echo音色
        enable = True
        voice = "stella"

        # 4.根据会话信息获取会话归属的应用
        # 新增判断：如果会话的 app_id 是辅助 Agent 的 ID，直接走默认 TTS 配置
        assistant_agent_id = current_app.config.get("ASSISTANT_AGENT_ID")
        if str(conversation.app_id) == assistant_agent_id:
            enable = True
            voice = "stella"
        elif message.invoke_from in [InvokeFrom.WEB_APP, InvokeFrom.DEBUGGER]:
            print("conversation.app_id:", conversation.app_id)
            app = self.get(App, conversation.app_id)
            if not app:
                raise NotFoundException("该消息会话归属应用不存在或校验失败，请核实后重试")
            if message.invoke_from == InvokeFrom.DEBUGGER is True and app.account_id != account.id:
                raise NotFoundException("该消息会话归属的应用不存在或校验失败，请核实后重试")
            if message.invoke_from == InvokeFrom.WEB_APP is True and app.status != AppStatus.PUBLISHED:
                raise NotFoundException("该消息会话归属的应用未发布，请核实后重试")

            # 4.根据状态获取不同的配置并判断是否开启文字转语音
            app_config: Union[AppConfig, AppConfigVersion] = (
                app.draft_app_config
                if message.invoke_from == InvokeFrom.DEBUGGER
                else app.app_config
            )
            text_to_speech = app_config.text_to_speech
            enable = text_to_speech.get("enable", False)
            voice = text_to_speech.get("voice", "stella")
        elif message.invoke_from == InvokeFrom.SERVICE_API:
            raise NotFoundException("开放API消息不支持文本转语音服务")

        if enable is False:
            raise FailException("该应用未开始文字转语音功能，请核实后重试")
        # 5.调用tts服务将消息answer转换成流式事件输出语音
        try:
            response = requests.post(
                "https://api.deepseek.com/v1/tools/tts",
                headers={
                    "Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}",
                    "Content-Type": "application/json",
                },
                json={
                    "text": message.answer.strip(),
                    "voice_id": voice,
                    "format": "pcm",  # PCM 原始音频，便于前端播放
                    "filter_markdown": True,  # 去掉 Markdown，避免朗读出符号
                },
                stream=True,  # 关键：流式读取响应体
                timeout=120,
            )
            response.raise_for_status()
        except Exception as error:
            logging.error("DeepSeek 文字转语音失败: %(error)s", {"error": error}, exc_info=True)
            raise FailException("文字转语音失败，请稍后重试")

        # 6.定义内部函数实现流式事件输出
        def tts() -> Generator:
            common_data = {
                "conversation_id": str(conversation.id),
                "message_id": str(message.id),
                "audio": "",
            }
            try:
                # 👇 新增：用于存放残余字节的缓冲区
                buffer = b""
                for chunk in response.iter_content(chunk_size=2048):
                    if not chunk:
                        continue

                    # 👇 核心修复：拼接到缓冲区
                    buffer += chunk

                    # 如果缓冲区字节数为奇数，说明最后一个字节不完整，留给下一次循环
                    if len(buffer) % 2 != 0:
                        chunk_to_process = buffer[:-1]  # 取偶数部分
                        buffer = buffer[-1:]  # 剩下那 1 个字节留底
                    else:
                        chunk_to_process = buffer
                        buffer = b""

                    if not chunk_to_process:
                        continue

                    data = {**common_data, "audio": base64.b64encode(chunk_to_process).decode("utf-8")}
                    yield f"event: tts_message\ndata: {json.dumps(data)}\n\n"
            except Exception as error:
                logging.error("DeepSeek TTS 流式读取中断: %(error)s", {"error": error}, exc_info=True)
            finally:
                # 流结束时，如果 buffer 还有残余（极大概率是 1 个字节），补一个 0x00 字节凑齐
                if len(buffer) % 2 != 0:
                    buffer += b'\x00'
                    data = {**common_data, "audio": base64.b64encode(buffer).decode("utf-8")}
                    yield f"event: tts_message\ndata: {json.dumps(data)}\n\n"

                yield f"event: tts_end\ndata: {json.dumps(common_data)}\n\n"

        # 7.调用tts函数流式事件输出语音数据
        return tts()
