# Knowledge-base Chat

通用 LLM 对话平台，支持会话管理、对话取消、知识库问答（基于Dify API）。


## 技术栈

### 后端 (`/api`)
- Python + FastAPI
- SQLAlchemy ORM
- Langfuse（可观测性）
- LangChain（RAG 实现）
- 架构：DDD + Clean Architecture

### 前端 (`/web`)

基于[dw-chat-web](https://github.com/dawei1898/dw-chat-web) 二次开发

## 快速开始

### 后端开发

```bash
# 安装依赖（需要先安装 uv）
cd api
uv sync

# 配置环境变量
cp .env.example .env

# 运行数据库迁移
uv run alembic upgrade head

# 启动开发服务器
uv run python app.py
```

后端服务运行在 `http://localhost:8000`

### 前端开发

```bash
cd web
pnpm install
pnpm dev
```

前端服务运行在 `http://localhost:3000`

## 项目结构

```
.
├── api/                    # 后端 API
│   ├── controllers/        # 控制器层（路由和请求处理）
│   ├── services/           # 服务层（业务逻辑）
│   ├── core/               # 核心领域层
│   ├── models/             # 数据模型
│   ├── libs/               # 第三方库集成
│   └── alembic/            # 数据库迁移
├── web/                    # 前端应用
│   ├── app/                # Next.js App Router
│   ├── components/         # React 组件
│   ├── apis/               # API 服务
│   └── public/             # 静态资源
└── docker/                 # TODO: Docker 配置
```


## TODO 列表

- [ ] 实现深度思考和联网搜索
- [ ] 集成 Celery + Redis 异步任务处理
- [ ] 支持附件上传功能
- [ ] 添加多模态支持
- [ ] 实现会话分享
- [ ] 添加高级缓存策略


## 文档

- [API 文档](api/docs/API_Interference.md)
