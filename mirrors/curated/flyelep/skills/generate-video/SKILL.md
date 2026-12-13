---
name: generate-video
description: >-
  通过 Flyelep 异步生成视频 API，根据文本提示词生成产品视频或创意视频；支持 AI 直出、AI 成片（专家模式整条成片）、
  AI 剪辑（把上传的图片、视频、音频剪成成片）三种制作方式。
  当用户要求生成视频、AI生成视频、文本转视频、根据描述生成视频、AI 成片、AI 剪辑、把素材剪成视频时使用此技能。
---
# Flyelep 异步生成视频

通过 Flyelep AI Tool API 异步生成电商视频，每次生成 1 条。用 `makeMode` 选制作方式：

| makeMode | 名称 | 适合 | 要点 |
|---|---|---|---|
| `native`（默认） | AI 直出 | 短镜头、首尾帧、指定模型直接出片 | 参考图 / 参考视频 / 首尾帧至少一项；`duration`、`resolution` 必传 |
| `smart` | AI 成片 | 带台词、配音、字幕、配乐的整条带货片 | 自动采用第一个推荐创意方向；参数见「AI 成片与 AI 剪辑」 |
| `aiedit` | AI 剪辑 | 已有实拍图片、视频，剪成一条成片 | 图片、视频至少一种；不调视频大模型，2 算力/秒 |

用户没说制作方式时按 `native`；用户提到“成片”“专家模式”“带口播的完整视频”时建议 `smart`，提到“剪辑”“用我拍的素材剪”时建议 `aiedit`，并向用户确认。

**重要：这是一个 HTTP API 调用技能。必须通过 HTTP POST 请求调用 API 接口，禁止通过浏览器访问 Flyelep 网站。**
**注意：此接口为异步接口，只返回任务ID，需要通过视频结果查询接口 `videoGen/queryResult` 获取最终结果（不要用图片类的 `queryTaskResult`）。**

## API 接口信息

### 创建任务

- **URL**: `POST https://www.flyelep.cn/prod-api/poster-design/api/v1/poster/generateVideo`
- **Content-Type**: `application/json`
- **认证方式**: 在请求头中传入 `secretKey`（密钥需由用户在 Flyelep 开放平台申请：https://www.flyelep.cn/controlboard）
- **超时时间**: 建议 60-120 秒

请求头示例：

```http
Content-Type: application/json
secretKey: 用户提供的API密钥
```

> **安全说明**：`secretKey` 必须放在请求头中，这是 AI 工具接口的统一鉴权要求。不要将真实密钥写入技能文件、示例代码仓库或持久化配置中，应在运行时由用户动态提供。

### 查询结果

- **URL**: `POST https://www.flyelep.cn/prod-api/poster-design/api/v1/poster/videoGen/queryResult`
- **Content-Type**: `application/json`
- **认证方式**: 在请求 Header 中传入 `secretKey`
- **超时时间**: 建议 30 秒
- **说明**: 视频类任务专用查询接口，返回格式与图片类 `queryTaskResult` 相同。需轮询获取最终视频 URL（视频生成耗时较长，整体轮询超时建议 20 分钟）

## 请求 Body

创建任务：
```json
{
  "query": "为这款智能手表制作一个展示视频，突出运动监测功能",
  "platformType": "Amazon",
  "languageType": "英文",
  "videoModelType": "pro",
  "aspectRatio": "16:9",
  "needVoice": true,
  "duration": 10,
  "resolution": "720p",
  "videoTag": "主图视频",
  "referenceImageStr": "https://example.com/product1.png,https://example.com/product2.png"
}
```

查询结果：
```json
{
  "agentGenerateTaskId": "创建任务返回的任务ID"
}
```

## 响应格式

提交请求（异步）：
```json
{
  "code": 200,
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
    "taskList": [
      {
        "taskStatus": 2,
        "executeResult": "https://example.com/result_video.mp4"
      }
    ]
  }
}
```

- `code=200` 表示调用成功；业务失败时 HTTP 状态码仍是 200，`code` 为 500 等，原因在 `msg` 里
- `data.agentGenerateTaskId` 为异步任务ID（字符串，避免长整型精度丢失），原样用于后续查询
- `data.taskList[].taskStatus`: 0-待生成，1-生成中，2-生成成功，3-生成失败；本接口每次只生成 1 条，看 `taskList[0]` 即可
- `data.taskList[].executeResult`: 成功时为视频 URL，失败时为失败原因
- `data.status`（整体状态，1 进行中 / 2 全部成功 / 3 全部失败 / 4 部分成功）：**不为 1 即可停止轮询**
- 将结果视频展示给用户

## 参数说明

### 必传参数

> **重要**：以下必传参数必须通过询问用户获取，agent 不可自行填写。调用本技能时，应先向用户列出必传参数与可选参数表格，由用户确认或提供后再执行。

