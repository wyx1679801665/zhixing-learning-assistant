# 1.2.3 接口说明

沿用 /api/v1 前缀、登录 Cookie、原鉴权与错误格式。写入使用 JSON；批量操作在单个事务内完成。普通学生不可调用题包管理端点。没有自动审核、自动发题或云端费用。

|方法与相对路径|调用人|参数与结果|
|---|---|---|
|GET /practice-pack/preview|管理员|可选 batch=B01 到 B06，空为全部。counts 按题型统计原始量，ready 为可新增数，skipped 为已存在数，errors 含 id、reason。|
|POST /practice-pack/import|管理员|传 batch 与 confirm=true。按固定本地文件重新校验，忽略已存在和异常条目。有新增时返回 operation 与预检字段，ready 即写入数。|
|GET /practice-pack|管理员、课程审核教师|batch、kind（单选题/填空题/主观题）、status、search、page。支持题号、课程名称和编号、知识点名称、题干搜索。返回 total、items、operations，每页 10，页码从 1 开始。仅管理员看到各操作可撤回数量。|
|POST /practice-pack/review|管理员或课程审核教师，发布限管理员|items 为 id 和 revision 列表，最多 20 条。action 为 edit、approve、reject 或 publish。非编辑动作必须 confirmed=true 且 comment 非空，最多 500 字。返回 count。|
|POST /practice-pack/rollback/{operation}|管理员|传 confirm=true。仅删除匹配操作中 revision=1 且为 draft 的记录。返回 removed，重复撤回为 0。|
|POST /admin/deployment/practice-catalog?confirm=true|本机管理员|调用既有公开课目录与中文导读导入，返回 courses、skills、created_sources、skipped_sources 等。需明确同意向全校发布导读。|
|POST /admin/deployment/foundations|本机管理员|旧接口，准备 Python 基础课。|
|GET /question-bank/pickable?skill=编号|教师、管理员|保持最多 200 条，改为先筛知识点再限制返回数量。|

审核请求示例（仅限已实际核验的草稿）

~~~json
{"items":[{"id":"ZX-B01-0001","revision":1}],"action":"approve","confirmed":true,"comment":"已核对来源许可及 FCFS 等待时间计算"}
~~~

编辑单题时 action=edit，需提交 prompt、answer、explanation 和单选 options，可附 skill_id 改绑同课程知识点。单选为四项，答案 A 至 D，填空为一个可接受答案（最多 200 字），主观题需参考答案与评分提示。编辑退回 draft。审核后为 approved，退回为 rejected，发布后为 published。每次操作 revision 增一，发布须重新读取版本。无权限 403、记录不存在 404、并发变更/状态冲突/文件校验失败 409、输入或知识点错误 422。队列记录最后意见，操作另记 audit。已发布状态表示已转入原题库，后续停用请以原库版本状态为准。

## 下游

- 单选答案转为从零起的下标，填空存为可接受答案列表；仅 practice。写入 learning_questions、learning_question_versions 并使用 check_question、人工核验事件。POST /learning/assessments、GET /learning/assessments/{id}、POST /learning/assessments/{id}/submit 沿用原有结构和答案隐藏。交卷后 POST /learning/courses/{id}/tutor 需提供 assessment_item_id、skill_id、question 和 Idempotency-Key。GET /learning/courses/{id}/planning-readiness 反映可用练习题量。
- 主观题复用 bank_versions、bank_reviews 以及已有任务快照、评分版本和教师批改接口。POST /teacher/tasks/{id}/open-rubric-drafts，POST /admin/open-rubrics/{id}/reviews，POST /teacher/tasks/{id}/open-rubric-binding，POST /teacher/tasks/{id}/publish。学生提交后 POST /teacher/submissions/{id}/open-rubric-review 逐维度评分，GET /submissions/{id}/open-rubric-feedback 获取反馈。
- 沿用 question_source_packs、question_review_candidates。独立 pack_id 为 zx-practice-3000。旧 /admin/question-candidates 排除此包，避免把 3000 题一次性发送给旧界面。无数据库迁移。
