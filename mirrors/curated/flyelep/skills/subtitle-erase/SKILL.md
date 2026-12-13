---
name: subtitle-erase
description: >-
  通过 Flyelep 字幕擦除 API 去掉视频中的字幕，支持智能识别或框选区域擦除，视频 1~60 秒。
  当用户要求去字幕、擦除视频里的文字、去掉字幕条时使用此技能。
---
# Flyelep 字幕擦除

通过 Flyelep AI Tool API 擦除视频中的字幕，效果与站内「字幕擦除」一致。`smart` 自动识别字幕，`box` 按框选区域擦除（整段视频生效）。

**重要：这是一个 HTTP API 调用技能。必须通过 HTTP POST 请求调用 API 接口，禁止通过浏览器访问 Flyelep 网站。**
**注意：此接口为异步接口，只返回任务ID，需要通过 `queryTaskResult` 轮询获取结果视频。**

## API 接口信息

- **认证方式**: 在请求头中传入 `secretKey`（密钥需由用户在 Flyelep 开放平台申请：https://www.flyelep.cn/controlboard）
- **Content-Type**: `application/json`

请求头示例：

```http
Content-Type: application/json
secretKey: 用户提供的API密钥
```

> **安全说明**：不要将真实密钥写入技能文件、示例代码仓库或持久化配置中，应在运行时由用户动态提供。

### 创建任务

- **URL**: `POST https://www.flyelep.cn/prod-api/poster-design/api/v1/aiTool/subtitleErase`
- **超时时间**: 建议 60 秒（提交时要读取视频时长，随后立即返回任务ID）

### 查询结果

- **URL**: `POST https://www.flyelep.cn/prod-api/poster-design/api/v1/poster/queryTaskResult`
- **超时时间**: 建议 30 秒

## 请求 Body

智能擦除：
```json
{
  "videoUrl": "https://example.com/video.mp4"
}
```

框选擦除（底部字幕条）：
```json
{
  "videoUrl": "https://example.com/video.mp4",
  "eraseMode": "box",
  "eraseAreas": [
    {"leftTopX": 0.05, "leftTopY": 0.82, "rightBottomX": 0.95, "rightBottomY": 0.95}
  ]
}
```

查询结果：
```json
{
  "agentGenerateTaskId": "任务ID"
}
```

## 响应格式

创建任务：
```json
{
  "code": 200,
  "msg": "操作成功",
  "data": {
    "agentGenerateTaskId": "2072923591164715009"
  }
}
```

查询任务结果：
```json
{
  "code": 200,
  "data": {
    "status": 2,
    "consumePoints": 10,
    "taskList": [
      {
        "taskStatus": 2,
        "executeResult": "https://example.com/result.mp4"
      }
    ]
  }
}
```

- `code=200` 表示调用成功；业务失败（参数校验、算力不足等）时 HTTP 状态码仍是 200，`code` 非 200，原因在 `msg` 里
- `data.agentGenerateTaskId` 为任务ID（字符串），原样用于后续查询
- `data.taskList[0].taskStatus`: 0-待生成，1-生成中，2-成功，3-失败
- `taskStatus=2` 时 `executeResult` 为结果视频地址（24 小时内有效）；`taskStatus=3` 时为失败原因
- `data.status`（1 进行中 / 2 成功 / 3 失败）：**不为 1 即可停止轮询**
- `data.consumePoints`：本次实际消耗的算力

## 参数说明

> **重要**：`videoUrl` 必须向用户索取，agent 不可自行填写；框选擦除时擦除区域要与用户确认。

| 字段 | 必传 | 说明 |
|------|------|------|
| videoUrl | 是 | 视频公网地址，时长 1~60 秒 |
| eraseMode | 否 | `smart` 智能擦除（默认，自动识别字幕）/ `box` 框选擦除 |
| eraseAreas | box 时必传 | 框选区域数组，1~5 个；每个区域传 `leftTopX`、`leftTopY`、`rightBottomX`、`rightBottomY` |

**参数规则**：
- `eraseAreas` 坐标为占画面宽高的比例（0~1，左上角为原点），整段视频生效
- 字幕位置固定（如底部字幕条）时用 `box` 更稳；位置不固定或不确定时用 `smart`

**计费**：与站内字幕擦除同价，成功按视频秒数（四舍五入）扣算力；失败不扣。提交时余额不足直接报错，不创建任务

## 异步任务流程

1. 调用 `subtitleErase` 提交任务，从响应 `data.agentGenerateTaskId` 获取任务ID
2. 用 `agentGenerateTaskId` 调用 `queryTaskResult` 轮询（通常几分钟出结果，建议每 10 秒查一次）
3. `data.status=1` 时继续轮询
4. `taskStatus=2` 时 `executeResult` 为结果视频地址，展示给用户并提醒 24 小时内有效
5. `taskStatus=3` 时 `executeResult` 为失败原因，停止轮询

> **轮询策略**：整体超时建议设置为 30 分钟