| 字段 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| query | string(0,1000) | - | 视频生成的具体需求描述（最多1000个字符长度） |
| duration | Integer | - | 视频时长（单位：秒，取值 4-30） |
| resolution | String | - | 分辨率：`480p`、`720p`、`1080p`、`4K`；`fast`、`ultra` 仅支持 `480p`、`720p` |
| 参考素材 | String | - | `referenceImageStr` / `referenceVideoStr` / `firstFrame` / `lastFrame` 至少传一个，全部不传接口直接报错 |

> 服务端强校验 `duration`（4-30 秒）、`resolution`（与模型档位组合）、`videoModelType` 取值和参考素材至少一项。下表字段虽非强校验，但直接决定成片效果，调用前应与用户确认。

### 建议确认的参数

| 字段 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| platformType | String | Amazon | 平台类型 |
| languageType | String | 英文 | 语言 |
| videoModelType | String | pro | 视频模型档位 |
| needVoice | Boolean | - | 是否生成配音音频 |
| videoTag | String | - | 视频业务标签 |

### 可选参数

| 字段 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| aspectRatio | String | adaptive | 画面比例 |
| needText | Boolean | false | 是否需要字幕 |
| referenceImageStr | String | - | 参考图片，多个以英文逗号分隔 |
| referenceVideoStr | String | - | 参考视频，多个以英文逗号分隔 |
| referenceAudioStr | String | - | 参考音频，多个以英文逗号分隔 |
| firstFrame | String | - | 首帧图片 URL |
| lastFrame | String | - | 尾帧图片 URL |
| faceAssetId | String | - | 人脸素材 ID（需先在 Flyelep 完成人像库认证后获得），多个以英文逗号分隔；用户没有就不传 |

### 参数映射规则

#### query（需求描述）
- 用户对视频的具体生成需求
- 最多1000个字符长度
- 保留用户原始意图，不要改写成另一个主题

#### platformType（平台类型）
支持以下平台：
- 跨境电商：`Amazon`、`temu`、`Shopee`、`TikTok Shop`、`AliExpress`、`阿里巴巴国际站`、`OZON`、`Lazada`、`DHgate`、`Coupang`、`11Street`、`Wayfair`、`Etsy`、`Noon`、`eBay`
- 中文电商：`淘宝`、`京东`、`拼多多`、`1688`、`小红书`、`抖音`
- 默认值：`Amazon`

#### languageType（语言类型）
- 支持：`英文`、`中文简体`
- 默认值：`英文`

#### videoModelType（视频模型）
- `pro`：Flyelep Dance 2.0（高质量，默认，支持全部分辨率）
- `fast`：Flyelep Dance 2.0 Fast（快速生成，仅 480p / 720p）
- `ultra`：Flyelep Dance 2.5（最高画质，单段最长 30 秒，仅 480p / 720p）
- 只接受这三个取值，大小写不敏感；不传时按 `pro` 处理，传其它值接口报「videoModelType 仅支持 pro / fast / ultra」

#### aspectRatio（画面比例）
- `adaptive`：智能比例（默认）
- `1:1`、`4:3`、`3:4`、`16:9`、`9:16`、`21:9`

#### needVoice（配音控制）
- `true`：有配音
- `false`：无配音

#### needText（字幕控制）
- `true`：生成字幕
- `false` 或不传：不生成字幕

#### duration（视频时长）
- 范围：4-30 秒，单位为秒，必传
- 不传报「视频时长 duration 不能为空」，小于 4 秒报「视频时长 duration 最少为 4 秒」，大于 30 秒报「视频时长 duration 最多为 30 秒」
- 超过单段模型上限（`pro`/`fast` 15 秒、`ultra` 30 秒）的时长由工作流自动拆分为多段分镜后拼接，因此长视频耗时明显更久，轮询超时要放宽
- 首尾帧模式下，`pro`/`fast` 建议不超过 15 秒：拆分后的多段分镜不携带首尾帧，超过单段上限时指定的首尾帧可能不生效

#### resolution（分辨率）
- 必传，支持：`480p`、`720p`、`1080p`、`4K`（大小写不敏感，不支持 `2K`）
- `fast`、`ultra` 仅支持 `480p`、`720p`，传其它值报「videoModelType=fast 时 resolution 仅支持 480p / 720p」；`pro` 支持全部档位
- 不传报「分辨率 resolution 不能为空」，传不支持的值报「分辨率 resolution 仅支持 480p / 720p / 1080p / 4K」

#### videoTag（视频业务标签）
- `主图视频`：产品主图展示
- `种草视频`：产品种草推荐
- `品牌宣传`：品牌形象宣传

#### 生成方式
- 全能参考模式：使用参考图片、视频、音频生成视频，`referenceImageStr` 与 `referenceVideoStr` 至少传一个（只传音频不算），视频会根据这些参考内容生成。
- 首尾帧模式：使用首帧图片、尾帧图片生成视频，`firstFrame`、`lastFrame` 至少传一个（通常两者都传），视频会根据这些图片生成。
- 本接口不支持纯文生视频：四类视觉素材全不传时接口报「请上传参考素材，referenceImageStr / referenceVideoStr / firstFrame / lastFrame 任传一个即可」。
- 在提交请求前，请询问用户使用哪种模式。

