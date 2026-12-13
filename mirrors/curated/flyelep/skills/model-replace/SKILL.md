---
name: model-replace
description: >-
  通过 Flyelep 模特替换 API 把原图中的模特换成指定模特，保留服装细节，可选替换背景和指定出图比例。
  当用户要求换模特、给服装图换人、用自己的模特重拍商品图时使用此技能。
---
# Flyelep 模特替换

通过 Flyelep AI Tool API 把原图中的模特换成用户提供的模特，保留服装款式和细节，可选同时替换背景，效果与站内「模特替换」一致。同步返回结果图。

**重要：这是一个 HTTP API 调用技能。必须通过 HTTP POST 请求调用 API 接口，禁止通过浏览器访问 Flyelep 网站。**

## API 接口信息

- **URL**: `POST https://www.flyelep.cn/prod-api/poster-design/api/v1/aiTool/modelReplace`
- **Content-Type**: `application/json`
- **认证方式**: 在请求头中传入 `secretKey`（密钥需由用户在 Flyelep 开放平台申请：https://www.flyelep.cn/controlboard）
- **超时时间**: 建议 300 秒（同步返回）

请求头示例：

```http
Content-Type: application/json
secretKey: 用户提供的API密钥
```

> **安全说明**：不要将真实密钥写入技能文件、示例代码仓库或持久化配置中，应在运行时由用户动态提供。

## 请求 Body

```json
{
  "sourceUrl": "https://example.com/source.png",
  "replaceImageUrl": "https://example.com/model.png",
  "backgroundImage": "https://example.com/background.png",
  "userPrompt": "保持原有姿势",
  "aspectRatio": "3:4"
}
```

## 响应格式

```json
{
  "code": 200,
  "msg": "操作成功",
  "data": ["https://example.com/result.png"],
  "result": {
    "fileUrlList": ["https://example.com/result.png"],
    "taskId": 2072923591164715009
  }
}
```

- `code=200` 表示调用成功；业务失败时 HTTP 状态码仍是 200，`code` 非 200，原因在 `msg` 里
- **优先读取 `result.fileUrlList`**：结果图地址数组（1 张），`data` 与它相同
- `result.taskId`：主任务 ID，19 位数字，解析时按字符串保存；可用 `/poster/queryTaskResult` 查明细
- 结果地址 24 小时内有效，请及时下载或转存

## 参数说明

> **重要**：原图和模特图必须向用户索取，agent 不可自行填写。

| 字段 | 必传 | 说明 |
|------|------|------|
| sourceUrl | 是 | 原图地址（含待替换的模特） |
| replaceImageUrl | 是 | 模特图地址 |
| backgroundImage | 否 | 背景图地址，不传保留原背景 |
| userPrompt | 否 | 补充要求，如「保持原有姿势」 |
| aspectRatio | 否 | 出图比例，见下表；不传或传空为智能比例 |

**aspectRatio 可选值**：`1:1`、`3:2`、`2:3`、`3:4`、`4:3`、`4:5`、`5:4`、`9:16`、`16:9`、`21:9`（与站内模特替换可选比例一致）。
- 不传或传空：智能比例，由模型参考原图自动选择画面比例，通常与原图接近
- 传其他值（如 `9:21`）直接报错，不扣算力

**计费**：与站内模特替换同价，成功扣一次算力；失败不扣，参数错误直接返回不扣算力

## 本地文件上传

用户提供的是本地文件路径而不是公网直链时，先上传换取直链。已安装 `file-upload` 技能时以该技能为准；未安装时按下面的说明直接调用上传接口。

- **URL**: `POST https://www.flyelep.cn/prod-api/poster-design/api/v1/file/upload`
- **请求方式**: `multipart/form-data`，文件字段名固定为 `file`，单次只能上传一个文件，多个文件并发调用多次
- **认证方式**: 请求头传 `secretKey`，与本技能使用同一个密钥
- **不要手动设置 `Content-Type` 请求头**，文件名必须带正确后缀；图片仅支持 `bmp`、`gif`、`jpg`、`jpeg`、`png`
- 上传不消耗算力；成功响应取 `data.fullPath` 作为公网直链，**只保证 24 小时内可访问**

```bash
# Windows/PowerShell
curl.exe -X POST "https://www.flyelep.cn/prod-api/poster-design/api/v1/file/upload" -H "secretKey: 你的密钥" --max-time 120 -F "file=@C:/path/to/model.png"

# macOS/Linux
curl -X POST "https://www.flyelep.cn/prod-api/poster-design/api/v1/file/upload" -H "secretKey: 你的密钥" --max-time 120 -F "file=@./model.png"
```

## 调用示例

> **跨平台调用说明**：
> - 请求头必须包含 `Content-Type: application/json; charset=utf-8` 和 `secretKey`
> - **Windows/PowerShell**：因 GBK 编码问题，必须先将 JSON 写入临时文件 `payload_temp.json`（UTF-8 无 BOM），再用 `curl.exe --% --data-binary @payload_temp.json` 发送请求，调用后用 `rm payload_temp.json` 清理
> - **macOS/Linux**：可直接内联 JSON

### 示例：换模特并输出 3:4 竖图

**Windows/PowerShell**：

```powershell
[System.IO.File]::WriteAllText("payload_temp.json", '{"sourceUrl":"https://example.com/source.png","replaceImageUrl":"https://example.com/model.png","aspectRatio":"3:4"}', [System.Text.UTF8Encoding]::new($false))
```
```bash
curl.exe --% -X POST "https://www.flyelep.cn/prod-api/poster-design/api/v1/aiTool/modelReplace" -H "Content-Type: application/json; charset=utf-8" -H "secretKey: 你的密钥" --max-time 300 --data-binary @payload_temp.json
rm payload_temp.json
```

**macOS/Linux**：
```bash
curl -X POST "https://www.flyelep.cn/prod-api/poster-design/api/v1/aiTool/modelReplace" -H "Content-Type: application/json; charset=utf-8" -H "secretKey: 你的密钥" --max-time 300 --data-binary '{"sourceUrl":"https://example.com/source.png","replaceImageUrl":"https://example.com/model.png","aspectRatio":"3:4"}'
```

## 常见错误及解决方案

| 错误 | 原因与解决 |
|------|-----------|
| HTTP 401 / `code` 非 200 | `secretKey` 无效、缺失或已过期，确认请求头是否正确传入 |
| `sourceUrl 不能为空` / `replaceImageUrl 不能为空` | 原图和模特图都要传 |
| `不支持的比例，可选：1:1、3:2、…` | `aspectRatio` 不在可选列表里，改成列表中的值或不传 |
| 算力不足 | 充值后重试 |
| 模特五官或服装细节不理想 | 换一张正面清晰的模特图，或用 `userPrompt` 补充要求 |

## 执行流程

1. **向用户询问 `secretKey`**（API 密钥必须由用户提供，agent 不可自行填写）
2. 收集原图、模特图 URL（本地文件先上传换取直链）；按需询问背景图、补充要求和出图比例
3. 调用接口，读取 `result.fileUrlList[0]` 展示给用户，并提醒链接 24 小时内有效
