---
name: video-segment-edit
description: >-
  通过 Flyelep 视频局部编辑 API 只重新生成视频中的一个片段（4~15 秒）并拼回原片，原片音轨保留，返回整条视频。
  当用户要求改视频里的某一段、替换某几秒的画面、局部修改视频内容时使用此技能。
---
# Flyelep 视频局部编辑

通过 Flyelep AI Tool API 按描述重新生成视频中的一个片段，再拼回原片，返回整条视频（总时长与原片一致，原片音轨整条保留），效果与站内「视频局部编辑」一致。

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

- **URL**: `POST https://www.flyelep.cn/prod-api/poster-design/api/v1/aiTool/videoSegmentEdit`
- **超时时间**: 建议 60 秒（提交时要校验视频格式、大小和时长，随后立即返回任务ID）

### 查询结果

- **URL**: `POST https://www.flyelep.cn/prod-api/poster-design/api/v1/poster/queryTaskResult`
- **超时时间**: 建议 30 秒

## 请求 Body

```json
{
  "sourceVideoUrl": "https://example.com/video.mp4",
  "segmentStartMs": 2000,
  "segmentEndMs": 7000,
  "prompt": "把桌上的杯子换成参考图里的保温杯",
  "referenceImageList": ["https://example.com/cup.png"]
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
    "consumePoints": 50,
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
- `taskStatus=2` 时 `executeResult` 为整条结果视频地址（24 小时内有效）；`taskStatus=3` 时为失败原因
- `data.status`（1 进行中 / 2 成功 / 3 失败）：**不为 1 即可停止轮询**
- `data.consumePoints`：本次实际消耗的算力

## 参数说明

> **重要**：原视频、要改的片段和修改描述必须向用户索取或确认，agent 不可自行填写。

| 字段 | 必传 | 说明 |
|------|------|------|
| sourceVideoUrl | 是 | 原视频公网地址，mp4/mov，时长 2~60 秒，不超过 50MB |
| segmentStartMs | 是 | 片段起点（毫秒） |
| segmentEndMs | 是 | 片段终点（毫秒，不含） |
| prompt | 是 | 这一段要怎么改，最多 300 字 |
| referenceImageList | 否 | 参考图地址，最多 9 张，仅支持 jpg/png |

**参数规则**：
- 片段时长 = `segmentEndMs - segmentStartMs`，须为 4~15 秒的整数秒（如 5000），终点不能超出原视频
- 用户按秒描述时换算成毫秒，如「第 2 秒到第 7 秒」→ `2000` / `7000`
- 原片音轨整条保留，片段内的新画面不会重新配音

**计费**：与站内视频局部编辑同价，按原视频分辨率档、片段秒数扣算力，传参考图时片段秒数按两倍计；成功才扣，失败不扣。提交时余额不足直接报错，不创建任务。**调用前先和用户确认片段时长和是否传参考图**

## 异步任务流程

1. 调用 `videoSegmentEdit` 提交任务，从响应 `data.agentGenerateTaskId` 获取任务ID
2. 用 `agentGenerateTaskId` 调用 `queryTaskResult` 轮询（通常 5~15 分钟出结果，建议每 15 秒查一次）
3. `data.status=1` 时继续轮询
4. `taskStatus=2` 时 `executeResult` 为整条结果视频地址，展示给用户并提醒 24 小时内有效
5. `taskStatus=3` 时 `executeResult` 为失败原因，停止轮询

> **轮询策略**：整体超时建议设置为 60 分钟

## 本地文件上传

用户提供的是本地文件路径而不是公网直链时，先上传换取直链。已安装 `file-upload` 技能时以该技能为准；未安装时按下面的说明直接调用上传接口。

- **URL**: `POST https://www.flyelep.cn/prod-api/poster-design/api/v1/file/upload`
- **请求方式**: `multipart/form-data`，文件字段名固定为 `file`，单次只能上传一个文件，多个文件并发调用多次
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

### 示例：替换第 2~7 秒里的商品

**Windows/PowerShell**：

```powershell
[System.IO.File]::WriteAllText("payload_temp.json", '{"sourceVideoUrl":"https://example.com/video.mp4","segmentStartMs":2000,"segmentEndMs":7000,"prompt":"把桌上的杯子换成参考图里的保温杯","referenceImageList":["https://example.com/cup.png"]}', [System.Text.UTF8Encoding]::new($false))
```
```bash
curl.exe --% -X POST "https://www.flyelep.cn/prod-api/poster-design/api/v1/aiTool/videoSegmentEdit" -H "Content-Type: application/json; charset=utf-8" -H "secretKey: 你的密钥" --max-time 60 --data-binary @payload_temp.json
```

用返回的任务ID轮询（每 15 秒左右，直到 `data.status` 不为 1）：
```powershell
[System.IO.File]::WriteAllText("payload_temp.json", '{"agentGenerateTaskId":"2072923591164715009"}', [System.Text.UTF8Encoding]::new($false))
```
```bash
curl.exe --% -X POST "https://www.flyelep.cn/prod-api/poster-design/api/v1/poster/queryTaskResult" -H "Content-Type: application/json; charset=utf-8" -H "secretKey: 你的密钥" --max-time 30 --data-binary @payload_temp.json
rm payload_temp.json
```

**macOS/Linux**：
```bash
curl -X POST "https://www.flyelep.cn/prod-api/poster-design/api/v1/aiTool/videoSegmentEdit" -H "Content-Type: application/json; charset=utf-8" -H "secretKey: 你的密钥" --max-time 60 --data-binary '{"sourceVideoUrl":"https://example.com/video.mp4","segmentStartMs":2000,"segmentEndMs":7000,"prompt":"把桌上的杯子换成参考图里的保温杯","referenceImageList":["https://example.com/cup.png"]}'

curl -X POST "https://www.flyelep.cn/prod-api/poster-design/api/v1/poster/queryTaskResult" -H "Content-Type: application/json; charset=utf-8" -H "secretKey: 你的密钥" --max-time 30 --data-binary '{"agentGenerateTaskId":"2072923591164715009"}'
```

## 常见错误及解决方案

| 错误 | 原因与解决 |
|------|-----------|
| HTTP 401 / `code` 非 200 | `secretKey` 无效、缺失或已过期，确认请求头是否正确传入 |
| `片段时长需在 4~15 秒之间` / `片段时长需为整数秒` | 调整起止，使时长为 4~15 的整数秒 |
| `片段终点超出原视频时长` | `segmentEndMs` 不能大于原视频时长 |
| `修改描述不能超过 300 字` | 缩短 `prompt` |
| `替换素材最多 9 张` / `替换素材仅支持 JPG/PNG 图片` | 参考图最多 9 张，webp 等格式先转成 jpg/png |
| `sourceVideoUrl 仅支持 mp4/mov 格式` | 先转码 |
| `视频大小不能超过 50MB` / `视频时长需在 2–60 秒之间` | 压缩或裁剪后重试 |
| 算力不足 | 充值后重试；提交时余额不足不会建任务 |
| `taskStatus=3` | 看 `executeResult` 里的失败原因，失败不扣算力 |

## 执行流程

1. **向用户询问 `secretKey`**（API 密钥必须由用户提供，agent 不可自行填写）
2. 收集原视频 URL（本地文件先上传换取直链），确认要改的起止时间和修改描述
3. 按需收集参考图，告知片段时长和传参考图对费用的影响
4. 调用创建任务接口，获取 `data.agentGenerateTaskId`
5. 轮询 `queryTaskResult`，成功后展示整条结果视频地址
