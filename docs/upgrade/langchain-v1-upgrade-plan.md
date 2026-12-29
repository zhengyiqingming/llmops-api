# LangChain v0.2 → v1.x 升级实施计划

> 适用项目：`llmops-api`（Flask + LangChain v0.2 + LangGraph 0.2）
> 目标版本：LangChain 1.7.x / LangChain-Core 1.8.x / LangGraph 1.2.x / Pydantic 2.x / Python 3.12
> 文档状态：已按计划完成代码与依赖改造，**未提交代码**，等待本地安装依赖后执行联调验证。

---

## 1. 升级目标

| 编号 | 目标 | 验收标准 |
| --- | --- | --- |
| G1 | LangChain 全家桶升级到 v1 最新版 | `langchain`、`langchain-core`、`langchain-community`、`langchain-classic`、`langchain-openai`、`langchain-ollama`、`langchain-huggingface`、`langchain-weaviate`、`langchain-text-splitters`、`langgraph` 均为 1.x/兼容版本，无 v0.2 残留 |
| G2 | 依赖管理迁移到 `uv` | 根目录提供 `pyproject.toml`、`.python-version`、`uv.lock`；`uv sync` 可创建环境 |
| G3 | Python 版本切换到 3.12 | `.python-version` 为 `3.12`，`requires-python = ">=3.12,<3.13"` |
| G4 | Pydantic 统一 v2 写法 | 代码中不再出现 `langchain_core.pydantic_v1`、`@validator`、`@root_validator`、`class Config`、`.dict()` |
| G5 | 保留原有架构写法 | 工作流仍使用 LangGraph `StateGraph` 构建；Agent、短期/长期记忆、Tool、RAG 检索均为原实现，仅做兼容适配 |
| G6 | 完善单元测试 | 新增工作流实体、变量实体、知识库节点、语言模型 Provider 等纯逻辑测试，并提供数据库联调说明 |
| G7 | 文档化 | 本计划 + `langchain-v1-migration-guide.md` 迁移说明 |

---

## 2. 现状盘点（升级前）

### 2.1 依赖现状

- 依赖由 `requirements.in` / `requirements.txt` + pip 管理。
- Python 3.10（Dockerfile 基础镜像 `python:3.10-slim-bookworm`）。
- 核心版本：
  - `langchain==0.2.17`
  - `langchain-core==0.2.43`
  - `langgraph==0.2.67`
  - `langchain-community==0.2.19`
  - `pydantic==2.10.6`（但业务代码大量使用 `langchain_core.pydantic_v1`）

### 2.2 代码受影响面

- **Pydantic 兼容层导入**：34 个文件使用 `langchain_core.pydantic_v1`，覆盖 Agent、工作流实体、语言模型实体、内置工具、检索器、Service 层。
- **Pydantic v1 语法**：
  - `@validator` / `@root_validator`：9 处（变量实体、工作流配置、知识库节点、HTTP 节点、LLM 节点、模板转换节点、工具节点、Provider、LanguageModelManager）。
  - `class Config` + `allow_population_by_field_name`：4 处（`base_agent.py`、`provider_entity.py`、`node_entity.py` 两处）。
  - `.dict()`：3 处（`workflow.py`、`dataset_retrieval_node.py`、`internal/lib/helper.py`）。
- **LangChain 旧命名空间（v1 已移入 `langchain-classic`）**：
  - `internal/service/embeddings_service.py`：`from langchain.embeddings import CacheBackedEmbeddings`
  - `internal/service/retrieval_service.py`：`from langchain.retrievers import EnsembleRetriever`
- **内部 API**：`provider_entity.py` 导入了未使用的 `langchain_core.prompts.string.DEFAULT_VALIDATOR_MAPPING`，v1 中该内部符号不保证存在。
- **LangGraph 使用面**：
  - `StateGraph`、`CompiledStateGraph`、`END`、`MessagesState`
  - 工作流图（`Workflow`）与 Agent 图（`FunctionCallAgent`）均手写 `StateGraph`，**不依赖** `create_react_agent`。
