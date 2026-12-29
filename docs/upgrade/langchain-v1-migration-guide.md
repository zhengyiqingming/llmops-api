# LangChain v1 迁移变更说明（开发者阅读版）

本文档记录 `llmops-api` 从 LangChain v0.2 升级到 v1.x 的**全部变更点、原因、替代写法与验证方法**。
配套计划见 `langchain-v1-upgrade-plan.md`。

> 重要：本次升级**未提交代码**，且执行环境无法访问 PyPI，因此 `uv.lock` 需在本地执行 `uv lock` 生成；`ChatTongyi` 等社区集成需在本地安装后确认是否仍可用。

---

## 1. 目标依赖矩阵

| 依赖 | 升级前 | 升级后（约束） | 说明 |
| --- | --- | --- | --- |
| Python | 3.10 | 3.12（`>=3.12,<3.13`） | LangGraph 1.3+ 要求 ≥3.11，选 3.12 |
| langchain | 0.2.17 | `>=1.7,<2` | v1 核心 |
| langchain-core | 0.2.43 | `>=1.8,<2` | 移除 `pydantic_v1` |
| langgraph | 0.2.67 | `>=1.2,<2` | 手写图兼容 |
| langchain-community | 0.2.19 | 自动解析（下限 0.2.19） | 需要与 core 1.x 兼容的新版 |
| langchain-classic | 无 | `>=1.0,<2` | 承载 `CacheBackedEmbeddings`、`EnsembleRetriever` |
| langchain-openai | 0.1.25 | 自动解析 | OpenAI/DeepSeek/文心 Provider |
| langchain-ollama | 0.1.3 | 自动解析 | Ollama Provider |
| langchain-huggingface | 0.0.3 | 自动解析 | Embedding |
| langchain-weaviate | 0.0.3 | 自动解析 | 向量库 |
| langchain-text-splitters | 0.2.4 | 自动解析 | 文本切分 |
| pydantic | 2.10.6（混用 v1 兼容层） | `>=2.10,<3` | 统一 v2 |
| transformers | 4.48.1（硬锁） | `>=4.48.1` | 避免与 Python 3.12 / torch 冲突 |
| sentence-transformers | 2.7.0（硬锁） | `>=3.0.0` | 适配新 transformers |
| pywin32 | 308（硬锁） | `>=308` | Windows 子依赖 |

依赖清单迁移到 `pyproject.toml` 的 `[project.dependencies]`，开发依赖放入 `[dependency-groups].dev`。

---

## 2. 依赖管理变更（pip → uv）

### 2.1 新增文件

- `pyproject.toml`
- `.python-version`（内容：`3.12`）
- `uv.lock`（本地执行 `uv lock` 生成，本次因网络限制未生成）

### 2.2 常用命令

```bash
# 安装 Python 3.12（uv 自动下载）
uv python install 3.12

# 创建/同步虚拟环境（含开发依赖）
uv sync

# 仅生产依赖
uv sync --no-dev

# 运行测试
uv run pytest test/internal -q

# 启动 API
uv run flask --app app.http.app run --host 0.0.0.0 --port 5001 --debug

# 数据库迁移
uv run flask --app app.http.app db upgrade
```

### 2.3 Dockerfile 调整

基础镜像从 `python:3.10-slim-bookworm` 改为 `python:3.12-slim-bookworm`，安装方式改为：

```dockerfile
COPY pyproject.toml uv.lock ./
RUN pip install uv && uv sync --frozen --no-dev --no-install-project
```

> `uv.lock` 首次生成前，可先临时使用 `uv sync`（不加 `--frozen`）。

---

## 3. Pydantic v2 统一清单

### 3.1 导入替换（34 个文件）

```python
# 之前
from langchain_core.pydantic_v1 import BaseModel, Field
from langchain_core.pydantic_v1 import PrivateAttr
# 之后
from pydantic import BaseModel, Field
from pydantic import PrivateAttr
```

