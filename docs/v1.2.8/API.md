# 1.2.8 接口差异与联调方法

统一前缀 /api/v1。使用原有登录会话、同源前端 api 函数和请求标识。/admin/ai/quick 下所有路径要求服务器本机管理员。转发来源和非管理员返回 403。示例中 ID 使用实际响应字段。不要在请求日志中记录 key、浏览器 Cookie、初始化片段或授权头。

## 配置与试用

|方法与路径|请求|成功结果|
|---|---|---|
|GET /admin/ai/quick|无|原 active 增加 id。installed 表示内置启动文件和默认清单存在。models 为实际服务列表，null 表示未连接。candidates 是可试用的标准配置，含 id、model、provider、current、reviewed。keys 只给来源状态。|
|POST /admin/ai/quick|原有 provider、model、key、timeout_seconds、confirmed、full；新增 replace_key，默认 false|保留 id、state、elapsed_ms 等。新增 total_ms 与 usage，详见下文。|
|POST /admin/ai/quick/preview|id、scene、confirmed|返回 prompt、text、answer、expected、matched、total_ms、usage。scene 可选 answer 队列、quiz 乘法、plan 时间分配。只使用固定问题。|
|POST /admin/ai/quick/{ident}/disable|空对象|返回 ok=true，当前主配置由 active 改为 approved。不同 ID 或已停用返回 409。保留密钥、报告和进程。|
|PUT /admin/ai/quick/safety|paused、fallback、resume|沿用紧急暂停及本地答疑备用策略，与停用主模型分开。|

本地测试请求

~~~json
{"provider":"ollama","model":"qwen3:0.6b","timeout_seconds":60,"confirmed":false,"full":false}
~~~

本地队列答疑示例

~~~json
{"id":"替换为实际配置编号","scene":"answer","confirmed":false}
~~~

- state=review 表示允许管理员试用，未开放教学。state=active 表示已有复核被复用并启用。旧客户端仍可显式传 full=true 进入原评估任务；新版快速向导只传 false。
- elapsed_ms 为原基础检查耗时。total_ms 为本次后端总耗时，含等待和复测。usage.requests 为本次记账次数，tokens 为返回用量之和，complete=false 表示部分用量不完整。无单价时不推算费用。总用量卡按本地日汇总云端请求，成功与失败均可能占用额度。
- 已有密钥传空字符串复用。手动换密钥须明确提交 replace_key=true，先检查后加密保存。同服务商共享密钥，替换后应检查受影响配置。云端快速检查及试用均需 confirmed=true。试用调用不做格式重试。快速配置可能包含基础检查、格式检测和重试。
- matched 只验证返回有讲解且答案符合示例参考值。队列示例允许英文小写、空格和中文逗号，其他等价表述可能需要人工判断。原始模型返回不可直接作为可执行代码或可信教学内容。
- 409 表示忙、配置已变化、云端暂停、缺少确认或本地模型缺失等。422 表示输入不合规或模型未通过检测。503 表示服务未就绪、模型格式或上游错误。请按 message 或 detail 展示，勿反射请求正文。

## 正式复核与授权

POST /admin/model-configs/{id}/quality-v5-pilot 继续要求管理员。现接受 active 和 approved。topic=functions、scenario=low_budget、material_version=v1 可验证前置阻断。正常场景使用所选配置。结果位于 report.outcome，HTTP 200 也可能表示试评被拦截。model_called、release_status 和 error_code 需一并检查。不会产生正式报告。

原 quality-runs、quality-reports、review、activate 路径与权限保持兼容。未通过正式报告的普通激活仍返回 409。高级试评的内容复核不能替代正式检查。完整检查和单场景试评分别确认费用。

GET /desktop-setup 的同标签页授权恢复使用 sessionStorage，仅在当前源生效。GET、POST /desktop-setup 与 POST /desktop-setup/content 的 API 授权方式未变。初始化完成关闭标签页，不分享含授权片段的启动链接。


## 教学资料准备接口

下表路径相对于 /api/v1/admin/onboarding。所有操作均要求本机管理员。使用既有登录会话和同源请求保护。前端封装见 SetupGuide.tsx，任务持久记录使用 audit_logs，沿用现有备份与导入服务。

|方法|路径|参数与返回|
|---|---|---|
|GET|/status|无参数。返回下述资源统计、welcome 与最近 job，未执行时 job 为空|
|POST|/preview|无正文。重算相同清单，取最新 fingerprint，不创建备份或发布资源|
|POST|/start|提交下方计划。立即返回任务本身，后台分步执行，响应成功只表示接收|
|GET|/progress?id=任务编号|返回含 job 的对象。省略 id 读取最近任务，指定不存在的任务返回 404|
|POST|/retry|同 start，增加 previous 指向最近失败、部分完成或中断任务。范围和批次保持一致，重新预览并更换 request_id|
|POST|/skip|关闭当前管理员的首次引导，返回 skipped 为 true，不终止已开始的任务|

~~~json
{
  "scope": "all",
  "batch": "",
  "fingerprint": "替换为本次预览返回值",
  "confirm": true,
  "request_id": "setup-example-0001"
}
~~~

- scope 可用 all、questions、courses、catalog。batch 留空表示全部，B01 至 B06 只限制题目。目录按缺口准备，可能公开导读，确认前向管理员说明。
- request_id 长度 8 至 80，仅英文字母、数字、下划线、连字符。同一管理员同计划重发返回原任务。编号冲突、并发准备、无效续办或清单变化返回 409，请重新预览。未确认、格式不符或续办缺少编号返回 422。
- total、catalog、new、drafts、published、archived、conflicts 分别表示课程总量、目录已齐、新建候选、草稿、已发布、归档及冲突标题。lessons、guides、videos、pending、linked、paused 为课时、讲义、视频链接、待确认项、导读关联及暂停项统计。questions、ready、waiting、issues、existing、stages 为题量、可导入、待关联、异常、已有和审核状态分布。
- job.id 用于轮询。done/total 是步骤进度。step 显示当前步骤，added、created 是本次新增题目与课程数量，operations 用于追踪题目导入批次。state 可为 running、done、partial、failed、interrupted。结束后重读 status 核实实际库存。
- GET /api/v1/practice-pack/preview 将缺少关联的 waiting 与 invalid 分开。GET /api/v1/practice-pack 返回 groups 课程分组计数，受既有可见范围和筛选条件限制。导入、审核和撤销权限沿用原接口。