- **社区集成**：
  - `langchain_community.chat_models.tongyi.ChatTongyi`（通义千问）
  - `langchain_community.tools`（DuckDuckGo、GoogleSerper、Wikipedia、DALL·E）
  - `langchain_community.storage.RedisStore`
- **测试现状**：仅 3 个 Handler 测试，依赖真实数据库，缺少核心领域逻辑测试。

### 2.3 LangChain v1 / LangGraph 1.x 关键变化

1. `langchain_core.pydantic_v1` 兼容层被删除，必须使用 Pydantic v2。
2. `langchain` 命名空间精简，`chains`、`memory`、`retrievers`、`embeddings` 等 legacy 模块迁移到 `langchain-classic`。
3. `langgraph.prebuilt.create_react_agent` 弃用，推荐 `langchain.agents.create_agent`（本项目**不使用** prebuilt，保留原有手写图）。
4. LangGraph 1.0 起要求 Python ≥ 3.10；LangGraph 1.3 起要求 Python ≥ 3.11，因此本项目选用 3.12。
5. `Message.text` 属性化、节点名 `agent → model` 等变化仅影响使用 `create_agent` / 事件流的代码，本项目不受影响。
6. 需要 `langchain-core` 1.x 的集成包版本（community 新版、weaviate/huggingface/openai/ollama 对应 1.x）。

---

## 3. 实施阶段与步骤

### 阶段 0：基线与环境准备

1. 记录升级前 `git status` 与测试基线（避免与本地未提交改动混淆）。
2. 安装/确认 `uv`（本项目验证环境：`uv 0.14.0`）。
3. 安装 Python 3.12（`uv python install 3.12`）。
4. 准备 PostgreSQL / Redis / Weaviate（本地 Docker 或已有远程实例）。

### 阶段 1：依赖切换（uv + Python 3.12）

1. 新增 `pyproject.toml`：
   - `requires-python = ">=3.12,<3.13"`。
   - LangChain 系列使用允许自动解析最新兼容版本的约束（`langchain>=1.7,<2` 等）。
   - 其余依赖从 `requirements.in` 平移，去掉互相冲突的硬锁（如 `transformers==4.48.1`）。
2. 新增 `.python-version` = `3.12`。
3. 执行 `uv lock` 生成 `uv.lock`，`uv sync` 安装。
4. 更新 `Dockerfile` 为 `python:3.12-slim-bookworm` + `uv sync --frozen --no-dev`。
5. 旧 `requirements*.in/txt` 保留一版用于对比，后续确认无误后删除（见迁移文档“待办”）。

### 阶段 2：Pydantic v2 统一

1. 全局替换导入：
   - `langchain_core.pydantic_v1` → `pydantic`（`BaseModel`、`Field`、`PrivateAttr`、`create_model`）。
2. 校验器迁移：
   - `@validator(..., pre=True, always=True)` → `@field_validator(..., mode="before")` + `@classmethod`。
   - `@validator(...)` → `@field_validator(...)` + `@classmethod`。
   - `@root_validator(pre=True)` → `@model_validator(mode="before")`（保留 `cls`，返回 dict）。
   - `@root_validator(pre=False)` → `@model_validator(mode="after")`（改为实例方法，返回 `self`）。
3. 配置迁移：
   - `class Config: use_enum_values/...` → `model_config = ConfigDict(...)`。
   - `allow_population_by_field_name` → `populate_by_name`。
4. 序列化迁移：
   - `.dict()` → `.model_dump()`。
5. 枚举：`NodeType(Enum)` → `NodeType(str, Enum)`，避免 JSON 序列化与 pydantic 校验差异。

### 阶段 3：LangChain / LangGraph 兼容适配

1. legacy 导入迁移到 `langchain-classic`：
   - `CacheBackedEmbeddings`
   - `EnsembleRetriever`