#### referenceImageStr（参考图片）
- 当用户指定使用全能参考模式的时候使用（与 `referenceVideoStr` 至少传一个）；如果是首尾帧模式的时候，此参数必须为空，不能使用
- 多个以英文逗号分隔
- 最多6张图片，单个不超过10MB
- **注意**：图片、视频和音频文件总数不能超出6个
- 如果用户提供本地文件路径，先按「本地文件上传」章节换取公网直链，再填入此参数

#### referenceVideoStr（参考视频）
- 当用户指定使用全能参考模式的时候使用（与 `referenceImageStr` 至少传一个）；如果是首尾帧模式的时候，此参数必须为空，不能使用
- 多个以英文逗号分隔
- 最多3条视频，单个不超过50MB
- 总时长不能超过15秒
- **禁止人像**
- **注意**：图片、视频和音频文件总数不能超出6个
- 如果用户提供本地文件路径，先按「本地文件上传」章节换取公网直链，再填入此参数

#### referenceAudioStr（参考音频）
- 当用户指定使用全能参考模式的时候，才可以使用，但可以为空；如果是首尾帧模式的时候，此参数必须为空，不能使用
- 多个以英文逗号分隔
- 最多3条音频，单个不超过50MB
- 总时长不能超过15秒
- **注意**：图片、视频和音频文件总数不能超出6个
- 如果用户提供本地文件路径，先按「本地文件上传」章节换取公网直链，再填入此参数

#### firstFrame（首帧图片）
- 当用户指定使用首尾帧模式的时候，才可以使用（与 `lastFrame` 至少传一个）
- 只能上传一张图片
- **重要**：首帧图片不能同图片、视频、音频一起使用
- 如果用户提供本地文件路径，先按「本地文件上传」章节换取公网直链，再填入此参数

#### lastFrame（尾帧图片）
- 当用户指定使用首尾帧模式的时候，才可以使用（与 `firstFrame` 至少传一个）
- 只能上传一张图片
- **重要**：尾帧图片不能同图片、视频、音频一起使用
- 如果用户提供本地文件路径，先按「本地文件上传」章节换取公网直链，再填入此参数

## AI 成片与 AI 剪辑（makeMode=smart / aiedit）

效果、扣费与 Flyelep 网站专家模式一致：后台出创意方向，默认采用第一个；传 `creativeDirection=1` 可以先把 4 个方向给用户选（见下方「先选创意方向」）。不能换一批、重做镜头。上面 AI 直出的参数规则不适用于这两种模式。

| 字段 | smart（AI 成片） | aiedit（AI 剪辑） |
|---|---|---|
| query | 必传，最多 2000 字 | 必传，最多 2000 字 |
| videoTag | `智能推荐`（默认，AI 按需求挑类型）、`口播带货`、`好物种草`、`门店引流`、`爆款复刻`、`科普干货`、`剧情带货`、`活动促销`、`产品大片`、`品牌故事`、`自由创作` | 同左，不支持 `爆款复刻` |
| replicaVideoUrl | `爆款复刻` 必传：要照着拍的爆款视频，≤60 秒，只学结构节奏、不进成片 | 不传 |
| referenceImageStr | 商品图，最多 9 张，可不传 | 图片素材，最多 9 张 |
| referenceVideoStr | 视频素材，最多 3 段、每段 ≤60 秒 | 同左；图片和视频至少传一种 |
| referenceAudioStr | 音频素材，最多 1 个、≤5 分钟 | 同左 |
| referenceFileStr | 参考文档（txt、md、csv、pdf、docx、xlsx），最多 3 个 | 同左 |
| videoModelType | 同 AI 直出的档位，另可选 `happywan`；不传默认 `ultra` | 不传 |
| duration | 10–60 秒，默认 15 | 10–180 秒，默认 20 |
| resolution | `480p`、`720p`（默认）、`1080p` | `720p`（默认）、`1080p` |
| aspectRatio | `adaptive`（智能比例，默认）、`9:16`、`3:4`、`1:1`、`16:9`、`4:3`、`21:9` | 同左 |
| languageType | 配音语言，默认 `中文简体`，支持 18 种（如 `英文`、`日语`、`西班牙语`） | 字幕和配音语言，同左 |
| needText | `false` 时不出字幕 | 同左 |
| voiceId / bgmId / captionStyle | 配音音色 / 背景音乐（`none` 不要）/ 字幕样式，都可不传 | 同左 |