涉及目录：`internal/core/agent`、`internal/core/language_model`、`internal/core/retrievers`、`internal/core/tools/builtin_tools`、`internal/core/workflow`、`internal/entity`、`internal/lib`、`internal/service`。

### 3.2 校验器写法对照

| v1 写法 | v2 写法 |
| --- | --- |
| `@validator("name")` | `@field_validator("name")` + `@classmethod` |
| `@validator("url", pre=True, always=True)` | `@field_validator("url", mode="before")` + `@classmethod` |
| `@root_validator(pre=True)` | `@model_validator(mode="before")` + `@classmethod`（参数仍为 `cls, values`） |
| `@root_validator(pre=False, skip_on_failure=True)` | `@model_validator(mode="after")`（参数 `self`，返回 `self`） |

已迁移文件：

- `internal/core/workflow/entities/variable_entity.py`（3 个字段校验器）
- `internal/core/workflow/entities/workflow_entity.py`（工作流配置整体校验）
- `internal/core/workflow/nodes/dataset_retrieval/dataset_retrieval_entity.py`（2 个）
- `internal/core/workflow/nodes/http_request/http_request_entity.py`（3 个）
- `internal/core/workflow/nodes/llm/llm_entity.py`（1 个）
- `internal/core/workflow/nodes/template_transform/template_transform_entity.py`（1 个）
- `internal/core/workflow/nodes/tool/tool_entity.py`（1 个）
- `internal/core/language_model/entities/provider_entity.py`（Provider 初始化）
- `internal/core/language_model/language_model_manager.py`（管理器初始化）

### 3.3 配置写法对照

```python
# 之前
class Config:
    arbitrary_types_allowed = True
    use_enum_values = True
    allow_population_by_field_name = True
    json_encoders = {...}

# 之后
model_config = ConfigDict(
    arbitrary_types_allowed=True,
    use_enum_values=True,
    populate_by_name=True,
    json_encoders={...},
)
```

涉及：

- `internal/core/agent/agents/base_agent.py`
- `internal/core/language_model/entities/provider_entity.py`
- `internal/core/workflow/entities/node_entity.py`（`BaseNodeData`、`NodeResult`）

### 3.4 序列化对照

```python
input.dict()                 # v1
input.model_dump()           # v2
retrieval_config.dict()      # v1
retrieval_config.model_dump()# v2
```

涉及：`internal/core/workflow/workflow.py`、`internal/core/workflow/nodes/dataset_retrieval/dataset_retrieval_node.py`、`internal/lib/helper.py`。

### 3.5 枚举调整

`NodeType` 由 `Enum` 改为 `str, Enum`，原因：

- Pydantic v2 对枚举校验/序列化更严格；
- 代码中存在 `node_data.node_type == NodeType.START.value` 的字符串比较；
- `str, Enum` 可安全参与 JSON 序列化。

`NodeStatus` 原本即 `str, Enum`，保持不变。

---

## 4. LangChain / LangGraph 变更

### 4.1 legacy 导入迁移

| 变更前 | 变更后 | 文件 |
| --- | --- | --- |
| `from langchain.embeddings import CacheBackedEmbeddings` | `from langchain_classic.embeddings import CacheBackedEmbeddings` | `internal/service/embeddings_service.py` |
| `from langchain.retrievers import EnsembleRetriever` | `from langchain_classic.retrievers import EnsembleRetriever` | `internal/service/retrieval_service.py` |

原因：LangChain v1 精简了 `langchain` 命名空间，legacy 组件迁入 `langchain-classic`（安装包名 `langchain-classic`，导入名 `langchain_classic`）。

### 4.2 删除的无效导入

`internal/core/language_model/entities/provider_entity.py` 中：

```python
from langchain_core.prompts.string import DEFAULT_VALIDATOR_MAPPING
```

该导入未被使用，且属于 core 内部实现，v1 不保证存在，已删除。

### 4.3 保留的 LangGraph 手写实现（重要）

按照需求，以下实现**未改为** `langchain.agents.create_agent`：

