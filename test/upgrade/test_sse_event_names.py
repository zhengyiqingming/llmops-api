#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""SSE 事件名回归测试：必须输出枚举值（agent_message），而不是 QueueEvent.AGENT_MESSAGE"""
import pathlib

PROJECT_ROOT = pathlib.Path(__file__).parents[2]
SERVICE_FILES = [
    "internal/service/assistant_agent_service.py",
    "internal/service/app_service.py",
    "internal/service/openapi_service.py",
    "internal/service/web_app_service.py",
]


def test_sse_event_name_uses_enum_value():
    for relative_path in SERVICE_FILES:
        content = (PROJECT_ROOT / relative_path).read_text(encoding="utf-8")
        assert "agent_thought.event.value" in content, (
            f"{relative_path} 未使用事件枚举值生成 SSE 事件名"
        )
        assert "agent_thought.event}" not in content