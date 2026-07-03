# API 接口开发规范

## 1. 概述

本文档定义了公司所有后端 API 接口的开发规范，所有团队需严格遵守。

## 2. RESTful 规范

### 2.1 URL 命名
- 使用名词复数形式：`/api/v1/users`、`/api/v1/orders`
- 使用小写字母和连字符：`/api/v1/user-orders`
- 版本号放在路径中：`/api/v1/...`

### 2.2 HTTP 方法
| 方法 | 操作 | 说明 |
|------|------|------|
| GET | 查询 | 获取资源列表或详情 |
| POST | 创建 | 新增资源 |
| PUT | 更新 | 整体更新资源 |
| DELETE | 删除 | 删除资源 |

### 2.3 响应格式
```json
{
  "code": 200,
  "message": "success",
  "data": {}
}
```

## 3. 认证方式

使用 JWT（JSON Web Token）进行身份认证，Token 放在请求头的 Authorization 字段中。

## 4. 错误处理

统一返回错误码和错误信息，便于前端统一处理。