## 本地文件上传

用户提供的是本地文件路径而不是公网直链时，先上传换取直链。已安装 `file-upload` 技能时以该技能为准；未安装时按下面的说明直接调用上传接口。

- **URL**: `POST https://www.flyelep.cn/prod-api/poster-design/api/v1/file/upload`
- **请求方式**: `multipart/form-data`，文件字段名固定为 `file`，单次只能上传一个文件
- **认证方式**: 请求头传 `secretKey`，与本技能使用同一个密钥
- **超时时间**: 视频体积大、上传耗时长，建议 300 秒
- **不要手动设置 `Content-Type` 请求头**，文件名必须带正确后缀
- 上传不消耗算力；成功响应取 `data.fullPath` 作为公网直链，**只保证 24 小时内可访问**
- 网络慢（如在海外）或上传经常超时，可改用直传，做法见 `file-upload` 技能「直传」一节

```bash
# Windows/PowerShell
curl.exe -X POST "https://www.flyelep.cn/prod-api/poster-design/api/v1/file/upload" -H "secretKey: 你的密钥" --max-time 300 -F "file=@C:/path/to/video.mp4"

# macOS/Linux
curl -X POST "https://www.flyelep.cn/prod-api/poster-design/api/v1/file/upload" -H "secretKey: 你的密钥" --max-time 300 -F "file=@./video.mp4"
```

## 调用示例

> **跨平台调用说明**：
> - 请求头必须包含 `Content-Type: application/json; charset=utf-8` 和 `secretKey`
> - **Windows/PowerShell**：因 GBK 编码问题，必须先将 JSON 写入临时文件 `payload_temp.json`（UTF-8 无 BOM），再用 `curl.exe --% --data-binary @payload_temp.json` 发送请求，调用后用 `rm payload_temp.json` 清理
> - **macOS/Linux**：可直接内联 JSON

### 示例：智能擦除字幕并查询结果

**Windows/PowerShell**：

```powershell
[System.IO.File]::WriteAllText("payload_temp.json", '{"videoUrl":"https://example.com/video.mp4"}', [System.Text.UTF8Encoding]::new($false))
```
```bash
curl.exe --% -X POST "https://www.flyelep.cn/prod-api/poster-design/api/v1/aiTool/subtitleErase" -H "Content-Type: application/json; charset=utf-8" -H "secretKey: 你的密钥" --max-time 60 --data-binary @payload_temp.json
```

用返回的任务ID轮询（每 10 秒左右，直到 `data.status` 不为 1）：
```powershell
[System.IO.File]::WriteAllText("payload_temp.json", '{"agentGenerateTaskId":"2072923591164715009"}', [System.Text.UTF8Encoding]::new($false))
```
```bash
curl.exe --% -X POST "https://www.flyelep.cn/prod-api/poster-design/api/v1/poster/queryTaskResult" -H "Content-Type: application/json; charset=utf-8" -H "secretKey: 你的密钥" --max-time 30 --data-binary @payload_temp.json
rm payload_temp.json
```

**macOS/Linux**：
```bash
curl -X POST "https://www.flyelep.cn/prod-api/poster-design/api/v1/aiTool/subtitleErase" -H "Content-Type: application/json; charset=utf-8" -H "secretKey: 你的密钥" --max-time 60 --data-binary '{"videoUrl":"https://example.com/video.mp4"}'

curl -X POST "https://www.flyelep.cn/prod-api/poster-design/api/v1/poster/queryTaskResult" -H "Content-Type: application/json; charset=utf-8" -H "secretKey: 你的密钥" --max-time 30 --data-binary '{"agentGenerateTaskId":"2072923591164715009"}'
```

## 常见错误及解决方案

| 错误 | 原因与解决 |
|------|-----------|
| HTTP 401 / `code` 非 200 | `secretKey` 无效、缺失或已过期，确认请求头是否正确传入 |
| `无法读取视频时长，请确认 videoUrl 是可公网访问的视频地址` | 链接不是视频直链或无法公开访问，换直链或先上传 |
| `视频时长需在 1–60 秒之间` | 超过 60 秒先裁剪 |
| `擦除方式不正确` | `eraseMode` 只能是 `smart` 或 `box` |
| `请先框选擦除区域` / `最多框选 5 个区域` | `box` 模式要传 1~5 个 `eraseAreas` |
| `擦除区域坐标不正确` | 坐标须在 0~1 之间，右下角大于左上角 |
| 算力不足 | 充值后重试；提交时余额不足不会建任务 |
| `taskStatus=3` | 看 `executeResult` 里的失败原因，失败不扣算力 |

## 执行流程

1. **向用户询问 `secretKey`**（API 密钥必须由用户提供，agent 不可自行填写）
2. 收集视频 URL（本地文件先上传换取直链），确认用智能擦除还是框选擦除
3. 调用创建任务接口，获取 `data.agentGenerateTaskId`
4. 轮询 `queryTaskResult`，成功后展示结果视频地址
