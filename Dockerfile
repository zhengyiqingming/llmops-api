# 使用 Debian 12 + Python 3.12 作为基础镜像（项目已切换到 uv + Python 3.12）
FROM python:3.12-slim-bookworm AS base

# Python / uv 运行环境配置
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/app/api/.venv \
    TZ=Asia/Shanghai

# 安装运行期系统依赖：
# - libgomp1：torch / sentence-transformers 运行依赖
# - libmagic1：unstructured 文件解析依赖
# - libgl1 / libglib2.0-0：Pillow / 图像处理相关依赖
# - tzdata：容器时区
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        libgomp1 \
        libmagic1 \
        libgl1 \
        libglib2.0-0 \
        tzdata \
        curl \
        poppler-utils \
        libreoffice \
        tesseract-ocr \
        tesseract-ocr-chi-sim \
        tesseract-ocr-eng \
    && rm -rf /var/lib/apt/lists/*

# 安装 uv
RUN pip config set global.index-url https://pypi.tuna.tsinghua.edu.cn/simple \
    && pip install --no-cache-dir uv

WORKDIR /app/api

# 先拷贝依赖描述文件，充分利用 Docker 构建缓存
COPY pyproject.toml uv.lock .python-version ./

# 使用锁文件安装生产依赖（不含开发依赖），保证部署环境可复现
RUN uv sync --frozen --no-dev --no-install-project

# 预装 spaCy 模型，避免运行时联网下载
COPY en_core_web_sm-3.8.0-py3-none-any.whl /tmp/
RUN uv pip install --python /app/api/.venv/bin/python --no-cache-dir /tmp/en_core_web_sm-3.8.0-py3-none-any.whl \
    && rm -f /tmp/en_core_web_sm-3.8.0-py3-none-any.whl

# 二阶段生产环境构建
FROM base AS production

# Flask 运行环境
ENV FLASK_APP=app/http/app.py \
    FLASK_ENV=production \
    FLASK_DEBUG=0 \
    NLTK_DATA=/app/api/internal/core/unstructured/nltk_data \
    HF_ENDPOINT=https://hf-mirror.com \
    PATH="/app/api/.venv/bin:$PATH"

# 拷贝源码
COPY . /app/api

# 拷贝运行脚本并设置可执行权限
COPY docker/entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

# 暴露 API 端口（仅容器网络内使用，由网关 nginx 反代）。声明性，元数据，不映射宿主机
EXPOSE 5001

ENTRYPOINT ["/bin/bash", "/entrypoint.sh"]