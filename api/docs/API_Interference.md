# 知识库对话系统 API 接口文档

## 文档说明

本文档定义了知识库对话系统前后端交互的所有接口规范，包括用户认证、会话管理、消息处理和数据集管理等模块。

---

## 通用说明

### 基础路径
```
Base URL: {apiBaseUrl}/api/v1
例如: http://localhost:8080/api/v1
```

### 通用响应格式
所有接口统一返回以下格式：

```typescript
{
  "code": number,      // 状态码：200-成功，其他-失败
  "message": string,   // 响应消息
  "data": T            // 响应数据，类型根据具体接口而定
}
```

### 认证方式
除登录和注册接口外，其他接口需要在请求头中携带 Token：

```
Authorization: Bearer {token}
```

### 分页参数
```typescript
{
  "pageNum": number,   // 页码，从1开始，默认1
  "pageSize": number   // 每页数量，默认10
}
```

### 分页响应
```typescript
{
  "pageNum": number,   // 当前页码
  "pageSize": number,  // 每页数量
  "pages": number,     // 总页数
  "total": number,     // 总记录数
  "list": T[]          // 数据列表
}
```

---

## 1. 用户认证模块

### 1.1 用户注册

**接口地址**: `POST /api/v1/user/register`

**请求参数**:
```typescript
{
  "username": string,  // 用户名（必填，与email二选一）
  "email": string,     // 邮箱（必填，与username二选一）
  "password": string   // 密码（必填，建议6-20位）
}
```

**响应数据**:
```typescript
{
  "code": 200,
  "message": "注册成功",
  "data": string  // 用户ID
}
```

**错误码**:
- 400: 参数错误（用户名或邮箱已存在）
- 500: 服务器内部错误

---

### 1.2 用户登录

**接口地址**: `POST /api/v1/user/login`

**请求参数**:
```typescript
{
  "email": string,  // 邮箱
  "password": string   // 密码
}
```

**响应数据**:
```typescript
{
  "code": 200,
  "message": "登录成功",
  "data": string  // JWT Token
}
```

**错误码**:
- 401: 用户名或密码错误
- 500: 服务器内部错误

---

### 1.3 用户注销

**接口地址**: `POST /api/v1/user/logout`

**请求头**: 需要 Authorization

**响应数据**:
```typescript
{
  "code": 200,
  "message": "注销成功",
  "data": null
}
```

---

## 2. 会话管理模块

### 2.1 获取会话列表

**接口地址**: `GET /api/v1/conversations`

**请求头**: 需要 Authorization

**查询参数**:
```typescript
{
  "keyword": string  // 搜索关键词（可选）
}
```

**响应数据**:
```typescript
{
  "code": 200,
  "message": "查询成功",
  "data": [
    {
      "id": string,
      "name": string,
      "created_at": number,  // Unix时间戳（秒）
      "updated_at": number   // Unix时间戳（秒）
    }
  ]
}
```

**说明**: 
- 返回当前用户的所有会话，按 `updated_at` 降序排列
- 前端在侧边栏中通过滚轮滑动查看

---

### 2.2 会话重命名

**接口地址**: `POST /api/v1/conversations/{conversation_id}/name`

**请求头**: 需要 Authorization

**路径参数**:
- `conversation_id`: 会话ID

**请求参数**:
```typescript
{
  "name": string  // 新的会话名称
}
```

**响应数据**:
```typescript
{
  "code": 200,
  "message": "重命名成功",
  "data": {
    "id": string,
    "name": string,
    "updated_at": number
  }
}
```

---

### 2.3 删除会话

**接口地址**: `DELETE /api/v1/conversations/{conversation_id}`

**请求头**: 需要 Authorization

**路径参数**:
- `conversation_id`: 会话ID

**响应数据**:
```typescript
{
  "code": 200,
  "message": "删除成功",
  "data": {
    "result": "success"
  }
}
```

---

## 3. 对话管理模块

### 3.1 获取会话历史消息

**接口地址**: `GET /api/v1/messages`

