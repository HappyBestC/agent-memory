# Agent Memory MySQL Demo

这是一个用于学习 Agent 记忆系统的 Demo 项目。

当前版本实现了一个最小可运行的 **有记忆能力的 Agent**：

- 使用 MySQL 保存对话记录
- 使用 session 区分不同会话
- 保存 user / assistant 消息
- 读取当前 session 的最近对话
- 使用 long_term_memories 表保存长期记忆
- 使用 LLM 从对话中自动抽取长期记忆
- 在新 session 中读取长期记忆，实现跨会话记忆

---

## 1. 项目结构

```text
AgentMemoryDemo/
├── .env
├── agent.py
├── llm_client.py
├── memory.py
├── memory_extractor.py
├── prompt.py
├── test_agent.py
└── test_memory_extractor.py
```

---

## 2. 文件说明

### `.env`

保存环境变量配置，包括 MySQL 连接信息和 LLM API 信息。

示例：

```env
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=root
MYSQL_DATABASE=agent

LLM_MODEL_ID=xxx
LLM_API_KEY=xxx
LLM_BASE_URL=xxx
LLM_TIMEOUT=60
```

---

### `llm_client.py`

负责封装大模型 API 调用。

主要作用：

```text
输入 messages
↓
调用 LLM API
↓
返回模型回复文本
```

---

### `memory.py`

负责 MySQL 记忆系统。

主要功能：

- 连接 MySQL
- 自动创建数据库表
- 创建 session
- 保存 user / assistant 消息
- 查询当前 session 的最近对话
- 保存长期记忆
- 查询长期记忆
- 拼接给 LLM 使用的 memory_context

核心表：

```text
sessions
messages
long_term_memories
```

---

### `prompt.py`

负责构造主 Agent 的 prompt。

主要功能：

```text
memory_context + user_input
↓
build_messages()
↓
生成 LLM API 需要的 messages
```

---

### `memory_extractor.py`

负责长期记忆抽取。

它会调用 LLM，从一轮对话中判断是否有值得长期保存的信息。

例如用户说：

```text
我现在主要在学习 Agent 开发，并且喜欢先手写底层实现。
```

可能会抽取成：

```json
[
  {
    "memory_type": "goal",
    "memory_key": "agent_learning",
    "memory_value": "用户当前主要在学习 Agent 开发。"
  },
  {
    "memory_type": "preference",
    "memory_key": "learning_style",
    "memory_value": "用户喜欢先手写底层实现，再学习框架。"
  }
]
```

---

### `agent.py`

项目主流程文件。

负责把以下模块串起来：

```text
MemoryV2
Prompt
LLM Client
MemoryExtractor
```

一轮对话流程：

```text
用户输入
↓
读取长期记忆和最近对话
↓
构造 prompt
↓
调用 LLM 生成回答
↓
保存 user 消息
↓
保存 assistant 消息
↓
调用长期记忆抽取器
↓
如果抽取到长期记忆，写入 long_term_memories
↓
返回回答
```

---

### `test_agent.py`

交互式测试完整 Agent。

运行：

```bash
python test_agent.py
```

可以测试：

```text
当前 session 是否能记住最近对话
新 session 是否能读取长期记忆
```

---

### `test_memory_extractor.py`

单独测试长期记忆抽取器。

运行：

```bash
python test_memory_extractor.py
```

---

## 3. 数据库设计

### 3.1 sessions 表

保存会话信息。

字段：

```text
id
title
created_at
updated_at
```

含义：

```text
一条 session 记录 = 一个聊天窗口
```

---

### 3.2 messages 表

保存每条对话消息。

字段：

```text
id
session_id
role
content
created_at
```

含义：

```text
messages 表保存当前 session 中的 user / assistant 对话记录
```

其中：

```text
session_id 用来区分消息属于哪个会话
role 可以是 user / assistant / system / tool
content 是消息内容
```

---

### 3.3 long_term_memories 表

保存跨 session 的长期记忆。

字段：

```text
id
memory_type
memory_key
memory_value
source_message_id
created_at
updated_at
```

含义：

```text
long_term_memories 表保存对未来回答有长期价值的信息
```

例如：

```text
[goal] agent_learning: 用户当前主要在学习 Agent 开发。
[preference] learning_style: 用户喜欢先手写底层实现，再学习框架。
[project] mysql_agent_memory: 用户正在做基于 MySQL 的 Agent 记忆系统。
```

---

## 4. 当前记忆机制

当前系统有两类记忆。

---

### 4.1 当前 session 记忆

保存在：

```text
messages 表
```

特点：