- `internal/core/workflow/workflow.py`：`Workflow` 继承 `BaseTool`，内部使用 `StateGraph(WorkflowState)` 手工添加节点/边并编译。
- `internal/core/agent/agents/function_call_agent.py`：`StateGraph(AgentState)` + `add_node` + `add_conditional_edges` + `END`。
- `internal/core/agent/agents/react_agent.py`：继承 `FunctionCallAgent`，重写记忆召回与 LLM 节点。
- `internal/core/agent/entities/agent_entity.py`：`AgentState(MessagesState)` 扩展 `task_id`、`iteration_count`、`history`、`long_term_memory`。
- 短期/长期记忆：`_long_term_memory_recall_node`、`RemoveMessage` + 历史消息拼接逻辑保持不变。
- 工具：`BaseTool` 子类、`StructuredTool`、`bind_tools` 保持不变。
- RAG：`SemanticRetriever`、`FullTextRetriever`、`EnsembleRetriever`、`WeaviateVectorStore` 保持不变。

LangGraph 1.x 对 `StateGraph`、`END`、`MessagesState`、`CompiledStateGraph` 保持向后兼容，因此无需改写图结构。

### 4.4 Agent 状态兼容

- `AgentState(MessagesState)` 继续使用。若本地安装的 LangGraph 版本对 `MessagesState` 发出弃用警告，可平滑替换为：

```python
from typing import Annotated, TypedDict
from langgraph.graph.message import add_messages
from langchain_core.messages import AnyMessage

class AgentState(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]
    task_id: UUID
    iteration_count: int
    history: list[AnyMessage]
    long_term_memory: str
```

本次未改动，以保持“原始写法”。

### 4.5 社区集成风险点

| 集成 | 位置 | 风险 | 处理 |
| --- | --- | --- | --- |
| `ChatTongyi` | `internal/core/language_model/providers/tongyi/chat.py` | `langchain-community` 新版可能移除该模块 | 安装后验证；不可用则改用 `ChatOpenAI` + `base_url=https://dashscope.aliyuncs.com/compatible-mode/v1` |
| `DallEAPIWrapper` / `GoogleSerperRun` / `WikipediaQueryRun` / `DuckDuckGoSearchRun` | `internal/core/tools/builtin_tools` | 社区工具迁移/重命名 | 安装后逐个导入验证，必要时改用新路径 |
| `RedisStore` | `internal/service/embeddings_service.py` | `langchain_community.storage` 仍保留 | 安装后验证 |
| `WeaviateVectorStore` | `internal/core/retrievers` | `langchain-weaviate` 需要新版 | 由 `uv` 解析配套版本 |

### 4.6 uv 环境实测后的连带修复

在本地 `uv sync` 后运行测试，发现以下与升级强相关的兼容问题，已一并修复：

