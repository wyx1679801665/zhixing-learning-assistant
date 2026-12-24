# 课时学习助手接口与数据约定

2026-12-24 · [合并手册](README.md) · [核心接口 OpenAPI](openapi.json) · [测试记录](TESTS.md)

仅新增下方一个 GET。其他操作由已有接口执行。请求统一使用 /api/v1 前缀、登录 Cookie zhixing_session 和同源校验，前端 api() 自动补前缀和 POST 的 Idempotency-Key。接口清单从实际 FastAPI 导出，含核心调用请求模型，动态响应见本文。原接口中的课程 ID 均为基础课程 ID，不接受开课 ID 替代。

## 1. 读取本人课时学习状态

`GET /api/v1/course-offerings/{oid}/lessons/{lid}/study-guide`

oid 取开课详情 id，lid 取 chapters[].lessons[].id。不传 student_id。只允许已加入或自动随班加入的学生访问已发布开课，先复用 lesson_access 核对权限和课时归属，再在同一事务查询。无请求体，不创建试卷、目标、计划或成绩，不请求模型。

示例响应中的 ID 均为示意值。

```json
{
  "course_id":"catalog-python","lesson_id":"lesson-2","project_mode":false,
  "skills":[{
    "id":"variable","name":"变量","local":true,"cloud":false,"pending":false,
    "latest":{"skill_id":"variable","correct_count":1,"total_count":2,"probability":0.56,
      "phase":"diagnostic","submitted_at":"2026-12-23T12:00:00+00:00","assessment_id":"exam-1"}
  }],
  "history":[{"id":"exam-1","phase":"diagnostic","status":"submitted","valid":true,
    "created_at":"2026-12-23T11:58:00+00:00","score":50,"skill_ids":["variable"]}],
  "suggestions":[{"lesson_id":"lesson-2","title":"认识变量","chapter":"基础语法",
    "required":true,"action":"review","weak":["变量"]}],
  "goals":[{"id":"goal-1","title":"补强变量","status":"active","due_date":"2027-01-15",
    "weekly_minutes":180,"assessment_id":"exam-1","skill_ids":["variable"],"auto_enabled":false}]
}
```

| 字段 | 规则 |
| --- | --- |
| course_id | 独立开课为 null。没有有效知识点时 skills 为空，仍返回课时建议 |
| project_mode | project_rubric 课程仅开放辅助练习，不从初测生成课程目标 |
| skills | 课时与基础课当前有效知识点的交集，按编排顺序去重。latest 为同一基础课、同一学生、同一知识点最新已交卷评价，无记录为 null。probability 来自原评价模型，非当前试卷分数 |
| pending | 任意未交卷试卷覆盖此知识点即为 true，包含跨课时试卷。相关答疑由原服务再次检查 |
| local、cloud | 是否存在已发布、当前版本、解析与索引就绪的关联校级正文。cloud 还要求允许发送到模型。这里只反映资料资格，实际调用还检查模型状态和用户同意 |
| history | 同一基础课程、同一学生、试题知识点完全属于本节的试卷，按创建时间倒序。未交卷 score 为 null。valid 为题目版本是否仍全部已发布。跨课时试卷通过知识库恢复，不在这里展开题目 |
| suggestions | 整门开课的行动建议。review 最近有错题，study 未完成的必学课时，verify 已完成但仍有未测知识点。依次排序，同类必学在前，再按章节课时顺序。weak 为最近一次未全部答对的知识点名称 |
| goals | 本人的课程初测目标，含现有直接关联与旧映射关联。仅列与本课时知识点相交的目标，skill_ids 为交集。保留归档状态用于识别已有绑定，前端仅管理未归档目标 |

同一基础课下多次开课复用个人试卷和知识评价。课时完成、播放位置和班级名单仍按不同开课隔离。不会向教师返回学生个人试卷或答疑内容。未加入者无法用此接口查看内容，原知识库独立权限不变。

## 2. 课时测验

以下表格省略 /api/v1。cid 表示基础课程，aid 表示试卷，qid 表示当前试卷中的题项 ID。

| 方法与路径 | 输入及用途 | 成功响应 |
| --- | --- | --- |
| GET /learning/courses/{cid}/assessment-readiness | phase=practice、diagnostic 或 retest。kind=all 或 choice。取与本节知识点交集 | 200，skills[].id、name、available_count，project_mode |
| POST /learning/assessments | 见下方。最多 30 个不同知识点，每点 1–5 题。初测页面采用 choice，练习与重测采用 all | 201，id |
| GET /learning/assessments/{aid} | 仅本人。首次打开、恢复或交卷后读取 | 200，status、questions、draft_answers，已提交时增加 evaluation、skill_evaluations 和题解 |
| PUT /learning/assessments/{aid}/draft | answers 可只含部分题目，整份暂存覆盖 | 200，ok |
| POST /learning/assessments/{aid}/submit | answers 必须覆盖全部题项。选项从 0 开始，填空不超过 200 字符 | 200，ok。同答案再次提交复用结果，不同答案返回 409 |

