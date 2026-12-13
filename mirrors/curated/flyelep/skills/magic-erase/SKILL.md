---
name: magic-erase
description: >-
  通过 Flyelep 魔法消除 API 擦除图片中的指定区域并智能补全背景。
  当用户要求去掉图片里的杂物、水印、路人、多余文字，或消除某块区域时使用此技能。
---
# Flyelep 魔法消除

通过 Flyelep AI Tool API 擦除图片中涂抹或框选的区域，并按周围画面智能补全背景，效果与站内「魔法消除」一致。同步返回结果图。

**重要：这是一个 HTTP API 调用技能。必须通过 HTTP POST 请求调用 API 接口，禁止通过浏览器访问 Flyelep 网站。**

## API 接口信息

- **URL**: `POST https://www.flyelep.cn/prod-api/poster-design/api/v1/aiTool/magicErase`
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

框选擦除：
```json
{
  "imageUrl": "https://example.com/product.jpg",
  "selectedArea": {
    "topLeftX": 0.62,
    "topLeftY": 0.05,
    "bottomRightX": 0.95,
    "bottomRightY": 0.18
  }
}
```

遮罩擦除：
```json
{
  "imageUrl": "https://example.com/product.jpg",
  "maskUrl": "https://example.com/mask.png"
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
- `result.taskId`：主任务 ID，19 位数字，解析时按字符串保存（转成数字会丢精度），可用 `/poster/queryTaskResult` 查明细
- 结果地址 24 小时内有效，请及时下载或转存

## 参数说明

> **重要**：`imageUrl` 和要擦除的区域必须向用户索取或与用户确认，agent 不可自行猜测。

| 字段 | 必传 | 说明 |
|------|------|------|
| imageUrl | 是 | 原图公网地址 |
| maskUrl | 二选一 | 遮罩图地址，白色为擦除区域，须与原图分辨率相同 |
| selectedArea | 二选一 | 框选区域，`topLeftX`、`topLeftY`、`bottomRightX`、`bottomRightY` 四个值都要传 |

**参数规则**：
- `maskUrl` 与 `selectedArea` 至少传一个，都传时擦除两者并集
- `selectedArea` 是归一化坐标：以图片左上角为原点，横向占宽度的比例、纵向占高度的比例，取值 0~1；右下角须大于左上角
- 用户只描述了位置（如「右上角的水印」）时，按描述换算出框选坐标，并在调用前把框选范围告诉用户确认

**计费**：与站内魔法消除同价，成功扣一次算力；失败不扣，参数错误直接返回不扣算力

## 本地文件上传

用户提供的是本地文件路径而不是公网直链时，先上传换取直链。已安装 `file-upload` 技能时以该技能为准；未安装时按下面的说明直接调用上传接口。

- **URL**: `POST https://www.flyelep.cn/prod-api/poster-design/api/v1/file/upload`
- **请求方式**: `multipart/form-data`，文件字段名固定为 `file`，单次只能上传一个文件
- **认证方式**: 请求头传 `secretKey`，与本技能使用同一个密钥
- **不要手动设置 `Content-Type` 请求头**，文件名必须带正确后缀；图片仅支持 `bmp`、`gif`、`jpg`、`jpeg`、`png`
- 上传不消耗算力；成功响应取 `data.fullPath` 作为公网直链，**只保证 24 小时内可访问**

```bash
# Windows/PowerShell
curl.exe -X POST "https://www.flyelep.cn/prod-api/poster-design/api/v1/file/upload" -H "secretKey: 你的密钥" --max-time 120 -F "file=@C:/path/to/product.png"

# macOS/Linux
curl -X POST "https://www.flyelep.cn/prod-api/poster-design/api/v1/file/upload" -H "secretKey: 你的密钥" --max-time 120 -F "file=@./product.png"
```

## 调用示例

> **跨平台调用说明**：
> - 请求头必须包含 `Content-Type: application/json; charset=utf-8` 和 `secretKey`
> - **Windows/PowerShell**：因 GBK 编码问题，必须先将 JSON 写入临时文件 `payload_temp.json`（UTF-8 无 BOM），再用 `curl.exe --% --data-binary @payload_temp.json` 发送请求，调用后用 `rm payload_temp.json` 清理
> - **macOS/Linux**：可直接内联 JSON

### 示例：去掉右上角水印

**Windows/PowerShell**：

```powershell
[System.IO.File]::WriteAllText("payload_temp.json", '{"imageUrl":"https://example.com/product.jpg","selectedArea":{"topLeftX":0.62,"topLeftY":0.05,"bottomRightX":0.95,"bottomRightY":0.18}}', [System.Text.UTF8Encoding]::new($false))
```
```bash
curl.exe --% -X POST "https://www.flyelep.cn/prod-api/poster-design/api/v1/aiTool/magicErase" -H "Content-Type: application/json; charset=utf-8" -H "secretKey: 你的密钥" --max-time 300 --data-binary @payload_temp.json
rm payload_temp.json
```

**macOS/Linux**：
```bash
curl -X POST "https://www.flyelep.cn/prod-api/poster-design/api/v1/aiTool/magicErase" -H "Content-Type: application/json; charset=utf-8" -H "secretKey: 你的密钥" --max-time 300 --data-binary '{"imageUrl":"https://example.com/product.jpg","selectedArea":{"topLeftX":0.62,"topLeftY":0.05,"bottomRightX":0.95,"bottomRightY":0.18}}'
```

## 常见错误及解决方案

| 错误 | 原因与解决 |
|------|-----------|
| HTTP 401 / `code` 非 200 | `secretKey` 无效、缺失或已过期，确认请求头是否正确传入 |
| `请涂抹或框选需要消除的区域` | `maskUrl`、`selectedArea` 都没传，至少传一个 |
| `框选区域坐标不完整` | `selectedArea` 四个坐标都要传 |
| `框选区域坐标须在 0~1 范围内` | 坐标是占图片宽高的比例，不是像素 |
| `框选区域右下角坐标须大于左上角` | 检查是否把左上角和右下角写反 |
| 算力不足 | 充值后重试 |
| 消除后残留或补全不自然 | 框选范围略大于要擦除的物体，或改用更贴合的遮罩图 |

## 执行流程

1. **向用户询问 `secretKey`**（API 密钥必须由用户提供，agent 不可自行填写）
2. 收集原图 URL（本地文件先上传换取直链）
3. 确认要擦除的区域：用户有遮罩图用 `maskUrl`，否则换算成 `selectedArea` 并与用户确认
4. 调用接口，读取 `result.fileUrlList[0]` 展示给用户，并提醒链接 24 小时内有效