- 传了这两种模式不支持的参数（`firstFrame`、`lastFrame`、`faceAssetId`、`faceImageUrl`，aiedit 的 `videoModelType`）或取值超范围时直接报错并写明参数，不建任务、不扣费；余额不足报「算力不足」
- 扣费：AI 成片按模型单价 × 成片秒数，AI 剪辑 2 算力/秒，成片后一次扣，失败不扣
- 出片通常 5~20 分钟，建议每 30 秒查询一次，整体轮询超时放宽到 60 分钟
- 成功时 `taskList[0]` 另有 `duration`（成片秒数），`data.consumePoints` 为实扣算力
- 返回「暂未开放」时说明该账号还不能用这种模式，请改用 `native`

AI 剪辑请求示例：

```json
{
  "makeMode": "aiedit",
  "query": "把这些门店实拍剪成一条 20 秒的探店视频，节奏轻快",
  "videoTag": "门店引流",
  "duration": 20,
  "resolution": "1080p",
  "aspectRatio": "9:16",
  "referenceImageStr": "https://example.com/shop1.jpg,https://example.com/shop2.jpg,https://example.com/shop3.jpg",
  "referenceVideoStr": "https://example.com/shop.mp4"
}
```

AI 成片请求示例：

```json
{
  "makeMode": "smart",
  "query": "为这款保温杯做一条好物种草视频，突出 12 小时保温和轻便",
  "videoTag": "好物种草",
  "duration": 15,
  "languageType": "中文简体",
  "referenceImageStr": "https://example.com/cup.png"
}
```

### 先选创意方向（creativeDirection=1）

用户想先看方向再做时用，只支持 smart、aiedit（native 传 1 报错）：

1. 提交时加 `"creativeDirection": 1`，其余参数照常。
2. 轮询查询接口，`data.status=5`（待选方向）时停止轮询，`taskList[0].directions` 为 4 个方向 `{index, title, description}`。这一步不扣算力。
3. 把方向列给用户选，再调 `generateVideo`，只传 `agentGenerateTaskId`（第 1 步的任务 ID）和 `directionIndex`（1–4；0 表示采用第一个），可另传 `query` 作补充要求。其余参数以原任务为准，传了也忽略。
4. 返回同一个任务 ID，接着按上文轮询到出片，这时才扣算力。

```json
{"agentGenerateTaskId": "2030000000000000001", "directionIndex": 2}
```

- 方向 24 小时内有效，过期任务置为失败，需要重新提交
- 每个任务只能选一次；方向还没出完、已选过、序号不在 0–4、只传了其中一个参数、用别人的任务 ID 都直接报错
- `creativeDirection` 只收 0、1，传其他值报「creativeDirection 仅支持 0 / 1」

## 异步任务流程

> **重要**：本接口为异步接口，必须**先调用主接口获取 `agentGenerateTaskId`，然后调用 `videoGen/queryResult` 接口轮询任务结果**，不能省略轮询步骤。

1. 调用主接口（`generateVideo`）提交任务，从响应 `data.agentGenerateTaskId` 获取任务ID
2. 使用 `agentGenerateTaskId` 调用 `videoGen/queryResult` 接口轮询任务结果（视频耗时较长，建议每 10 秒查询一次，整体轮询超时建议 20 分钟）
3. `taskStatus` 为 0 或 1（或 `data.status=1`）时继续轮询
4. 当 `taskStatus=2` 时，表示生成成功，`executeResult` 为视频 URL
5. 当 `taskStatus=3` 时，表示生成失败，`executeResult` 为失败原因，停止轮询

## 本地文件上传

用户提供的是本地文件路径而不是公网直链时，先把文件上传换取直链，再调用本接口。已安装 `file-upload` 技能时以该技能为准；未安装时按下面的说明直接调用上传接口。

- **URL**: `POST https://www.flyelep.cn/prod-api/poster-design/api/v1/file/upload`
- **请求方式**: `multipart/form-data`，文件字段名固定为 `file`，单次只能上传一个文件，多个文件并发调用多次
- **认证方式**: 请求头传 `secretKey`，与本技能使用同一个密钥
- **超时时间**: 图片建议 60-120 秒；视频、音频体积大，建议 300 秒
- **不要手动设置 `Content-Type` 请求头**，让 HTTP 客户端自动生成带 boundary 的值，手写会导致服务端解析失败
- 支持格式：图片 `bmp`、`gif`、`jpg`、`jpeg`、`png`；视频 `mp4`、`mov`、`m4v`、`webm`、`avi`、`mkv`；音频 `mp3`、`wav`、`m4a`、`aac`、`ogg`、`flac`。图片的 `webp` 不支持，需先转成 `png` 或 `jpg`
- **文件名必须带正确后缀**，服务端靠后缀判断格式。`mov`、`webm`、`mkv`、`m4v` 和全部音频格式无法靠 Content-Type 回退，缺后缀会被判为格式不支持
- 图片入桶前会先过内容审核，审核不通过整个请求失败，需换图重试；视频和音频不做审核，直接入库
- 原文件名不会出现在 URL 里，中文名、空格、特殊字符都能直接上传，不需要提前改名
- 上传不消耗算力，但服务端不做去重：同一个文件在一次任务里只上传一次，记下 `fullPath` 复用

