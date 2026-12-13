---
name: image-wash
description: >-
  通过 Flyelep AI洗图 API 对图片重新生成相似画面，去掉 AI 痕迹、提升真实感，支持 1~20 张批量处理。
  当用户要求洗图、去 AI 味、让图片更真实、批量重做相似图时使用此技能。
---
# Flyelep AI洗图

通过 Flyelep AI Tool API 对图片做 AI 洗图：保留原图构图和主体，重新生成一张相似画面，效果与站内「AI洗图」一致。支持批量，每张单独处理，同步返回结果图。

**重要：这是一个 HTTP API 调用技能。必须通过 HTTP POST 请求调用 API 接口，禁止通过浏览器访问 Flyelep 网站。**

## API 接口信息

- **URL**: `POST https://www.flyelep.cn/prod-api/poster-design/api/v1/aiTool/imageWash`
- **Content-Type**: `application/json`
- **认证方式**: 在请求头中传入 `secretKey`（密钥需由用户在 Flyelep 开放平台申请：https://www.flyelep.cn/controlboard）
- **超时时间**: 建议 600 秒以上（同步返回，张数越多耗时越长）

请求头示例：

```http
Content-Type: application/json
secretKey: 用户提供的API密钥
```

> **安全说明**：不要将真实密钥写入技能文件、示例代码仓库或持久化配置中，应在运行时由用户动态提供。

## 请求 Body

```json
{
  "imageUrlList": [
    "https://example.com/a.png",
    "https://example.com/b.png"
  ],
  "prompt": "更像真实拍摄，保留商品细节"
}
```

## 响应格式

```json
{
  "code": 200,
  "msg": "操作成功",
  "data": ["https://example.com/a_result.png", "https://example.com/b_result.png"],
  "result": {
    "fileUrlList": ["https://example.com/a_result.png", "https://example.com/b_result.png"],
    "taskId": 2072923591164715009
  }
}
```

- `code=200` 表示调用成功；业务失败时 HTTP 状态码仍是 200，`code` 非 200，原因在 `msg` 里
- **优先读取 `result.fileUrlList`**：成功的结果图地址，按输入顺序排列；部分失败时只含成功项，`data` 与它相同
- `result.taskId`：整批共用的主任务 ID，19 位数字，解析时按字符串保存；可用 `/poster/queryTaskResult` 查看每张的成功或失败明细
- 结果地址 24 小时内有效，请及时下载或转存

## 参数说明

> **重要**：图片地址必须向用户索取，agent 不可自行填写。

| 字段 | 必传 | 说明 |
|------|------|------|
| imageUrlList | 是 | 待处理图片地址数组，1~20 张，单张也写成数组 |
| prompt | 否 | 洗图要求，整批共用，如「更像真实拍摄」「保留商品细节」 |

**参数规则**：
- 超过 20 张需分批调用
- 每个地址都应为公网可访问的图片直链；本地文件先按「本地文件上传」换取直链

**计费**：与站内 AI 洗图同价，按成功张数扣算力；失败的图片不扣。提交前按整批张数预估余额，余额不足直接报错；全部失败时返回第一张的失败原因，不扣算力

## 本地文件上传

用户提供的是本地文件路径而不是公网直链时，先上传换取直链。已安装 `file-upload` 技能时以该技能为准；未安装时按下面的说明直接调用上传接口。

- **URL**: `POST https://www.flyelep.cn/prod-api/poster-design/api/v1/file/upload`
- **请求方式**: `multipart/form-data`，文件字段名固定为 `file`，单次只能上传一个文件，多个文件并发调用多次
- **认证方式**: 请求头传 `secretKey`，与本技能使用同一个密钥
- **不要手动设置 `Content-Type` 请求头**，文件名必须带正确后缀；图片仅支持 `bmp`、`gif`、`jpg`、`jpeg`、`png`
- 上传不消耗算力；成功响应取 `data.fullPath` 作为公网直链，**只保证 24 小时内可访问**

```bash
# Windows/PowerShell
curl.exe -X POST "https://www.flyelep.cn/prod-api/poster-design/api/v1/file/upload" -H "secretKey: 你的密钥" --max-time 120 -F "file=@C:/path/to/a.png"

# macOS/Linux
curl -X POST "https://www.flyelep.cn/prod-api/poster-design/api/v1/file/upload" -H "secretKey: 你的密钥" --max-time 120 -F "file=@./a.png"
```

## 调用示例

> **跨平台调用说明**：
> - 请求头必须包含 `Content-Type: application/json; charset=utf-8` 和 `secretKey`
> - **Windows/PowerShell**：因 GBK 编码问题，必须先将 JSON 写入临时文件 `payload_temp.json`（UTF-8 无 BOM），再用 `curl.exe --% --data-binary @payload_temp.json` 发送请求，调用后用 `rm payload_temp.json` 清理
> - **macOS/Linux**：可直接内联 JSON

### 示例：两张图批量洗图

**Windows/PowerShell**：

```powershell
[System.IO.File]::WriteAllText("payload_temp.json", '{"imageUrlList":["https://example.com/a.png","https://example.com/b.png"],"prompt":"更像真实拍摄"}', [System.Text.UTF8Encoding]::new($false))
```
```bash
curl.exe --% -X POST "https://www.flyelep.cn/prod-api/poster-design/api/v1/aiTool/imageWash" -H "Content-Type: application/json; charset=utf-8" -H "secretKey: 你的密钥" --max-time 600 --data-binary @payload_temp.json
rm payload_temp.json
```

**macOS/Linux**：
```bash
curl -X POST "https://www.flyelep.cn/prod-api/poster-design/api/v1/aiTool/imageWash" -H "Content-Type: application/json; charset=utf-8" -H "secretKey: 你的密钥" --max-time 600 --data-binary '{"imageUrlList":["https://example.com/a.png","https://example.com/b.png"],"prompt":"更像真实拍摄"}'
```

## 常见错误及解决方案

| 错误 | 原因与解决 |
|------|-----------|
| HTTP 401 / `code` 非 200 | `secretKey` 无效、缺失或已过期，确认请求头是否正确传入 |
| `imageUrlList 不能为空` | 至少传 1 张图片 |
| `imageUrlList 最多 20 张` | 超出需分批调用 |
| 算力不足 | 按整批张数预估，充值或减少张数后重试 |
| 结果张数少于输入 | 部分图片失败，用 `result.taskId` 调 `queryTaskResult` 查看失败原因 |
| 请求超时 | 张数较多时增大超时时间，或拆成小批 |

## 执行流程

1. **向用户询问 `secretKey`**（API 密钥必须由用户提供，agent 不可自行填写）
2. 收集 1~20 张图片 URL（本地文件先上传换取直链），按需询问洗图要求
3. 调用接口，读取 `result.fileUrlList` 按输入顺序逐张展示
4. 数量少于输入时说明部分失败，并记录 `result.taskId` 备查
