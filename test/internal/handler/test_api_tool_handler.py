#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Time : 2026/3/28 11:38
@Author : 751363075@qq.com
@File : test_api_tool_handler.py
"""
import pytest
from pkg.response import HttpCode
from internal.model import ApiTool, ApiToolProvider

SEED_PROVIDER_ID = "7488a715-d9aa-4f39-87c9-08e05f7845e1"


def _require_provider(db, provider_id: str):
    """测试数据库缺少预置数据时跳过用例"""
    if db.session.get(ApiToolProvider, provider_id) is None:
        pytest.skip(f"测试数据库缺少预置数据: {provider_id}")

openapi_schema_string = """{"description": "查询ip所在地、天气预报、路线规划等高德工具包","server": "https://gaode.example.com","paths": {"/weather": {"get": {"description": "根据传递的城市名获取指定城市的天气预报，例如：广州","operationId": "GetCurrentWeather","parameters": [{"name": "location","in": "query","description": "需要查询天气预报的城市名","required": true,"type": "str"}]}}}}"""


class TestAPIToolHandler:
    """自定义API插件处理器测试类"""

    @pytest.mark.parametrize("openapi_schema", ["123", openapi_schema_string])
    def test_validate_openapi_schema(self, openapi_schema, client):
        resp = client.post("/api-tools/validate-openapi-schema", json={"openapi_schema": openapi_schema})
        assert resp.status_code == 200
        if openapi_schema == "123":
            assert resp.json.get("code") == HttpCode.VALIDATE_ERROR
        elif openapi_schema == openapi_schema_string:
            assert resp.json.get("code") == HttpCode.SUCCESS

    @pytest.mark.parametrize("query", [
        {},
        {"current_page": 2},
        {"search_word": "高德"},
        {"search_word": "慕课工具包"},
    ])
    def test_get_api_tool_providers_with_page(self, query, db, client):
        if query.get("search_word") == "高德":
            provider_count = db.session.query(ApiToolProvider).filter(
                ApiToolProvider.name.like("%高德%")
            ).count()
            if provider_count == 0:
                pytest.skip("测试数据库缺少高德工具包预置数据")
        resp = client.get("/api-tools", query_string=query)
        assert resp.status_code == 200
        if query.get("current_page") == 2:
            assert len(resp.json.get("data").get("list")) == 0
        elif query.get("search_word") == "高德":
            assert len(resp.json.get("data").get("list")) == 2
        elif query.get("search_word") == "慕课工具包":
            assert len(resp.json.get("data").get("list")) == 0
        else:
            assert resp.json.get("code") == HttpCode.SUCCESS

    @pytest.mark.parametrize("provider_id", [
        "7488a715-d9aa-4f39-87c9-08e05f7845e1",
        "7488a715-d9aa-4f39-87c9-08e05f7845e2"
    ])
    def test_get_api_tool_provider(self, provider_id, db, client):
        if provider_id.endswith("1"):
            _require_provider(db, provider_id)
        resp = client.get(f"/api-tools/{provider_id}")
        assert resp.status_code == 200
        if provider_id.endswith("1"):
            assert resp.json.get("code") == HttpCode.SUCCESS
        elif provider_id.endswith("2"):
            assert resp.json.get("code") == HttpCode.NOT_FOUND

    @pytest.mark.parametrize("provider_id, tool_name", [
        ("7488a715-d9aa-4f39-87c9-08e05f7845e1", "YoudaoSuggest123"),
        ("3944eee4-9d5a-4ca5-91c1-e56654cbc1e4", "Imooc")
    ])
    def test_get_api_tool(self, provider_id, tool_name, db, client):
        if tool_name == "YoudaoSuggest123":
            _require_provider(db, provider_id)
            if db.session.query(ApiTool).filter_by(provider_id=provider_id, name=tool_name).count() == 0:
                pytest.skip(f"测试数据库缺少预置工具数据: {provider_id}/{tool_name}")
        resp = client.get(f"/api-tools/{provider_id}/tools/{tool_name}")
        assert resp.status_code == 200
        if tool_name == "YoudaoSuggest123":
            assert resp.json.get("code") == HttpCode.SUCCESS
        elif tool_name == "Imooc":
            assert resp.json.get("code") == HttpCode.NOT_FOUND

    def test_create_api_tool_provider(self, client, db):
        data = {
            "name": "慕课学习工具包",
            "icon": "https://cdn.imooc.com/icon.png",
            "openapi_schema": "{\"description\":\"查询ip所在地、天气预报、路线规划等高德工具包\",\"server\":\"https://gaode.example.com\",\"paths\":{\"/weather\":{\"get\":{\"description\":\"根据传递的城市名获取指定城市的天气预报，例如：广州\",\"operationId\":\"GetCurrentWeather\",\"parameters\":[{\"name\":\"location\",\"in\":\"query\",\"description\":\"需要查询天气预报的城市名\",\"required\":true,\"type\":\"str\"}]}},\"/ip\":{\"post\":{\"description\":\"根据传递的ip查询ip归属地\",\"operationId\":\"GetCurrentIp\",\"parameters\":[{\"name\":\"ip\",\"in\":\"request_body\",\"description\":\"需要查询所在地的标准ip地址，例如:201.52.14.23\",\"required\":true,\"type\":\"str\"}]}}}}",
            "headers": [{"key": "Authorization", "value": "Bearer access_token"}]
        }
        resp = client.post("/api-tools", json=data)
        assert resp.status_code == 200

        from internal.model import ApiToolProvider
        api_tool_provider = db.session.query(ApiToolProvider).filter_by(name="慕课学习工具包").one_or_none()
        assert api_tool_provider is not None

    def test_update_api_tool_provider(self, client, db):
        provider_id = SEED_PROVIDER_ID
        _require_provider(db, provider_id)
        data = {
            "name": "test_update_api_tool_provider",
            "icon": "https://cdn.imooc.com/icon.png",
            "openapi_schema": "{\"description\":\"查询ip所在地、天气预报、路线规划等高德工具包\",\"server\":\"https://gaode.example.com\",\"paths\":{\"/weather\":{\"get\":{\"description\":\"根据传递的城市名获取指定城市的天气预报，例如：广州\",\"operationId\":\"GetCurrentWeather\",\"parameters\":[{\"name\":\"location\",\"in\":\"query\",\"description\":\"需要查询天气预报的城市名\",\"required\":true,\"type\":\"str\"}]}},\"/ip\":{\"post\":{\"description\":\"根据传递的ip查询ip归属地\",\"operationId\":\"GetLocationForIp\",\"parameters\":[{\"name\":\"ip\",\"in\":\"request_body\",\"description\":\"需要查询所在地的标准ip地址，例如:201.52.14.23\",\"required\":true,\"type\":\"str\"}]}}}}",
            "headers": [{"key": "Authorization", "value": "Bearer access_token"}]
        }
        resp = client.post(f"/api-tools/{provider_id}", json=data)
        assert resp.status_code == 200

        from internal.model import ApiToolProvider
        api_tool_provider = db.session.query(ApiToolProvider).get(provider_id)
        assert api_tool_provider.name == data.get("name")

    def test_delete_api_tool_provider(self, client, db):
        provider_id = SEED_PROVIDER_ID
        _require_provider(db, provider_id)
        resp = client.post(f"/api-tools/{provider_id}/delete")
        assert resp.status_code == 200

        from internal.model import ApiToolProvider
        api_tool_provider = db.session.query(ApiToolProvider).get(provider_id)
        assert api_tool_provider is None