```json
{"course_id":"catalog-python","skill_ids":["variable"],"phase":"practice","per_skill":2,"kind":"all"}
```

```json
{"answers":{"item-choice":0,"item-fill":"x"}}
```

组卷使用原题库发布与质量规则，重测和关联目标继续执行原有排除已见题机制。前端对没有可用题或待交卷的知识点禁选。原试卷 API 属于基础课程，保留知识库原有组卷范围，课时过滤属于学习入口，不改变原 API 的业务权限。停用试题导致未交卷无法提交时需联系管理员，当前没有新增强制退卷接口。

## 3. 答疑与已交卷题目讲解

`POST /api/v1/learning/courses/{cid}/tutor`，成功 201。Idempotency-Key 必填且不超过 100 字符。同一键重复请求返回 409，应查看历史。普通问题将 assessment_item_id 设为 null，题目讲解传已交卷的题项 ID。

```json
{"skill_id":"variable","question":"为什么右侧表达式会先求值？","mode":"local","level":2,"cloud_consent":false,"assessment_item_id":"item-choice"}
```

- local 只展示正式正文引导，不调用模型。cloud 要求 cloud_consent=true、已授权正文、已激活模型、质量准入及服务端密钥。level 取 1、2、3。
- 返回 explanation、hints、citations、sources、model_called 等。原服务对题目归属、交卷状态、来源权限和返回引用进行校验。新功能没有把视频、班级附件或播放记录自动发送到外部模型。
- GET /learning/courses/{cid}/tutor/history 返回该用户在该基础课最近 20 条记录，范围可能包括其他课时。原服务按当前权限和测验状态裁剪结果。

## 4. 个人目标、路径与自动重规划

POST /learning/courses/{cid}/goals 只接受本人的已提交初测。首次创建返回 201 与 id、diagnosis_id，重复使用相同试卷返回已有 id 和 already_created，不再自动发起首次规划。日期须在学生所在时区的今天至 730 天内，每周 1–10080 分钟。示例日期实际联调时需替换。

```json
{"assessment_id":"exam-1","title":"变量与赋值","due_date":"2027-01-15","weekly_minutes":180}
```

| 方法与路径 | 作用 |
| --- | --- |
| GET /goals/{gid}/learning-plans | 获取 diagnosed、auto、runs、paths。用于选择首次规划或重规划并显示候选 |
| POST /goals/{gid}/planning-runs?engine=local | 无生效路径且已诊断时申请首次路径。202 返回 run_id、status |
| POST /goals/{gid}/replan-previews?engine=local | 已有生效路径时请求候选。202 仅表示已受理，执行可能失败或无待学内容 |
| GET /runs/{rid}、GET /paths/{pid} | 运行结果与路径详情。组件主要通过 learning-plans 刷新运行状态 |
| POST /paths/{pid}/accept、POST /paths/{pid}/reject | 学生确认保存或拒绝候选。保留原服务的过期、资料、预算和版本检查 |
| PUT /goals/{gid}/replan-settings | 复用自动重规划开关，示例 `{"enabled":true,"engine":"local"}`。原规划组件也可明确选择 cloud |

新建目标后默认请求本地首次候选。未开自动时，交卷可选择一个关联目标额外请求本地候选。启用自动后由既有工作线程检查，不自动提交路径确认。对已启用自动重规划的目标，原预算和学习时长触发条件保持原样。新增测验证据分支要求以下条件同时成立。

1. 目标源于 course-assessment 初测，学生与目标有效，已有 active 路径。
2. 同一基础课存在学生目前参与的已发布开课，有课时绑定相关目标知识点。选修检查在选状态，班课检查有效班级和成员。
3. 已有证据账本新增 course_assessment 证据，试题属于同一基础课，记录时间晚于当前路径创建，且该记录之后尚未请求重规划。
4. 继续遵循原有当日未交作业、排队任务、变更指纹和幂等检查。按原有 auto_mode 生成候选，原路径保留。已开启云端自动规划的账号仍按原设置处理，请在部署前告知用户新增触发时机。

同一道题的重复提交可能刷新个人测验显示，但不会制造重复的目标证据。单纯播放或标记已学只更新课时建议，不计作掌握证据。没有新建后台服务、调度任务或重复写入每日清单。

## 5. 错误与恢复

常见业务错误含 message、code、request_id，参数校验可返回 detail 数组。401 恢复登录，403 检查角色及选课状态，404 检查跨班、资源和课时归属。409 检查题量、待交卷、资料授权、路径冲突或模型状态。422 检查知识点、答案、预算、云端同意。503 可能是密钥或模型响应校验问题。创建、交卷、建目标和申请规划是独立请求，后一步失败时先刷新已保存状态，再从试卷记录或规划页恢复，避免重复创建。