成功响应取 `data.fullPath` 作为公网直链，不带签名，**只保证 24 小时内可访问**，拿到后应尽快用于生成任务：

```json
{
  "code": 200,
  "msg": null,
  "data": {
    "relativePath": "oss_ai_agent_h_24/2026-11-05/3f2a9c1b7d84e6f5a012.mp4",
    "fullPath": "https://oss-agent-7346.flyelep.cn/oss_ai_agent_h_24/2026-11-05/3f2a9c1b7d84e6f5a012.mp4",
    "serviceProvider": null
  }
}
```

判断成功只看 `code`，业务失败时 HTTP 状态码仍是 200，`code` 为 500 或 9999，原因在 `msg` 里。

```bash
# Windows/PowerShell（用 curl.exe，PowerShell 里的 curl 是 Invoke-WebRequest 的别名）
curl.exe -X POST "https://www.flyelep.cn/prod-api/poster-design/api/v1/file/upload" -H "secretKey: 你的密钥" --max-time 300 -F "file=@C:/path/to/reference.mp4"

# macOS/Linux
curl -X POST "https://www.flyelep.cn/prod-api/poster-design/api/v1/file/upload" -H "secretKey: 你的密钥" --max-time 300 -F "file=@./reference.mp4"
```

**视频优先直传**（文件不经过服务端，更快，海外自动走加速；支持 `mp4`、`mov`、`webm` 和 `jpg`、`jpeg`、`png`、`gif`、`bmp`，其余格式用上面的普通上传）。已安装 `file-upload` 技能时以它的「直传」一节为准：
1. `POST https://www.flyelep.cn/prod-api/poster-design/api/v1/file/uploadPolicy`，请求头 `secretKey`，JSON `{"fileName":"upload.mp4","contentType":"video/mp4","fileSize":文件字节数}`（`mov` 用 `video/quicktime`，`webm` 用 `video/webm`）。`data.enabled=false` 时改走普通上传；否则取 `host`、`objectKey`、`policy`、`accessKeyId`、`signature`，凭证 10 分钟内有效
2. 向 `host` 提交表单，不带 `secretKey`，`file` 放最后；HTTP 204 为成功，失败改走普通上传：

```bash
curl.exe -s -o NUL -w "%{http_code}" --max-time 300 --form-string "key=第1步的objectKey" --form-string "policy=第1步的policy" --form-string "OSSAccessKeyId=第1步的accessKeyId" --form-string "Signature=第1步的signature" --form-string "Content-Type=video/mp4" -F "file=@C:/path/to/reference.mp4" "第1步的host"
```

3. `POST https://www.flyelep.cn/prod-api/poster-design/api/v1/file/uploadComplete`，请求头 `secretKey`，JSON `{"objectKey":"第1步的objectKey"}`，响应与普通上传相同，取 `data.fullPath`。同一个 `objectKey` 只能登记一次，再次登记会报 `上传文件不存在或已过期`

上传成功的文件还要满足本技能自己的素材限制（参考图片单个不超过 10MB、参考视频单个不超过 50MB 且总时长不超过 15 秒等），详见上面的参数映射规则。

拿到 `code=9999`、`msg` 为 `服务繁忙，请稍后再试` 时，先自查三项：是否漏了 `secretKey` 请求头、表单字段名是否为 `file`、文件是否超出服务端体积上限（超限只会返回这条通用错误，此时应先压缩或裁剪再重试，不要原样重传）。密钥、格式、审核、体积类错误重试无效，只有网络超时、5xx 和存储类异常值得重试。

## 调用示例

> **跨平台调用说明**：
> - 请求头必须包含 `Content-Type: application/json; charset=utf-8` 和 `secretKey`
> - **Windows/PowerShell**：因 GBK 编码问题，必须先将 JSON 写入临时文件 `payload_temp.json`（UTF-8 无 BOM），再用 `curl.exe --% --data-binary @payload_temp.json` 发送请求。使用 Write 工具创建文件，或用 .NET API `[System.IO.File]::WriteAllText("payload_temp.json", $json, [System.Text.UTF8Encoding]::new($false))`。调用后用 `rm payload_temp.json` 清理。
> - **macOS/Linux**：bash/zsh 默认 UTF-8，可直接内联 JSON：`curl -X POST URL -H "Content-Type: application/json; charset=utf-8" -H "secretKey: 你的密钥" --data-binary 'JSON单行内容'`

### 示例 1：提交视频生成任务（基础，带一张参考图）

**前置步骤**：本接口至少需要一项参考素材，先向用户索取产品图路径或 URL。如用户提供本地文件，先按「本地文件上传」章节换取公网直链。

**Windows/PowerShell**：

创建 `payload_temp.json`（两种方式任选其一）：

