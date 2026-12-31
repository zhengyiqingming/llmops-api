# 华为云 MaaS 模型提供者（huawei）

本次新增 `internal/core/language_model/providers/huawei`，接入华为云 MaaS（OpenAI 兼容中转站）。

## 1. 目录与文件

```
providers/huawei/
├── __init__.py
├── chat.py                 # ChatOpenAI + BaseLanguageModel，读取 HUAWEI_API_KEY / HUAWEI_BASE_URL
├── image.py                # Image 类，调用 OpenAI Images 兼容接口生成图片
├── positions.yaml          # 模型加载顺序
├── _asset/icon.svg         # provider 图标
├── deepseek-v4.1-flash.yaml
├── deepseek-v4-pro.yaml
├── glm-5.3.yaml
└── qwen-image.yaml
```

## 2. 模型列表

| 文件 | model | label | model_type | features |
| --- | --- | --- | --- | --- |
| deepseek-v4.1-flash | DeepSeek-V4.1-Flash | 华为多模态模型（DeepSeek V4.1-Flash） | chat | tool_call / agent_thought / image_input |
| deepseek-v4-pro | deepseek-v4-pro | 华为聊天旗舰模型（DeepSeek V4 Pro） | chat | tool_call / agent_thought |
| glm-5.3 | GLM-5.3 | 华为聊天模型（GLM-5.3） | chat | tool_call / agent_thought |
| qwen-image | qwen-image | 华为文生图（qwen-image） | image | - |

`provider` 注册在 `providers.yaml`：

```yaml
- name: huawei
  label: 华为云
  description: 华为云MaaS提供的大模型（OpenAI兼容中转站）...
  icon: icon.svg
  supported_model_types:
    - chat
    - image
```

## 3. 环境变量

```env
HUAWEI_API_KEY=你的华为云MaaS API Key
HUAWEI_BASE_URL=https://api.modelarts-maas.com/v1
```

已同步写入：

- `llmops-api/.env`（本地开发）
- `docker/.env`（生产部署）
- `docker/.env.example`（示例占位）

## 4. 实现说明

- `chat.py` 与文心（wenxin）一致，继承 `ChatOpenAI` + `BaseLanguageModel`，只需替换 key/base_url；`_get_encoding_model` 使用 `gpt-3.5-turbo` 词表规避兼容问题。
- `image.py` 为文生图模型，提供：
  ```python
  Image(model="qwen-image").generate_image(prompt="...", size="1024x1024", n=1)
  ```
  返回图片 URL 列表，使用 `openai` SDK 的 `images.generate`，兼容华为云 MaaS 中转站。
- `ModelType` 新增 `image` 类型；`Provider.model_class_map` 类型放宽为 `Type[Any]`，以同时承载 Chat 与 Image 类。

## 5. 注意事项

1. `attributes.model` 是实际调用模型 ID。若控制台模型 ID 与文档不一致（大小写/版本后缀），调用会返回 model not found，请按控制台“调用示例”修改对应 yaml。
2. `HUAWEI_BASE_URL` 默认使用 `https://api.modelarts-maas.com/v1`；若中转站地址不同，直接修改 `.env`。
3. 当前项目未实现文生图的 UI 调用链路，`qwen-image` 主要用于模型列表展示与后端 `Image` 类调用；在 LLM 节点中请选择 `chat` 类型模型。
4. 华为云 MaaS 的图片生成接口若要求不同的参数（如 `size` 取值），请按控制台文档调整 `qwen-image.yaml` 的 `parameters` 与 `image.py`。