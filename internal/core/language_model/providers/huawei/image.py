#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Time : 2026/12/29 17:00
@Author : 751363075@qq.com
@File : image.py
"""
import os
from typing import Optional

from openai import OpenAI


class Image:
    """华为云MaaS文生图模型（OpenAI Images兼容中转站）"""

    def __init__(
            self,
            model: str = "qwen-image",
            api_key: Optional[str] = None,
            base_url: Optional[str] = None,
            **kwargs,
    ):
        # 1.记录模型基础信息，未显式传递时从环境变量读取
        self.model = model
        self.api_key = api_key or os.getenv("HUAWEI_API_KEY")
        self.base_url = base_url or os.getenv("HUAWEI_BASE_URL")

        # 2.初始化OpenAI兼容客户端
        self._client = OpenAI(api_key=self.api_key, base_url=self.base_url)

    def generate_image(
            self,
            prompt: str,
            size: str = "1024x1024",
            n: int = 1,
            **kwargs,
    ) -> list[str]:
        """根据传递的提示词生成图片，并返回图片的URL列表"""
        response = self._client.images.generate(
            model=self.model,
            prompt=prompt,
            size=size,
            n=n,
            **kwargs,
        )
        return [item.url for item in response.data]

    def generate(self, prompt: str, **kwargs) -> list[str]:
        """生成图片的简写方法"""
        return self.generate_image(prompt, **kwargs)