方式 A（使用 Write 工具）：
```json
{
  "query": "为这款智能手表制作一个展示视频，突出运动监测功能",
  "platformType": "Amazon",
  "languageType": "英文",
  "videoModelType": "pro",
  "aspectRatio": "16:9",
  "needVoice": true,
  "duration": 10,
  "resolution": "720p",
  "videoTag": "主图视频",
  "referenceImageStr": "https://example.com/smart_watch.png"
}
```

方式 B（无 Write 工具，PowerShell 执行）：
```powershell
[System.IO.File]::WriteAllText("payload_temp.json", '{"query":"为这款智能手表制作一个展示视频，突出运动监测功能","platformType":"Amazon","languageType":"英文","videoModelType":"pro","aspectRatio":"16:9","needVoice":true,"duration":10,"resolution":"720p","videoTag":"主图视频","referenceImageStr":"https://example.com/smart_watch.png"}', [System.Text.UTF8Encoding]::new($false))
```

执行请求：
```bash
curl.exe --% -X POST "https://www.flyelep.cn/prod-api/poster-design/api/v1/poster/generateVideo" -H "Content-Type: application/json; charset=utf-8" -H "secretKey: 你的密钥" --max-time 120 --data-binary @payload_temp.json
```

清理临时文件：
```bash
rm payload_temp.json
```

**macOS/Linux**：
```bash
curl -X POST "https://www.flyelep.cn/prod-api/poster-design/api/v1/poster/generateVideo" -H "Content-Type: application/json; charset=utf-8" -H "secretKey: 你的密钥" --max-time 120 --data-binary '{"query":"为这款智能手表制作一个展示视频，突出运动监测功能","platformType":"Amazon","languageType":"英文","videoModelType":"pro","aspectRatio":"16:9","needVoice":true,"duration":10,"resolution":"720p","videoTag":"主图视频","referenceImageStr":"https://example.com/smart_watch.png"}'
```

### 示例 2：查询任务结果

**Windows/PowerShell**：

创建 `payload_temp.json`（两种方式任选其一）：

方式 A（使用 Write 工具）：
```json
{
  "agentGenerateTaskId": "2072923591164715009"
}
```

方式 B（无 Write 工具，PowerShell 执行）：
```powershell
[System.IO.File]::WriteAllText("payload_temp.json", '{"agentGenerateTaskId":"2072923591164715009"}', [System.Text.UTF8Encoding]::new($false))
```

执行请求：
```bash
curl.exe --% -X POST "https://www.flyelep.cn/prod-api/poster-design/api/v1/poster/videoGen/queryResult" -H "Content-Type: application/json; charset=utf-8" -H "secretKey: 你的密钥" --max-time 30 --data-binary @payload_temp.json
```

清理临时文件：
```bash
rm payload_temp.json
```

**macOS/Linux**：
```bash
curl -X POST "https://www.flyelep.cn/prod-api/poster-design/api/v1/poster/videoGen/queryResult" -H "Content-Type: application/json; charset=utf-8" -H "secretKey: 你的密钥" --max-time 30 --data-binary '{"agentGenerateTaskId":"2072923591164715009"}'
```

### 示例 3：带参考图片生成视频

**前置步骤**：向用户索取图片路径或 URL。如用户提供本地文件，先按「本地文件上传」章节换取公网直链。

**Windows/PowerShell**：

创建 `payload_temp.json`（两种方式任选其一）：

方式 A（使用 Write 工具）：
```json
{
  "query": "根据提供的产品图片生成展示视频",
  "platformType": "淘宝",
  "languageType": "中文简体",
  "videoModelType": "pro",
  "aspectRatio": "1:1",
  "needVoice": true,
  "duration": 8,
  "resolution": "1080p",
  "videoTag": "种草视频",
  "referenceImageStr": "https://example.com/product1.png,https://example.com/product2.png"
}
```

方式 B（无 Write 工具，PowerShell 执行）：
```powershell
[System.IO.File]::WriteAllText("payload_temp.json", '{"query":"根据提供的产品图片生成展示视频","platformType":"淘宝","languageType":"中文简体","videoModelType":"pro","aspectRatio":"1:1","needVoice":true,"duration":8,"resolution":"1080p","videoTag":"种草视频","referenceImageStr":"https://example.com/product1.png,https://example.com/product2.png"}', [System.Text.UTF8Encoding]::new($false))
```

执行请求：
```bash
curl.exe --% -X POST "https://www.flyelep.cn/prod-api/poster-design/api/v1/poster/generateVideo" -H "Content-Type: application/json; charset=utf-8" -H "secretKey: 你的密钥" --max-time 120 --data-binary @payload_temp.json
```

清理临时文件：
```bash
rm payload_temp.json
```

