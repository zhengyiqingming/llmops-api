# LLMOps API接口文档

## 环境与依赖（uv + Python 3.12）

本项目已从 pip + requirements 迁移到 [uv](https://docs.astral.sh/uv/)，LangChain 系列升级到 v1。

```bash
# 安装 Python 3.12（如未安装）
uv python install 3.12

# 安装全部依赖（含开发依赖）
uv sync

# 运行 API
uv run flask --app app.http.app run --host 0.0.0.0 --port 5001 --debug

# 运行测试
uv run pytest test/internal -q
```

升级计划与变更说明见 `docs/upgrade/`：

- `langchain-v1-upgrade-plan.md`
- `langchain-v1-migration-guide.md`

## AI应用开发模块
##授权认证