**请求头**: 需要 Authorization

**查询参数**:
```typescript
{
  "conversation_id": string,  // 会话ID
  "limit": number,            // 返回消息数量，默认20
  "first_id": string          // 分页游标，返回此ID之前的消息（可选）
}
```

**响应数据**:
```typescript
{
  "code": 200,
  "message": "查询成功",
  "data": {
    "limit": 20,
    "has_more": false,
    "data": [
      {
        "id": string,
        "conversation_id": string,
        "role": string,              // "user" 或 "assistant"
        "content": string,           // 消息内容
        "reasoning_content": string, // 推理内容（可选）
        "model": string,             // 模型标识（可选）
        "created_at": number         // Unix时间戳（秒）
      }
    ]
  }
}
```

---

### 3.2 开始对话（流式）

**接口地址**: `POST /api/v1/chat/completions`

**请求头**: 
- `Authorization`: Bearer {token}
- `Content-Type`: application/json

**请求参数**:
```typescript
{
  "conversation_id": string,     // 会话ID（可选，不传则创建新会话）
  "query": string,               // 用户输入内容
  "model_provider": string,      // 模型服务商ID（必填），如 "openai"
  "model": string,               // 模型ID（必填），如 "gpt-4"
  "response_mode": string,       // 响应模式："streaming"（流式）或 "blocking"（阻塞式），默认streaming
  "inputs": {
    "enable_reasoning": boolean, // 是否开启深度思考（默认false）
    "enable_search": boolean,    // 是否开启联网搜索（默认false）
    "dataset_ids": string[]      // 数据集ID列表（可选，为空表示不使用数据集）
  },
  "auto_generate_name" : boolean // 是否自动生成标题(可选，默认true)
}
```

**响应格式**: Server-Sent Events (SSE)

**响应数据流**:
```typescript
// 每个事件的数据格式
data: {
  "event": string,              // 事件类型："message"/"agent_message"/"message_end"/"error"
  "request_id": string,         // 请求ID，用于停止对话
  "conversation_id": string,    // 会话ID
  "message_id": string,         // 消息ID
  "answer": string,             // 回答内容片段（event为message时）
  "reasoning": string,          // 推理内容片段（event为agent_message时）
  "metadata": {
    "usage": {
      "prompt_tokens": number,
      "completion_tokens": number,
      "total_tokens": number
    }
  }
}

// 示例事件流：
data: {"event":"message","request_id":"req-123","conversation_id":"conv-456","message_id":"msg-789","answer":"根据"}

data: {"event":"message","request_id":"req-123","conversation_id":"conv-456","message_id":"msg-789","answer":"您的"}

data: {"event":"agent_message","request_id":"req-123","reasoning":"正在分析问题..."}

data: {"event":"message","request_id":"req-123","conversation_id":"conv-456","message_id":"msg-789","answer":"问题"}

data: {"event":"message_end","request_id":"req-123","conversation_id":"conv-456","message_id":"msg-789","metadata":{"usage":{"prompt_tokens":10,"completion_tokens":20,"total_tokens":30}}}
```

**错误响应**:
```typescript
data: {
  "event": "error",
  "request_id": string,
  "code": number,
  "message": "错误描述信息"
}
```

---

### 3.3 停止对话

**接口地址**: `POST /api/v1/chat/{request_id}/stop`

**请求头**: 需要 Authorization

**路径参数**:
- `request_id`: 请求ID（从流式响应中获取）

**响应数据**:
```typescript
{
  "code": 200,
  "message": "已停止",
  "data": {
    "result": "success"
  }
}
```

---

## 4. 数据集管理模块

### 4.1 获取数据集列表

**接口地址**: `GET /api/v1/datasets`

**请求头**: 需要 Authorization

**查询参数**:
```typescript
{
  "page": number,       // 页码，默认1
  "page_size": number   // 每页数量，默认20
}
```