**macOS/Linux**：
```bash
curl -X POST "https://www.flyelep.cn/prod-api/poster-design/api/v1/poster/generateVideo" -H "Content-Type: application/json; charset=utf-8" -H "secretKey: 你的密钥" --max-time 120 --data-binary '{"query":"根据提供的产品图片生成展示视频","platformType":"淘宝","languageType":"中文简体","videoModelType":"pro","aspectRatio":"1:1","needVoice":true,"duration":8,"resolution":"1080p","videoTag":"种草视频","referenceImageStr":"https://example.com/product1.png,https://example.com/product2.png"}'
```

### 示例 4：快速模式生成视频（fast模型）

**前置步骤**：向用户索取产品图路径或 URL。如用户提供本地文件，先按「本地文件上传」章节换取公网直链。`fast` 只能选 `480p` 或 `720p`。

**Windows/PowerShell**：

创建 `payload_temp.json`（两种方式任选其一）：

方式 A（使用 Write 工具）：
```json
{
  "query": "制作一个简单的产品展示视频",
  "platformType": "Amazon",
  "languageType": "英文",
  "videoModelType": "fast",
  "aspectRatio": "9:16",
  "needVoice": false,
  "duration": 6,
  "resolution": "480p",
  "videoTag": "主图视频",
  "referenceImageStr": "https://example.com/product.png"
}
```

方式 B（无 Write 工具，PowerShell 执行）：
```powershell
[System.IO.File]::WriteAllText("payload_temp.json", '{"query":"制作一个简单的产品展示视频","platformType":"Amazon","languageType":"英文","videoModelType":"fast","aspectRatio":"9:16","needVoice":false,"duration":6,"resolution":"480p","videoTag":"主图视频","referenceImageStr":"https://example.com/product.png"}', [System.Text.UTF8Encoding]::new($false))
```

执行请求：
```bash
curl.exe --% -X POST "https://www.flyelep.cn/prod-api/poster-design/api/v1/poster/generateVideo" -H "Content-Type: application/json; charset=utf-8" -H "secretKey: 你的密钥" --max-time 120 --data-binary @payload_temp.json
```

清理临时文件：
```bash
rm payload_temp.json
```

**macOS/Linux**：
```bash
curl -X POST "https://www.flyelep.cn/prod-api/poster-design/api/v1/poster/generateVideo" -H "Content-Type: application/json; charset=utf-8" -H "secretKey: 你的密钥" --max-time 120 --data-binary '{"query":"制作一个简单的产品展示视频","platformType":"Amazon","languageType":"英文","videoModelType":"fast","aspectRatio":"9:16","needVoice":false,"duration":6,"resolution":"480p","videoTag":"主图视频","referenceImageStr":"https://example.com/product.png"}'
```

### 示例 5：使用首帧和尾帧图片

**前置步骤**：向用户索取图片路径或 URL。如用户提供本地文件，先按「本地文件上传」章节换取公网直链。

**Windows/PowerShell**：

创建 `payload_temp.json`（两种方式任选其一）：

方式 A（使用 Write 工具）：
```json
{
  "query": "制作一个产品宣传视频",
  "platformType": "京东",
  "languageType": "中文简体",
  "videoModelType": "pro",
  "aspectRatio": "16:9",
  "needVoice": true,
  "duration": 12,
  "resolution": "4K",
  "videoTag": "品牌宣传",
  "firstFrame": "https://example.com/first_frame.png",
  "lastFrame": "https://example.com/last_frame.png"
}
```

方式 B（无 Write 工具，PowerShell 执行）：
```powershell
[System.IO.File]::WriteAllText("payload_temp.json", '{"query":"制作一个产品宣传视频","platformType":"京东","languageType":"中文简体","videoModelType":"pro","aspectRatio":"16:9","needVoice":true,"duration":12,"resolution":"4K","videoTag":"品牌宣传","firstFrame":"https://example.com/first_frame.png","lastFrame":"https://example.com/last_frame.png"}', [System.Text.UTF8Encoding]::new($false))
```

执行请求：
```bash
curl.exe --% -X POST "https://www.flyelep.cn/prod-api/poster-design/api/v1/poster/generateVideo" -H "Content-Type: application/json; charset=utf-8" -H "secretKey: 你的密钥" --max-time 120 --data-binary @payload_temp.json
```

清理临时文件：
```bash
rm payload_temp.json
```

**macOS/Linux**：
```bash
curl -X POST "https://www.flyelep.cn/prod-api/poster-design/api/v1/poster/generateVideo" -H "Content-Type: application/json; charset=utf-8" -H "secretKey: 你的密钥" --max-time 120 --data-binary '{"query":"制作一个产品宣传视频","platformType":"京东","languageType":"中文简体","videoModelType":"pro","aspectRatio":"16:9","needVoice":true,"duration":12,"resolution":"4K","videoTag":"品牌宣传","firstFrame":"https://example.com/first_frame.png","lastFrame":"https://example.com/last_frame.png"}'
```

## 常见错误及解决方案

