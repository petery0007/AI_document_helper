# DocSmart — 智能文档知识库问答系统

基于 RAG（检索增强生成）的企业级文档知识库问答系统。支持上传 PDF / Word / TXT 文档，自动解析切分并向量化入库，通过大模型对文档内容进行精准问答，答案附带原文引用片段，支持多轮会话与流式输出。

---

## 一、核心功能

### 文档管理
- 支持 `.pdf`、`.docx`、`.doc`、`.txt` 多格式文档上传
- 自动解析文本 → 递归字符切分（默认 chunk 500 / overlap 50）→ 向量化 → 写入 Milvus
- 文档元数据（文件名、类型、分块数、状态、上传时间）持久化到 SQLite
- 文档列表查询、删除（同时清理 Milvus 向量与 SQLite 记录）
- 入库状态跟踪：`processing` / `completed` / `failed`

### 智能问答（RAG）
- 语义检索 Top-K 相关片段，拼接为上下文交由大模型作答
- 严格约束提示词：仅基于检索上下文回答，无答案时明确拒答，抑制模型幻觉
- 答案返回引用的原文片段（references），前端以气泡形式展示来源
- 支持按文档范围检索（`doc_id` 过滤），也可全库检索
- 支持多轮对话，自动携带最近 6 条历史消息

### 会话管理
- 新建 / 列表 / 删除会话，会话与文档可绑定
- 首条提问时调用大模型自动生成不超过 12 字的会话标题，失败自动兜底截取
- 支持手动重命名会话（最长 50 字）
- 消息与引用片段持久化，刷新后可完整回放

### 流式输出
- 基于 SSE（Server-Sent Events）逐字返回，前端实时渲染
- 事件协议：`references`（引用来源）、`text`（正文增量）、`title_update`（标题更新）、`[DONE]`（结束标记）

---

## 二、技术栈

### 后端
| 类别 | 技术 |
| --- | --- |
| Web 框架 | FastAPI + Uvicorn |
| 大模型编排 | LangChain（langchain-openai / langchain-core / langchain-milvus） |
| 大模型服务 | 阿里云百炼 DashScope（OpenAI 兼容模式） |
| 向量数据库 | Milvus（langchain-milvus 集成） |
| 关系数据库 | SQLite + SQLAlchemy ORM |
| 配置管理 | pydantic-settings（.env 加载） |
| 文档解析 | pypdf、docx2txt |
| 文本切分 | langchain-text-splitters（RecursiveCharacterTextSplitter） |
| 流式传输 | Starlette StreamingResponse + SSE |

### 前端
| 类别 | 技术 |
| --- | --- |
| 框架 | Vue 3（Composition API / script setup） |
| 语言 | TypeScript |
| 构建工具 | Vite |
| UI 组件库 | Element Plus + @element-plus/icons-vue |
| 状态管理 | Pinia |
| HTTP 客户端 | Axios（统一响应拦截与错误提示） |
| Markdown 渲染 | marked |
| 流式接收 | 原生 EventSource |

---

## 三、项目结构

```
Project0/
├── back-end/                     # 后端服务
│   ├── main.py                   # FastAPI 入口，注册路由与 CORS
│   ├── init_db.py                # 数据库初始化脚本
│   ├── .env                      # 环境变量（不纳入版本控制）
│   ├── app/
│   │   ├── config.py             # pydantic-settings 配置中心
│   │   ├── api/                  # 接口层
│   │   │   ├── document_api.py   # 文档上传 / 列表 / 删除
│   │   │   ├── conversation_api.py # 会话增删查改
│   │   │   └── chat_api.py       # 问答（同步 + SSE 流式）
│   │   ├── modules/              # 业务层
│   │   │   ├── document/
│   │   │   │   ├── parser.py     # 多格式解析与文本切分
│   │   │   │   ├── indexer.py    # 解析→向量化→入库全流程
│   │   │   │   └── document_service.py # 文档业务逻辑
│   │   │   ├── rag/
│   │   │   │   └── rag_service.py # 检索、上下文组装、LLM 调用
│   │   │   └── conversation/
│   │   │       └── conversation_service.py # 会话与消息持久化
│   │   └── db/
│   │       ├── sqlite_db.py      # ORM 模型与 Session 管理
│   │       └── milvus_client.py  # Milvus 向量库与 Embedding 初始化
│   └── data/                     # 上传文件与 SQLite 数据（不纳入版本控制）
├── front-end/                    # 前端应用
│   ├── src/
│   │   ├── App.vue               # 布局容器（侧边栏 + 聊天区）
│   │   ├── main.ts               # 应用入口，注册 Element Plus
│   │   ├── components/
│   │   │   ├── Sidebar.vue       # 会话列表、文档管理
│   │   │   └── ChatPanel.vue     # 消息列表、输入框、流式渲染
│   │   ├── api/index.js          # 接口封装
│   │   └── utils/request.js      # Axios 实例与拦截器
│   ├── vite.config.ts            # 开发服务器与 /api 代理配置
│   └── package.json
├── docker-compose.yml            # 容器编排（预留）
└── README.md
```

---

## 四、快速开始

### 1. 环境要求
- Python 3.11+
- Node.js 18+
- Milvus 2.x（本地 Docker 或云托管实例）
- 阿里云百炼 API Key

### 2. 启动 Milvus

```bash
docker run -d --name milvus-standalone \
  -p 19530:19530 -p 9091:9091 \
  milvusdb/milvus:latest standalone
```