```text
只在当前 session 中生效
新建 session 后默认不会读取旧 session 的 messages
```

例如：

```text
session_id = 1 的聊天内容
不会自动出现在 session_id = 2 中
```

---

### 4.2 长期记忆

保存在：

```text
long_term_memories 表
```

特点：

```text
跨 session 生效
新建 session 后仍然会被读取
由 MemoryExtractor 自动从对话中抽取
```

例如用户在旧会话中说：

```text
我现在主要在学习 Agent 开发，并且喜欢先手写底层。
```

如果抽取器把它写入 long_term_memories，那么新 session 中也能读取到。

---

## 5. 运行方式

### 第一步：启动 MySQL

当前使用 Docker MySQL：

```bash
docker start mysql-8.0
```

如果还没有容器，可以使用：

```bash
docker run -d \
  --name mysql-8.0 \
  -p 3306:3306 \
  -v ~/Code/DockerEnv/mysql-data/8.0:/var/lib/mysql \
  -e MYSQL_ROOT_PASSWORD=root \
  mysql:8.0
```

---

### 第二步：确认数据库存在

进入 MySQL：

```bash
docker exec -it mysql-8.0 mysql -uroot -proot
```

创建数据库：

```sql
CREATE DATABASE agent DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

查看数据库：

```sql
SHOW DATABASES;
```

---

### 第三步：安装依赖

```bash
pip install pymysql python-dotenv openai
```

---

### 第四步：配置 `.env`

```env
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=root
MYSQL_DATABASE=agent

LLM_MODEL_ID=你的模型名
LLM_API_KEY=你的 API Key
LLM_BASE_URL=你的 Base URL
LLM_TIMEOUT=60
```

---

### 第五步：运行测试

测试长期记忆抽取器：

```bash
python test_memory_extractor.py
```

测试完整 Agent：

```bash
python test_agent.py
```

---

## 6. 测试案例

第一次运行：

```bash
python test_agent.py
```

输入：

```text
我现在主要在学习 Agent 开发，并且我喜欢先自己手写底层实现，再看 LangChain 这种框架。
```

然后退出：

```text
exit
```

重新运行：

```bash
python test_agent.py
```

输入：

```text
根据你的长期记忆，我现在主要在学什么？
```

如果 Agent 能回答：

```text
你现在主要在学习 Agent 开发，并且偏好先手写底层实现，再学习框架。
```

说明长期记忆链路已经跑通。

---

## 7. 当前版本能力

当前版本已经实现：

- MySQL 数据库存储
- session 管理
- messages 对话记录
- long_term_memories 长期记忆
- LLM 自动抽取长期记忆
- 跨 session 读取长期记忆
- 简单 Agent 对话流程

---

## 8. 当前版本限制

当前版本还没有实现：

- ReAct 工具调用
- ToolExecutor
- tool_calls 记录
- 自动判断是否需要抽取长期记忆
- 记忆重要性评分
- 记忆失效机制
- 向量检索
- 多用户隔离
- Web API
- 前端页面

---

## 9. 下一步计划

后续可以按这个顺序继续开发：

1. 接入 ReAct Agent
2. 接入 ToolExecutor
3. 增加 tool_calls 表，记录工具调用过程
4. 给 long_term_memories 增加 importance 字段
5. 给 long_term_memories 增加 is_active 字段
6. 增加自动记忆抽取触发规则
7. 增加 embedding 和向量检索
8. 改造成 FastAPI 服务

---

## 10. 当前项目核心理解

这个项目的核心不是做一个完整生产级 Agent，而是理解 Agent 记忆系统的基本结构。

当前架构可以理解成：

```text
memory.py
负责：记忆存储和读取

prompt.py
负责：构造 prompt

llm_client.py
负责：调用大模型

memory_extractor.py
负责：抽取长期记忆

agent.py
负责：串联整体流程
```

当前最重要的闭环是：

```text
用户输入
↓
读取记忆
↓
调用 LLM
↓
保存对话
↓
抽取长期记忆
↓
写入 MySQL
↓
下次对话读取长期记忆
```

这就是一个最小版的有记忆 Agent。

---

## 11. 当前项目状态

目前项目已经完成：

```text
MySQL 连接测试成功
MemoryV2 写入 messages 成功
MemoryExtractor 抽取长期记忆成功
long_term_memories 写入成功
新 session 可以读取长期记忆
```

目前项目处于：

```text
Agent Memory MVP 阶段
```

也就是：

```text
已经不是普通无状态 LLM 调用脚本
而是具备数据库持久化记忆的 Agent 原型
```