| 问题 | 文件 | 修复 |
| --- | --- | --- |
| marshmallow 4 移除了 `default`/`missing` 参数 | `internal/schema/api_tool_schema.py` | 4 处出参字段 `default=` 改为 `dump_default=`（入参用 `load_default=`） |
| uv 虚拟环境不安装 pip，代码却引用了 `pip._internal` | `internal/core/file_extractor/file_extractor.py` | 删除未使用的 `pip._internal.utils.temp_dir` 与 mariadb `loader` 导入 |
| Pydantic v2 要求覆盖基类字段必须带类型注解 | `time/current_time.py`、`gaode/gaode_weather.py`、`pptx/markdown_to_pptx.py` | `name: str`、`description: str` |
| Pydantic v2 默认不校验 `default_factory` 返回值，默认 dict 未转成模型 | `variable_entity.py`、`node_entity.py` | `VariableEntity.value` 加 `validate_default=True`；`BaseNodeData.position` 默认工厂改为 `Position` 实例 |
| 测试 fixture 硬编码 JWT 已过期 | `test/conftest.py` | 使用 `JWT_SECRET_KEY` 动态签发 2 天有效期 token |
| `db` fixture 把全局 `_db.session` 替换为绑定临时连接的 scoped_session，结束后未恢复，后续测试复用已关闭连接 | `test/conftest.py` | 保存 `original_session`，在 finally 中回滚、关闭、remove 后恢复 `_db.session` |
| Pydantic v2 的 `field_validator` 缺少 `@classmethod` | `openapi_schema.py`、`category_entity.py` | 补齐 `@classmethod`，避免接口 500 |
| 工具参数读取使用 Pydantic v1 的 `__fields__`/`field_info`/`required`/`outer_type_` | `internal/service/builtin_tool_service.py` | 改为 `model_fields`、`description`、`is_required()`、`annotation`（含 Optional 解包） |
| 测试使用了不存在的路由 `/apps/{id}/debug` | `test/internal/handler/test_app_handle.py` | 改为实际路由 `/apps/{id}/conversations` |
| 旧测试依赖固定 seed 数据（provider/tool id），数据库无数据时误报失败 | `test/internal/handler/test_api_tool_handler.py` | 数据缺失时明确 `pytest.skip`，保留有数据时的真实断言 |
| `test_completion` 依赖固定种子应用（app 表无 `6fa459ea-...`） | `test/internal/handler/test_app_handle.py` | 应用不存在时 `pytest.skip`，存在时保留原断言 |
| LangChain v1 的 `Runnable` 新增 `name: str \| None` 注解，Pydantic v2 多继承时被收集为必填字段 | `internal/core/agent/agents/base_agent.py` | `BaseAgent` 显式声明 `name: Optional[str] = None`，避免 `FunctionCallAgent` 构造报 `name Field required` |
| SSE 事件名直接格式化 `str, Enum`，实际输出 `QueueEvent.AGENT_MESSAGE`，前端按 `agent_message` 匹配失败 | `assistant_agent_service.py`、`app_service.py`、`openapi_service.py`、`web_app_service.py` | 统一改为 `agent_thought.event.value`，恢复流式片段聚合与答案累积 |
| 工具调用轮的空 content 片段产生空白“智能体消息” | `internal/core/agent/agents/function_call_agent.py`、`llmops-ui/src/components/AgentThought.vue` | 后端跳过空片段并兼容 content blocks；前端过滤 `trim()` 为空的 `agent_message` 条目 |
| 知识库检索报 `400 Access denied ... overdue payment` | `internal/service/embeddings_service.py`（阿里云百炼 `text-embedding-v3`） | 外部账号状态问题，需在百炼控制台充值/开通该模型；代码已按工具错误容错，无需修改 |
| 工作流卡片/节点在窄屏、DevTools 或浏览器缩放时图标消失、文字溢出 | `llmops-ui` 工作流 ListView/DetailView、8 个画布节点、ModelConfig | 图标加 `flex-shrink-0` 与默认图标兜底；标题/标识/知识库名/模型名加 `truncate`/`min-w-0`；列表列宽改响应式 `xs/sm/md/lg` |

> marshmallow 4 的判断规则：`XxxReq/CreateXxxReq/UpdateXxxReq`（load 入参）用 `load_default`；`XxxResp/GetXxxResp`（dump 出参）用 `dump_default`；SQLAlchemy 模型、Pydantic Field、函数参数默认值保持不变。

---

## 5. 逐文件变更索引

