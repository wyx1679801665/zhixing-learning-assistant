# 1.2.0 AI 服务快速配置接口

服务端实现见 backend/app/api/quick_ai.py。前缀 `/api/v1/admin/ai`。所有新增路由都复用本机管理员守卫，要求同源 Cookie 登录。不要把密钥放进 URL、查询参数、代理日志或前端持久化存储。示例不含有效凭据。

## GET /quick

返回原 GET /admin/ai 的 keys、models、usage、mode、limits、running、bundled、local 等字段，新增字段如下。

|字段|含义|
|---|---|
|active|无激活模型时为 null，否则含 model、provider、standard、ready、allowed。standard 表示采用标准地址和变量，ready 是凭据可读，allowed 为原质量策略判定，均不保证网络可达。|
|backups|已通过当前教学质量复核的本地候选 id 与 model，不含仅带风险启用的未达标配置。|
|near|个人配额已达 80% 的角色集合，不含用户身份。全校阈值由前端据 usage 计算。|
|paused、resume、held|紧急暂停、下一次尝试主服务、保持备用状态。|
|fallback、incident|备用配置 ID 与最近触发的错误分类。没有事件时为空字符串。|

## POST /quick

JSON 请求。provider 取 dashscope、deepseek、openai 或 ollama。model 必填，1–100 位，首位字母或数字。timeout_seconds 范围 3–60，默认 60。云端要求 confirmed 为布尔 true，若尚无本机凭据需同时传 key。已有密钥留空复用，轮换使用原高级测试接口。快速流程不接受自定义服务地址，成功后自动保存新密钥。full 默认 false，显式 true 才授权额外 60 场景质量评估。

```json
{"provider":"ollama","model":"qwen3:0.6b","timeout_seconds":60,"full":false}
```

```json
{"provider":"dashscope","model":"qwen-plus","confirmed":true,"full":false}
```

第二例仅供已配置凭据的管理员确认计费后使用。成功包含 id、elapsed_ms（短测试耗时）及 state，并非 HTTP 200 就已启用。

- active 表示已复核并执行原启用接口。
- review 表示已登记待评估或复核。未通过完整判据时不会自动批准。
- evaluating 另返回 job。使用 GET /api/v1/admin/model-configs/{id}/quality-runs/{job} 查询 completed_cases、status。任务可能中断、失败或完成。完成后仍要看通过数和复核结果。

连接与质量任务可能分步写入，失败后先检查已登记配置和评估记录，避免重复计费。通过原 POST /api/v1/admin/model-configs/{id}/quality-reports/{report_id}/review 提交 approved、comment、reviewed_case_ids。快速向导获得批准后再发 POST /api/v1/admin/model-configs/{id}/activate，空对象，不发风险放行参数。若启用失败，复核结果仍保留。

## PUT /quick/safety

```json
{"paused":true,"fallback":"","resume":true}
```

完整替换安全设置。paused 必填，fallback 为空时关闭备用，否则必须是已复核本机模型 ID。resume 默认为 true。保存时清除 held 和 incident，返回 ok=true。暂停阻止新增受统一计数管理的云端请求，不会中止已经发送的调用。更新次数策略沿用 PUT /policy，传 mode、tutor 及 limits 中的 student、teacher、global，范围 0–1000000，0 不限。

## 失败处理与兼容

401 重新登录，403 检查本机、来源、角色，409 检查暂停、已有密钥、并发配置和复核资格，422 检查确认项、短测试与格式，429 检查今日限额，503 检查模型、权限、额度、网络或本机加密环境。未新增密钥读取明文接口。部署相关接口继续见下文。

# 部署接口说明

沿用同源 Cookie 会话。除首次向导外，路径以下列前缀为准 `/api/v1/admin/deployment`。只允许服务器本机已登录管理员，从页面所在地址调用。拒绝转发头，跨来源请求受原有中间件约束。不要把管理接口代理到外网。JSON 使用 UTF-8，上传采用 multipart/form-data，字段名 file。下载使用浏览器保存响应。

|方法与后缀|输入|成功响应与行为|
|---|---|---|
|GET 空路径|无|samples、courses、models、job、data、folder、modelFolder、backups、pending、schedule、schema、space（字节）、urls、port、managed、bundled|
|GET /diagnostics|online 默认 false|checks 为各项布尔值，另有 gpu、python、service。含外网检查只探测可达性，不使用云端密钥生成答案|
|POST /samples|{"ids":["ds","rag"]}，允许一至两个|created 为本次创建标题列表。同名跳过。立即发布并允许引用|
|POST /foundations|无|复用基础包导入结果，可重复执行|
|GET /courses/{oid}|校级课程 ID|course.json，format 为 zhixing-course-1，course 为可迁移大纲|
|POST /courses|JSON 文件，最多 2,000,000 字节|title，创建草稿。同名冲突需先更名|
|POST /models/{name}/download|embeddings 或 whisper-tiny|started=true。轮询 GET 概览的 job.state、name、percent。失败可重新发起|
|GET /models/{name}/export|同上|application/zip，先完整校验|
|POST /models/{name}/import|ZIP，最多 150 MiB|id、label、size、ready、exists。同步处理，文件名、长度、摘要须匹配|
|DELETE /models/{name}|同上|removed=true。只处理清单内文件|
|PUT /schedule|{"enabled":true,"hour":2,"keep":7}|返回保存值。hour 为本机时间 0–23，keep 为 1–90|
|POST /backups|无|id 为备份目录名，仅使用列表返回值|
|POST /backups/{id}/verify|无|verified=true。校验并试恢复到临时目录|
|POST /backups/{id}/restore|无|verified=true、restart=true。写入待切换标记，退出服务重启后生效|
|DELETE /pending|无|cancelled=true。仅取消尚未执行的切换|

## 首次启动

原 `POST /api/v1/desktop-setup/content?foundation=true&samples=false` 新增两个布尔开关，缺省保持原初始化选择。仅供本机启动向导使用，沿用 X-Desktop-Setup 临时令牌。先完成管理员创建。常规管理用已登录接口。

## 错误与重试

未登录或会话失效先重新登录。403 检查角色、访问地址和来源，404 检查课程 ID，409 检查同名、版本、模型任务锁与可用空间，413 减小文件，422 检查参数、清单或文件完整性。网络中断后先刷新概览再决定是否重试。备份、恢复和模型文件操作应由一位管理员串行执行。概览 ready 仅表示文件大小等基础检查通过，深度检查使用 diagnostics。原账号、课程、AI 评估与学习 API 不变。