**响应数据**:
```typescript
{
  "code": 200,
  "message": "查询成功",
  "data": {
    "page": 1,
    "page_size": 20,
    "total": 10,
    "has_more": false,
    "data": [
      {
        "id": string,
        "name": string,
        "description": string,     // 数据集描述（可选）
        "document_count": number,  // 文档数量
        "word_count": number,      // 字数统计
        "created_at": number,      // Unix时间戳（秒）
        "updated_at": number       // Unix时间戳（秒）
      }
    ]
  }
}
```

---

### 4.2 同步数据集

**接口地址**: `POST /api/v1/datasets/sync`

**请求头**: 需要 Authorization

**响应数据**:
```typescript
{
  "code": 200,
  "message": "Successfully synced 5 datasets",
  "data": {
    "synced_count": 5  // 同步的数据集数量
  }
}
```

**说明**:
- 从 Dify 知识库同步数据集到本地数据库
- 会自动创建新数据集或更新已存在的数据集
- 建议在用户首次登录或定期调用此接口以保持数据同步

---

## 5. 模型管理模块

### 5.1 获取模型服务商列表

**接口地址**: `GET /api/v1/models/providers`

**请求头**: 需要 Authorization

**响应数据**:
```typescript
{
  "code": 200,
  "message": "查询成功",
  "data": [
    {
      "id": string,           // 服务商ID，如 "openai"
      "name": string,         // 服务商名称，如 "OpenAI"
      "icon": string,         // 图标URL（可选）
      "models": [
        {
          "id": string,       // 模型ID，如 "gpt-4"
          "name": string,     // 模型显示名称，如 "GPT-4"
          "description": string, // 模型描述（可选）
          "support_reasoning": boolean, // 是否支持深度思考
          "support_search": boolean     // 是否支持联网搜索
        }
      ]
    }
  ]
}
```

**说明**:
- 返回当前用户可用的所有模型服务商及其模型列表
- 前端根据此接口动态生成模型选择下拉框

---

## 6. 数据模型定义

### 6.1 用户模型
```typescript
interface User {
  id: string;
  username: string;
  email: string;
  password: string;  // 加密存储
  created_at: number;  // Unix时间戳（秒）
  updated_at: number;  // Unix时间戳（秒）
}
```

### 6.2 会话模型
```typescript
interface Conversation {
  id: string;
  user_id: string;
  name: string;
  created_at: number;  // Unix时间戳（秒）
  updated_at: number;  // Unix时间戳（秒）
}
```

### 6.3 消息模型
```typescript
interface Message {
  id: string;
  conversation_id: string;
  user_id: string;
  role: 'user' | 'assistant';
  content: string;
  reasoning_content?: string;
  model?: string;
  enable_reasoning?: boolean;
  enable_search?: boolean;
  dataset_ids?: string[];
  created_at: number;  // Unix时间戳（秒）
}
```

### 6.4 数据集模型
```typescript
interface Dataset {
  id: string;
  user_id: string;
  name: string;
  description?: string;
  document_count: number;
  word_count: number;
  created_at: number;  // Unix时间戳（秒）
  updated_at: number;  // Unix时间戳（秒）
}
```

---

### 6.5 模型服务商模型
```typescript
interface ModelProvider {
  id: string;
  name: string;
  icon?: string;
  models: Model[];
}

interface Model {
  id: string;
  name: string;
  description?: string;
  support_reasoning: boolean;
  support_search: boolean;
}
```

---

## 7. 状态码说明

| 状态码 | 说明 |
|--------|------|
| 200 | 请求成功 |
| 400 | 请求参数错误 |
| 401 | 未授权（未登录或Token失效） |
| 403 | 无权限访问 |
| 404 | 资源不存在 |
| 500 | 服务器内部错误 |

---

## 8. 前端调用示例

### 7.1 登录示例
```typescript
const handleLogin = async () => {
  const response = await fetch('/api/v1/user/login', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json'
    },
    body: JSON.stringify({
      username: 'user@example.com',
      password: 'password123'
    })
  });
  
  const result = await response.json();
  if (result.code === 200) {
    // 保存token
    localStorage.setItem('token', result.data);
  }
};
```

