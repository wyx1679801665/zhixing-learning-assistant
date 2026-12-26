# 部署与服务管理接口

## 鉴权和边界

新增接口前缀为 /api/v1/admin/ai，沿用 zhixing_session、当前用户、改密限制和同源检查。要求管理员从服务器本机登录。默认拒绝非回环客户端、转发头及其他来源。未登录返回 401，角色、客户端或来源不符合返回 403。请直接使用 127.0.0.1，勿把本机管理端反向代理到公网。示例均省略 Cookie，不含实际密钥。

|方法|相对路径|输入|输出|
|---|---|---|---|
|GET|根路径|无|keys 密钥来源、bundled 组件存在、running 本进程管理状态、models 已安装模型名数组或 null、local 候选配置、mode、tutor、limits、usage、pull、search|
|POST|/probe|provider、model、可选 key、save、price|json_ok、exercise_ok、elapsed_ms、saved|
|DELETE|/keys/{provider}|dashscope、deepseek、openai 或 tavily|removed。只删除本机保存值|
|POST|/local/start 或 /local/stop|无|running。只管理本服务启动的固定目录组件|
|POST|/pull?model=qwen3%3A4b|白名单模型名|started。随后轮询根路径 pull 字段，约每 3 秒一次|
|PUT|/policy|mode、tutor、limits|ok|
|PUT|/search/{provider}|dashscope 或 tavily，JSON 对象，可带 Tavily 的 key|provider。没有 key 时只切换搜索配置|

## 请求示例

**连接与出题试验**。会请求真实模型，不会自动启用。未填写 key 时读取已保存的加密值或环境变量。save=true 需同时传入新密钥，仅建议在本机管理界面提交。不要将密钥写入 URL、命令历史或测试脚本。price 是 0 至 1000000 的综合单价，省略时不修改已有单价。Ollama 不接受密钥。instruction 检查不通过时保留原有密钥。

~~~json
{"provider":"ollama","model":"qwen3:0.6b","save":false}
~~~

~~~json
{"provider":"dashscope","model":"qwen-plus","save":false}
~~~

**运行策略**。mode 允许 active、local、mixed。mixed 需要 tutor 为已通过既有启用条件的本地配置 ID。三项限额必须同时提供，范围 0 至 1000000。

~~~json
{"mode":"active","tutor":"","limits":{"student":30,"teacher":100,"global":500}}
~~~

**用量**。数组按服务商和模型聚合，requests 包含未完成和失败请求，failures 是失败数，tokens 为已知 Token 合计，cost 可能为 null，priced 是可估算请求数。限额预约在独立 SQLite 事务中使用 BEGIN IMMEDIATE 进行，计数以单实例、单业务数据目录为范围。

**下载**。固定使用本机 Ollama 的 /api/pull。支持 qwen3:0.6b、qwen3:4b、qwen3:8b、qwen2.5:7b。状态为 idle、running、done、failed。下载状态为内存数据，服务重启后以实际已安装清单为准。

## 已有模型接口

保留 /api/v1/admin/model-configs 的 GET、POST 及其 /{id}/evaluate、/{id}/activate 等原路径。登记本机模型时 Base URL 必须完全等于 http://127.0.0.1:11434，后端固定使用本地标识，检查 /api/tags 和 /api/show，再通过 /api/chat 发送非流式 JSON 请求，不发送云端授权头。拒绝任意内网地址及远端模型标识。云端保留原 HTTPS 主机白名单和原有服务商差异处理。

~~~json
{"model":"qwen3:0.6b","endpoint":"http://127.0.0.1:11434","timeout_seconds":60,"temperature":0.2,"max_tokens":2048}
~~~

模型登记仅创建配置。真实能力试验验证结构化连通，质量评估、复核、启用及原有风险例外沿用旧流程。管理员确认开销后再运行真实云端质量集。联网搜索仍通过 /api/v1/admin/search/status 和 /api/v1/admin/search/evaluate 单独检查。

## 错误与资料处理

- 409 表示状态冲突，例如已有下载、已占用端口、缺少合格模型、仅本地策略阻止云端。422 表示输入不合法或试验指令未满足。429 表示知行本地每日限额。503 涵盖本机服务离线、模型认证、服务商配额与连接故障，结合 code、message、request_id 排查。
- 密钥值只以 Windows 当前用户 DPAPI 密文存入数据目录 ai-runtime.sqlite。普通业务备份与当前升级备份均不主动携带该文件。限制访问整个数据目录，密文不能防御已取得同一用户权限的恶意进程。删除数据库中的记录不等于安全擦除或服务商撤销。
- 审计记录密钥操作、服务商、模式与本地组件操作，不返回明文密钥。调用记录保存日期、账号 ID、身份、模型、用量和结果状态，不保存提示词。原有答疑与学习业务仍按其自身规则持久化。自定义旧配置仍可使用既有环境变量。
- 外部 Ollama 由部署方管理，务必核实其本机监听、模型来源与云功能设置。内置服务只监听回环地址。参考 [Ollama API](https://docs.ollama.com/api/chat) 和 [Microsoft CryptProtectData](https://learn.microsoft.com/en-us/windows/win32/api/dpapi/nf-dpapi-cryptprotectdata)。