### 3. 后端启动

```bash
cd back-end
python -m venv .venv
source .venv/bin/activate

pip install fastapi uvicorn pydantic-settings sqlalchemy \
  langchain-openai langchain-core langchain-milvus langchain-community \
  langchain-text-splitters pypdf docx2txt pymilvus dashscope

# 配置环境变量
cp .env.example .env   # 若无模板，请按下方配置说明手动创建

python main.py
```

服务默认监听 `0.0.0.0:8000`，接口文档见 `http://<服务器IP>:8000/docs`。

### 4. 前端启动

```bash
cd front-end
npm install
npm run dev
```

开发服务器监听 `0.0.0.0:5173`，`/api` 请求自动代理到 `http://127.0.0.1:8000`。

生产构建：

```bash
npm run build
```

---

## 五、配置说明

在 `back-end/.env` 中配置以下变量：

| 变量名 | 说明 | 示例 |
| --- | --- | --- |
| `DASHSCOPE_API_KEY` | 阿里云百炼 API Key | `sk-xxx` |
| `LLM_MODEL_NAME` | 对话大模型名称 | `qwen-plus` |
| `EMBEDDING_MODEL_NAME` | 向量化模型名称 | `text-embedding-v3` |
| `RERANK_MODEL_NAME` | 重排序模型名称（预留，当前未启用） | `gte-rerank` |
| `MILVUS_HOST` | Milvus 服务地址 | `127.0.0.1` |
| `MILVUS_PORT` | Milvus 服务端口 | `19530` |
| `MILVUS_COLLECTION_NAME` | 向量集合名 | `docsmart_docs` |
| `DATABASE_URL` | SQLite 连接串 | `sqlite:///./data/docsmart.db` |
| `SERVER_HOST` | 服务监听地址 | `0.0.0.0` |
| `SERVER_PORT` | 服务监听端口 | `8000` |

RAG 核心参数在 `app/config.py` 中定义：

| 参数 | 默认值 | 说明 |
| --- | --- | --- |
| `TOP_K` | 4 | 语义检索返回片段数 |
| `CHUNK_SIZE` | 500 | 文本切分块大小 |
| `CHUNK_OVERLAP` | 50 | 相邻块重叠字符数 |

---

## 六、API 接口

### 文档管理
| 方法 | 路径 | 说明 |
| --- | --- | --- |
| POST | `/api/document/upload` | 上传文档（multipart/form-data，字段名 `file`） |
| GET | `/api/document/list` | 获取文档列表 |
| DELETE | `/api/document/{doc_id}` | 删除文档及其向量 |

### 会话管理
| 方法 | 路径 | 说明 |
| --- | --- | --- |
| POST | `/api/conversation/create` | 新建会话，可传 `doc_id` 绑定文档 |
| GET | `/api/conversation/list` | 会话列表（按更新时间倒序） |
| GET | `/api/conversation/{conversation_id}/messages` | 获取会话全部消息 |
| PATCH | `/api/conversation/{conversation_id}/title` | 重命名会话 |
| DELETE | `/api/conversation/{conversation_id}` | 删除会话及消息 |

### 问答
| 方法 | 路径 | 说明 |
| --- | --- | --- |
| POST | `/api/chat` | 同步问答，返回答案、引用与标题 |
| GET | `/api/chat/stream` | SSE 流式问答，参数 `question`、`conversation_id`、`doc_id` |

统一响应格式：

```json
{ "code": 0, "msg": "success", "data": {} }
```

SSE 事件格式：

```
data: {"type": "references", "items": ["片段1", "片段2"]}
data: {"type": "text", "content": "增量文本"}
data: {"type": "title_update", "title": "会话标题"}
data: [DONE]
```

---

## 七、RAG 实现要点

1. **文档入库链路**：文件落盘 → 按扩展名选择解析器（pypdf / docx2txt / 文本读取）→ RecursiveCharacterTextSplitter 按中文标点递归切分 → 每块附加 `filename`、`chunk_index`、`total_chunks`、`doc_id` 元数据 → 分批（每批 20 条）写入 Milvus，避免单次请求超时。
2. **状态一致性**：先写 SQLite 记录并置为 `processing`，向量写入成功后更新为 `completed`，异常时回滚并置为 `failed`。
3. **检索过滤**：通过 Milvus 表达式 `doc_id == "xxx"` 实现单文档范围检索，并对 `null` / `undefined` / 空串做清洗。
4. **上下文组装**：检索片段以 `参考片段N` 编号拼接，配合强约束系统提示词，要求模型仅依据上下文作答。
5. **多轮对话**：从 SQLite 读取最近 6 条消息，转换为 LangChain 的 HumanMessage / AIMessage 注入 Prompt。
6. **流式落库**：流式输出过程中累积文本，流结束后统一持久化用户问题、模型答案与引用片段，并刷新会话时间与标题。

---

## 八、已知限制

- 文档上传后前端采用固定 2 秒延迟刷新列表，大文件处理耗时较长时状态可能滞后，建议后续改为轮询或 SSE 推送。
- `RERANK_MODEL_NAME` 已预留配置项，但当前检索链路尚未接入重排序。
- `docker-compose.yml` 目前仅为占位文件，尚未编排完整服务。
- 向量库与业务库未做分布式事务，极端情况下可能出现元数据与向量不一致。

---

## 九、许可证

本项目仅用于学习与技术验证，未指定开源许可证。