### 7.2 流式对话示例
```typescript
const handleStreamChat = async () => {
  const response = await fetch('/api/v1/chat/completions', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${token}`
    },
    body: JSON.stringify({
      conversation_id: 'conv-123',
      query: '你好',
      response_mode: 'streaming',
      inputs: {
        enable_reasoning: true,
        enable_search: false,
        dataset_ids: ['dataset-001']
      }
    })
  });

  const reader = response.body?.getReader();
  const decoder = new TextDecoder();

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    
    const text = decoder.decode(value);
    const lines = text.split('\n');
    
    for (const line of lines) {
      if (line.startsWith('data: ')) {
        const data = JSON.parse(line.slice(6));
        
        if (data.event === 'message') {
          // 处理消息内容
          console.log('回答:', data.answer);
        } else if (data.event === 'agent_message') {
          // 处理推理内容
          console.log('推理:', data.reasoning);
        } else if (data.event === 'message_end') {
          // 消息结束
          console.log('完成');
        }
      }
    }
  }
};
```

### 7.3 获取会话列表示例
```typescript
const getConversations = async () => {
  const response = await fetch('/api/v1/conversations', {
    method: 'GET',
    headers: {
      'Authorization': `Bearer ${token}`
    }
  });
  
  const result = await response.json();
  if (result.code === 200) {
    console.log('会话列表:', result.data);
  }
};
```

### 7.4 停止对话示例
```typescript
const stopChat = async (requestId: string) => {
  const response = await fetch(`/api/v1/chat/${requestId}/stop`, {
    method: 'POST',
    headers: {
      'Authorization': `Bearer ${token}`
    }
  });
  
  const result = await response.json();
  console.log('停止结果:', result);
};
```

---

## 8. 注意事项

1. **安全性**
   - 所有密码必须加密存储（建议使用 bcrypt）
   - Token 建议使用 JWT，设置合理的过期时间
   - 敏感接口需要进行权限校验

2. **性能优化**
   - 消息列表建议实现分页加载
   - 流式对话需要处理连接超时和重连机制
   - 数据集查询建议添加缓存

3. **错误处理**
   - 统一错误码和错误信息格式
   - 前端需要处理网络异常和超时情况
   - 流式接口需要处理中断和重试

4. **数据一致性**
   - 删除会话时需要级联删除相关消息
   - 用户注销时需要清理相关数据和Token

---

## 9. 接口路由总览

| 模块 | 方法 | 路径 | 说明 |
|------|------|------|------|
| 用户认证 | POST | /api/v1/user/register | 用户注册 |
| 用户认证 | POST | /api/v1/user/login | 用户登录 |
| 用户认证 | POST | /api/v1/user/logout | 用户注销 |
| 会话管理 | GET | /api/v1/conversations | 获取会话列表 |
| 会话管理 | POST | /api/v1/conversations/{conversation_id}/name | 会话重命名 |
| 会话管理 | DELETE | /api/v1/conversations/{conversation_id} | 删除会话 |
| 对话管理 | POST | /api/v1/chat/completions | 开始对话（流式） |
| 对话管理 | POST | /api/v1/chat/{request_id}/stop | 停止对话 |
| 对话管理 | GET | /api/v1/messages | 获取会话历史消息 |
| 数据集管理 | GET | /api/v1/datasets | 获取数据集列表 |
| 数据集管理 | POST | /api/v1/datasets/sync | 同步数据集 |

---

## 10. 后续扩展建议

1. **功能扩展**
   - 支持多模态输入（图片、文件）
   - 支持会话分享和导出
   - 支持数据集管理（上传、删除、更新）
   - 支持模型切换和配置

2. **性能优化**
   - 实现消息缓存机制
   - 优化流式响应性能
   - 添加请求限流和防抖

3. **监控和日志**
   - 添加接口调用日志
   - 实现错误监控和告警
   - 统计用户使用数据

---

**文档版本**: v1.0  
**最后更新**: 2026-02-10  
**维护者**: 开发团队