2. 删除对 `langchain_core.prompts.string.DEFAULT_VALIDATOR_MAPPING` 的无用引用。
3. 保留原有：
   - `StateGraph` 工作流（`internal/core/workflow/workflow.py`）。
   - Agent 图（`internal/core/agent/agents/function_call_agent.py`、`react_agent.py`）。
   - `MessagesState` 扩展状态。
   - 长期/短期记忆、Tool 调用、RAG 检索链路。
4. 逐个验证 Provider：
   - OpenAI / DeepSeek / 文心（OpenAI 兼容）不受影响。
   - 通义千问 `ChatTongyi`：优先验证 `langchain-community` 是否仍提供；若被移除，改为 `ChatOpenAI` + DashScope 兼容端点（需在迁移文档记录）。

### 阶段 4：测试完善

1. 新增纯逻辑单元测试（不依赖数据库/网络）：
   - `test/internal/core/workflow/entities/test_variable_entity.py`
   - `test/internal/core/workflow/entities/test_workflow_entity.py`
   - `test/internal/core/workflow/nodes/test_dataset_retrieval_entity.py`
   - `test/internal/core/language_model/entities/test_provider_entity.py`
2. 保留已有 Handler 测试；数据库联调使用 `test/conftest.py` 的事务回滚 fixture。
3. 运行：
   - `uv run pytest test/internal -q`
   - `uv run pytest --cov=internal test`

### 阶段 5：数据库与 Docker 联调

1. 若本机可用 Docker：启动 PostgreSQL / Redis / Weaviate（见迁移文档中的 compose 片段）。
2. 执行迁移：`uv run flask --app app.http.app db upgrade`。
3. 验证登录、应用创建、知识库检索、工作流运行。
4. 若本机无 Docker：使用 `.env` 指向已有实例，并记录未完成项。

### 阶段 6：文档与自查

1. 完成本计划与迁移说明。
2. 全仓扫描 v0.2 残留：`langchain_core.pydantic_v1`、`@validator`、`class Config`、`.dict()`、`from langchain.embeddings/retrievers`。
3. 不提交代码（需求 9），仅保留工作区改动等待 Review。

---

## 4. 风险与回滚

| 风险 | 影响 | 应对 |
| --- | --- | --- |
| 第三方集成包尚无 core 1.x 兼容版本 | 安装失败/运行报错 | 降低对应包版本约束、替换为 OpenAI 兼容端点，或在迁移文档记录临时替代 |
| `BaseLanguageModel` / `Serializable` 多继承在 Pydantic v2 下 MRO 冲突 | Agent 初始化失败 | 改用 `BaseChatModel` 或显式 `model_config`，补充 Agent 构建单测 |
| `langchain-community` 的 Tongyi/DuckDuckGo 等工具被移除 | Provider/工具不可用 | 使用官方新包或自实现轻量包装（保持接口不变） |
| 工作流节点枚举由 `Enum` 改为 `str, Enum` 后比较逻辑变化 | 节点类型判断异常 | 保留 `use_enum_values=True`，补充工作流实体测试 |
| Python 3.12 下科学计算/向量库 wheel 缺失 | 安装失败 | 优先使用官方 wheel；必要时升级 `faiss-cpu`、`sentence-transformers` |

**回滚策略**：升级改动集中在依赖文件与 `internal/` 源码，未提交；如需回滚，直接 `git checkout -- .` 恢复。

---

## 5. 验收清单

- [ ] `uv sync` 成功，Python 版本为 3.12。
- [ ] `uv run python -c "import langchain, langgraph, pydantic; ..."` 版本符合预期。
- [ ] 全仓无 `langchain_core.pydantic_v1` / `@validator` / `@root_validator` / `class Config` / `.dict()`。
- [ ] `uv run pytest test/internal -q` 通过。
- [ ] 应用可启动，登录/应用/知识库/工作流接口冒烟通过。
- [ ] Docker 数据库联调完成（或记录环境限制）。
- [ ] 迁移文档与代码一致。