| 错误 | 原因与解决 |
|------|-----------|
| HTTP 401 / `code` 非 200 | `secretKey` 无效、缺失或已过期，确认请求头是否正确传入 |
| HTTP 405 Not Allowed | 请求方法错误，必须使用 `POST` |
| query 超过1000字符 | 缩短需求描述内容 |
| `视频时长 duration 不能为空` / `最少为 4 秒` / `最多为 30 秒` | 视频时长必传，且需在 4-30 秒之间 |
| `分辨率 resolution 不能为空` / `仅支持 480p / 720p / 1080p / 4K` | 分辨率必传，只能是 `480p`、`720p`、`1080p`、`4K`（不支持 `2K`） |
| `videoModelType=fast 时 resolution 仅支持 480p / 720p`（ultra 同理） | `fast`、`ultra` 改用 `480p` 或 `720p`，需要 1080p/4K 时改用 `pro` |
| `请上传参考素材，referenceImageStr / referenceVideoStr / firstFrame / lastFrame 任传一个即可` | 不支持纯文生视频，至少补一项参考图、参考视频或首尾帧 |
| `videoModelType 仅支持 pro / fast / ultra` | 模型档位写错，改用 `pro`、`fast` 或 `ultra` |
| referenceImageStr 图片数量超限 | 最多6张图片，且图片+视频+音频总数不超过6个 |
| referenceVideoStr 视频数量/大小超限 | 最多3条视频，单个不超过50MB，总时长不超过15秒 |
| referenceVideoStr 包含人像 | 禁止人像视频，请更换参考视频 |
| referenceAudioStr 音频数量/大小超限 | 最多3条音频，单个不超过50MB，总时长不超过15秒 |
| firstFrame/lastFrame 与参考素材同时使用 | 首帧/尾帧不能与图片、视频、音频一起使用 |
| 服务繁忙（9999错误码） | 稍后重试 |
| taskStatus=3 生成失败 | 失败原因在 `executeResult` 里；检查提示词质量和素材，尝试简化描述或更换素材 |
| 视频生成超时 | 视频生成耗时较长，增大超时时间并继续轮询 |
| 查询一直不出结果 | 确认查询的是 `videoGen/queryResult` 而不是图片类 `queryTaskResult`，`agentGenerateTaskId` 按字符串原样传入 |

## 素材使用规则

### 参考素材（referenceImageStr / referenceVideoStr / referenceAudioStr）
- 参考图片、参考视频、首帧、尾帧至少传一项（只传参考音频不够）
- 三种素材总数不能超过6个
- 参考图片：最多6张，单个不超过10MB
- 参考视频：最多3条，单个不超过50MB，总时长不超过15秒，禁止人像
- 参考音频：最多3条，单个不超过50MB，总时长不超过15秒

### 首帧/尾帧图片（firstFrame / lastFrame）
- firstFrame：视频首帧图片，只能上传1张
- lastFrame：视频尾帧图片，只能上传1张
- **重要**：首帧/尾帧图片不能与参考素材（图片、视频、音频）同时使用

### 素材选择建议
- 需要产品参考时，使用 referenceImageStr 提供产品图片
- 需要风格参考时，使用 referenceVideoStr 提供参考视频（禁止人像）
- 需要背景音乐时，使用 referenceAudioStr 提供音频素材
- 需要指定视频开头/结尾画面时，使用 firstFrame 和 lastFrame

## 执行流程

1. **向用户询问 `secretKey`**（API 密钥必须由用户提供，agent 不可自行填写）
2. 收集用户的视频生成需求并写入 `query`
3. 确定目标平台 `platformType` 和语言 `languageType`
4. 选择视频模型 `videoModelType`：pro（Flyelep Dance 2.0，默认）、fast（Flyelep Dance 2.0 Fast）或 ultra（Flyelep Dance 2.5）
5. 设置视频参数：分辨率（必传，fast/ultra 仅 480p/720p）、比例、时长（必传，4-30 秒）、配音、业务标签等
6. 添加参考素材或首帧/尾帧图片，至少一项（本地文件先按「本地文件上传」章节换取公网直链）
7. 在请求头中传入 `secretKey`
8. 调用创建任务接口提交任务，从响应中读取 `data.agentGenerateTaskId`
9. 每 10 秒左右轮询 `videoGen/queryResult`，`taskStatus=2` 时获取视频 URL，`taskStatus=3` 时停止并告知失败原因
10. 将结果视频展示给用户

**提示词处理：**
生成视频时，query 应指导AI：
- 明确描述视频的主题和内容
- 指定产品的关键特性和卖点
- 说明视频的风格和氛围
- 提及需要的视觉元素和效果

**示例query：**
- "为这款智能手表制作一个展示视频，突出运动监测功能"
- "制作一个产品宣传片，展示咖啡机的使用方法和特点"
- "生成一个创意视频，展示智能音箱的语音交互功能"
- "创建一个品牌宣传视频，强调产品的科技感和时尚感"
