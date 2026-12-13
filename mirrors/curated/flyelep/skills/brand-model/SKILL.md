---
name: brand-model
description: >-
  通过 Flyelep 品牌模型 API 创建、查询、删除品牌模型：上传品牌样图学习色调、元素、版式和文字风格，生图时传入品牌模型 ID 让出图保持品牌风格。
  当用户要求建品牌模型、训练品牌风格、查看或删除品牌模型、按自己品牌的风格出图时使用此技能。
---
# Flyelep 品牌模型

通过 Flyelep 品牌模型 API 管理品牌模型。创建时上传 1~10 张风格统一的品牌样图，平台学习其中的色调、画面元素、版式和文字风格，返回品牌模型 ID；生图时把 ID 作为 `brandModelId` 传给 `generate-poster` 技能的生图接口，出图保持该品牌风格。

**重要：这是一个 HTTP API 调用技能。必须通过 HTTP POST 请求调用 API 接口，禁止通过浏览器访问 Flyelep 网站。**

## API 接口信息

- **认证方式**: 在请求头中传入 `secretKey`（密钥需由用户在 Flyelep 开放平台申请：https://www.flyelep.cn/controlboard），模型归属该密钥对应的账号
- **Content-Type**: `application/json`

请求头示例：

```http
Content-Type: application/json
secretKey: 用户提供的API密钥
```

> **安全说明**：不要将真实密钥写入技能文件、示例代码仓库或持久化配置中，应在运行时由用户动态提供。

| 操作 | URL | 超时建议 |
|------|-----|---------|
| 创建 | `POST https://www.flyelep.cn/prod-api/poster-design/api/v1/brandModel/create` | 300 秒（同步返回，要先 AI 分析样图） |
| 列表 | `POST https://www.flyelep.cn/prod-api/poster-design/api/v1/brandModel/list` | 30 秒 |
| 删除 | `POST https://www.flyelep.cn/prod-api/poster-design/api/v1/brandModel/delete` | 30 秒 |

## 请求 Body

创建：
```json
{
  "brandName": "Flyelep",
  "imageUrls": [
    "https://example.com/brand_poster_1.png",
    "https://example.com/brand_poster_2.png"
  ]
}
```

列表（请求体可不传，默认第 1 页、每页 20 条）：
```json
{
  "pageNum": 1,
  "pageSize": 20,
  "brandName": "Fly"
}
```

删除：
```json
{
  "brandModelId": "2104451817527468034"
}
```

## 响应格式

创建：
```json
{
  "code": 200,
  "msg": "操作成功",
  "data": "2104451817527468034"
}
```

列表：
```json
{
  "code": 200,
  "msg": "操作成功",
  "data": {
    "rows": [
      {
        "brandModelId": "2104451817527468034",
        "brandName": "Flyelep",
        "imageUrls": ["https://example.com/brand_poster_1.png"],
        "createTime": "2026-12-04 10:30:00"
      }
    ],
    "total": 1,
    "remaining": 4
  }
}
```

删除：
```json
{
  "code": 200,
  "msg": "操作成功"
}
```

- `code=200` 表示调用成功；业务失败时 HTTP 状态码仍是 200，`code` 非 200，原因在 `msg` 里
- 创建返回的 `data` 为品牌模型 ID（字符串），原样保存，不要转成数字
- 列表 `rows` 按创建时间倒序，含网页端建的模型；`remaining` 为还可创建数量

## 参数说明

### 创建

| 字段 | 必传 | 说明 |
|------|------|------|
| brandName | 是 | 品牌名称，最多 50 字 |
| imageUrls | 是 | 品牌样图公网地址数组，1~10 张，建议选风格统一的海报或主图 |

### 列表

| 字段 | 必传 | 说明 |
|------|------|------|
| pageNum | 否 | 页码，默认 1 |
| pageSize | 否 | 每页条数，默认 20，最多 100 |
| brandName | 否 | 按品牌名称模糊搜索 |

### 删除

| 字段 | 必传 | 说明 |
|------|------|------|
| brandModelId | 是 | 品牌模型 ID，按字符串传（19 位数字转成数字会丢精度） |

**数量与计费**：
- 创建不扣算力，但占品牌模型名额；可建数量 = API 空间、网页端个人空间、自建团队、加入的团队各自剩余数之和，按这个顺序建到第一个还有剩余的空间
- 建在个人空间、团队的模型在网页端对应空间也能看到、能用；团队里其他成员建的模型不返回，也不能删、不能用
- 删除后释放所在空间的名额，不可恢复，之后生图再传该 ID 会报错

## 生图时使用品牌模型

把品牌模型 ID 作为 `brandModelId` 传给以下接口（详见 `generate-poster` 技能）：

- `POST /prod-api/poster-design/api/v1/poster/generateAsync`（异步生成海报）
- `POST /prod-api/poster-design/api/v1/poster/generate`（同步生成海报）
- `POST /prod-api/poster-design/api/v1/poster/generateAdvertisingPosterAsync`（广告海报异步生成）

只能用本人建的模型，传别人的或已删除的 ID 直接报错、不建任务。自由创作、视频生成、爆款复刻不支持品牌模型。