| 文件 | 变更 |
| --- | --- |
| `pyproject.toml` | 新增，uv 依赖定义与 pytest 配置 |
| `.python-version` | 新增，固定 3.12 |
| `Dockerfile` | Python 3.12 + uv 安装 |
| 34 个 `internal/**/*.py` | `langchain_core.pydantic_v1` → `pydantic` |
| `internal/core/workflow/entities/variable_entity.py` | `field_validator` + `@classmethod` |
| `internal/core/workflow/entities/workflow_entity.py` | `model_validator(mode="before")` |
| `internal/core/workflow/entities/node_entity.py` | `ConfigDict`、`populate_by_name`、`NodeType(str, Enum)` |
| `internal/core/workflow/nodes/*/*_entity.py` | `field_validator` + `mode="before"` |
| `internal/core/workflow/nodes/dataset_retrieval/dataset_retrieval_node.py` | `.dict()` → `.model_dump()` |
| `internal/core/workflow/workflow.py` | `.dict()` → `.model_dump()` |
| `internal/core/language_model/entities/provider_entity.py` | `ConfigDict`、`model_validator(mode="after")`、删除无用导入 |
| `internal/core/language_model/language_model_manager.py` | `model_validator(mode="after")` |
| `internal/core/agent/agents/base_agent.py` | `ConfigDict` |
| `internal/lib/helper.py` | `.dict()` → `.model_dump()` |
| `internal/service/embeddings_service.py` | `langchain_classic.embeddings` |
| `internal/service/retrieval_service.py` | `langchain_classic.retrievers` |
| `internal/schema/api_tool_schema.py` | marshmallow `default=` → `dump_default=` |
| `internal/core/file_extractor/file_extractor.py` | 移除 `pip._internal` 等无效导入 |
| `internal/core/tools/builtin_tools/providers/{time,gaode,pptx}` | 工具 `name`/`description` 增加类型注解 |
| `test/conftest.py` | JWT token 动态签发 |
| `test/internal/core/**` | 新增领域逻辑单测 |
| `docs/upgrade/*.md` | 计划与迁移文档 |

前端 `llmops-ui`：不依赖 LangChain，接口协议未变，无需改动。

---

## 6. 数据库 / Docker 联调

### 6.1 本地 compose（PostgreSQL + Redis + Weaviate）

```yaml
services:
  postgres:
    image: postgres:16
    environment:
      POSTGRES_PASSWORD: llmops123456
      POSTGRES_DB: llmops
    ports: ["5432:5432"]
  redis:
    image: redis:7
    command: ["redis-server", "--requirepass", "llmops123456"]
    ports: ["6379:6379"]
  weaviate:
    image: semitechnologies/weaviate:1.27.0
    ports: ["8080:8080"]
    environment:
      QUERY_DEFAULTS_LIMIT: "25"
      AUTHENTICATION_ANONYMOUS_ACCESS_ENABLED: "true"
      PERSISTENCE_DATA_PATH: "/var/lib/weaviate"
      DEFAULT_VECTORIZER_MODULE: "none"
```

### 6.2 环境变量

参照 `.env`，将 `SQLALCHEMY_DATABASE_URI`、`REDIS_HOST`、`WEAVIATE_HTTP_HOST` 指向本地容器。

### 6.3 验证顺序

1. `uv run flask --app app.http.app db upgrade`
2. `uv run pytest test/internal -q`
3. 启动 API，验证登录/应用/知识库/工作流接口。

> 本次执行环境未检测到 Docker CLI，且无法访问 PyPI，故未实际完成容器联调；请在本地按上述步骤执行并记录结果。

---

## 7. 验证与自查

```bash
# 1. 检查 v0.2 残留
rg "langchain_core\.pydantic_v1|@validator|@root_validator|class Config|\.dict\(\)" llmops-api/internal

# 2. 检查 legacy 导入
rg "from langchain\.(embeddings|retrievers|chains|memory)" llmops-api/internal

# 3. 语法检查
uv run python -m compileall internal

# 4. 测试
uv run pytest test/internal -q
```

---

## 8. 后续待办（Review 时确认）

1. 生成并提交 `uv.lock`（本环境无网络）。
2. 确认 `ChatTongyi` / 社区工具在最新 `langchain-community` 中的可用性。
3. 旧 `requirements.in` / `requirements.txt` / `requirements-dev.*` 已删除，依赖以 `pyproject.toml` 为唯一来源。
4. 补充 Agent 图构建、工作流端到端测试（需要真实 LLM/数据库）。
5. 若 `BaseLanguageModel` 在 core 1.x 产生弃用警告，评估迁移到 `BaseChatModel`。