## 本地文件上传

用户提供的是本地文件路径而不是公网直链时，先上传换取直链。已安装 `file-upload` 技能时以该技能为准；未安装时按下面的说明直接调用上传接口。

- **URL**: `POST https://www.flyelep.cn/prod-api/poster-design/api/v1/file/upload`
- **请求方式**: `multipart/form-data`，文件字段名固定为 `file`，单次只能上传一个文件，多个文件并发调用多次
- **认证方式**: 请求头传 `secretKey`，与本技能使用同一个密钥
- **不要手动设置 `Content-Type` 请求头**，文件名必须带正确后缀；图片仅支持 `bmp`、`gif`、`jpg`、`jpeg`、`png`
- 上传不消耗算力；成功响应取 `data.fullPath` 作为公网直链，**只保证 24 小时内可访问**

```bash
# Windows/PowerShell
curl.exe -X POST "https://www.flyelep.cn/prod-api/poster-design/api/v1/file/upload" -H "secretKey: 你的密钥" --max-time 120 -F "file=@C:/path/to/brand_poster_1.png"

# macOS/Linux
curl -X POST "https://www.flyelep.cn/prod-api/poster-design/api/v1/file/upload" -H "secretKey: 你的密钥" --max-time 120 -F "file=@./brand_poster_1.png"
```

## 调用示例

> **跨平台调用说明**：
> - 请求头必须包含 `Content-Type: application/json; charset=utf-8` 和 `secretKey`
> - **Windows/PowerShell**：因 GBK 编码问题，必须先将 JSON 写入临时文件 `payload_temp.json`（UTF-8 无 BOM），再用 `curl.exe --% --data-binary @payload_temp.json` 发送请求，调用后用 `rm payload_temp.json` 清理
> - **macOS/Linux**：可直接内联 JSON

### 示例 1：创建品牌模型

**Windows/PowerShell**：

```powershell
[System.IO.File]::WriteAllText("payload_temp.json", '{"brandName":"Flyelep","imageUrls":["https://example.com/brand_poster_1.png","https://example.com/brand_poster_2.png"]}', [System.Text.UTF8Encoding]::new($false))
```
```bash
curl.exe --% -X POST "https://www.flyelep.cn/prod-api/poster-design/api/v1/brandModel/create" -H "Content-Type: application/json; charset=utf-8" -H "secretKey: 你的密钥" --max-time 300 --data-binary @payload_temp.json
rm payload_temp.json
```

**macOS/Linux**：
```bash
curl -X POST "https://www.flyelep.cn/prod-api/poster-design/api/v1/brandModel/create" -H "Content-Type: application/json; charset=utf-8" -H "secretKey: 你的密钥" --max-time 300 --data-binary '{"brandName":"Flyelep","imageUrls":["https://example.com/brand_poster_1.png","https://example.com/brand_poster_2.png"]}'
```

### 示例 2：查询品牌模型和剩余名额

```bash
curl -X POST "https://www.flyelep.cn/prod-api/poster-design/api/v1/brandModel/list" -H "Content-Type: application/json; charset=utf-8" -H "secretKey: 你的密钥" --max-time 30 --data-binary '{}'
```

Windows 下请求体只有 `{}` 时可直接写：`curl.exe --% -X POST "…/brandModel/list" -H "Content-Type: application/json; charset=utf-8" -H "secretKey: 你的密钥" --max-time 30 --data-binary "{}"`

### 示例 3：删除品牌模型

```bash
curl -X POST "https://www.flyelep.cn/prod-api/poster-design/api/v1/brandModel/delete" -H "Content-Type: application/json; charset=utf-8" -H "secretKey: 你的密钥" --max-time 30 --data-binary '{"brandModelId":"2104451817527468034"}'
```

## 常见错误及解决方案

| 错误 | 原因与解决 |
|------|-----------|
| HTTP 401 / `code` 非 200 | `secretKey` 无效、缺失或已过期，确认请求头是否正确传入 |
| `缺少必填参数 brandName` / `缺少必填参数 imageUrls` | 创建时两个参数都要传 |
| `brandName 不能超过 50 个字` | 缩短品牌名称 |
| `imageUrls 最多 10 张` | 样图不超过 10 张 |
| `品牌模型数量已达上限` | 名额用完，先删除不用的模型，或在 Flyelep 升级套餐 |
| `品牌模型学习异常，请稍后重试` | 样图无法下载或分析失败，换清晰的公网直链后重试 |
| `缺少必填参数 brandModelId` | 删除时要传 ID |
| `品牌模型不存在或无权操作` | ID 不存在、已删除或不属于本账号；先调列表确认 |

## 执行流程

1. **向用户询问 `secretKey`**（API 密钥必须由用户提供，agent 不可自行填写）
2. 用户要按品牌风格出图但没给 ID 时，先调列表；列表里没有合适的再引导创建
3. 创建：收集品牌名称和 1~10 张风格统一的样图（本地文件先上传换取直链），调用创建接口保存返回的 ID
4. 生图：把 ID 作为 `brandModelId` 传给 `generate-poster` 技能
5. 删除：**先向用户确认要删的模型名称和 ID**，删除不可恢复
