# 统一版接口变更

与基线提交 0c29d33 对比，原有 167 个 HTTP 方法和路径组合均存在。当前 246 条路径共 283 项操作，新增 116 项。路径保留不能保证每个响应字段完全相同。完整参数、请求体、结构模型和返回码见 [OpenAPI](openapi.json)。下表按实际路由生成，部分动态字典需结合业务文档和测试查看。

沿用登录会话 zhixing_session。前端通过现有 API 客户端发送请求。修改请求保留服务端返回的 revision 或 version，遇到 409 先重读当前状态。规划请求发送 Idempotency-Key，同一操作重试复用原键。403 检查角色，404 检查可见范围，422 检查参数。

## 课程调用顺序

统一前缀 `/api/v1/course-offerings`。

1. 教师 GET /catalog 与 /public/catalog 获取可选资源和外部目录。POST 根路径保存章节课时，返回 201。PUT /{oid} 更新草稿，POST /{oid}/publish 发布。归档使用 POST /{oid}/archive。
2. 学生 GET 根路径和 /{oid} 查看可见课程。PUT 或 DELETE /{oid}/enrollment 处理选修。学习页按课时调用 assets、progress 和 study-guide。教师读取 /{oid}/report。
3. [公开课访问和完成](public-study.md) 与 [视频配置、进度和统计](video-api.md) 分开保存。课时资产使用资源版本 ID，进度使用视频关联 ID。禁止将第三方手动完成记录解释为已核实观看时长。
4. 课程引导复用既有诊断、答疑和规划。先完成诊断，再创建 planning-runs 或 replan-previews，通过 GET /api/v1/runs/{id} 查询任务。仅成功时使用 result_id 查看候选路径。no_work 表示无需新增任务，EVIDENCE_GAP 时补充来源。确认候选前保留原活动路径。目标列表保留 requires_replan、replan_reasons 及 requires_diagnosis。

## 新增操作清单

| 方法 | 路径 | 操作 | 请求体或模型 |
|---|---|---|---|
| GET | `/` | Index | 见规范 |
| GET | `/api/v1/admin/audit/readable` | Readable Audit | 见规范 |
| GET | `/api/v1/admin/content-candidates` | Content Candidates | 见规范 |
| POST | `/api/v1/admin/content-candidates/{id}/review` | Review Content Candidate | CandidateReview |
| GET | `/api/v1/admin/curriculum/prerequisite-maintenance` | Listing | 见规范 |
| POST | `/api/v1/admin/curriculum/prerequisites` | Add Curriculum Prerequisite | object |
| POST | `/api/v1/admin/curriculum/prerequisites/commit` | Commit | Commit |
| POST | `/api/v1/admin/curriculum/prerequisites/preview` | Preview | Change |
| POST | `/api/v1/admin/curriculum/question-teaching-review` | Curriculum Teaching Review | 见规范 |
| POST | `/api/v1/admin/curriculum/questions/{id}/auto-check` | Curriculum Question Auto Check | 见规范 |
| GET | `/api/v1/admin/curriculum/skills` | Search Shareable Skills | 见规范 |
| POST | `/api/v1/admin/diagnostics/alignment-preview` | Diagnostic Alignment Preview | AlignmentPreview |
| POST | `/api/v1/admin/diagnostics/generation-preview` | Diagnostic Generation Preview | DiagnosticGenerationPreview |
| GET | `/api/v1/admin/goal-supplement-units` | Supplement Review Queue | 见规范 |
| GET | `/api/v1/admin/goal-supplement-units/{id}/mapping-suggestion` | Supplement Mapping Suggestion | 见规范 |
| POST | `/api/v1/admin/goal-supplement-units/{id}/package` | Prepare Supplement Package | 见规范 |
| PATCH | `/api/v1/admin/goal-supplement-units/{id}/package` | Update Supplement Package | object |
| PATCH | `/api/v1/admin/goal-supplement-units/{id}/package/prerequisites/{index}` | Edit Package Prerequisite | object |
| POST | `/api/v1/admin/goal-supplement-units/{id}/package/prerequisites/{index}/generate` | Generate Package Prerequisite | 见规范 |
| POST | `/api/v1/admin/goal-supplement-units/{id}/package/publish` | Publish Supplement Package | object |
| POST | `/api/v1/admin/goal-supplement-units/{id}/package/recommend` | Recommend Supplement Mapping | 见规范 |
| POST | `/api/v1/admin/goal-supplement-units/{id}/publish` | Publish Supplement Unit | object |
| POST | `/api/v1/admin/goal-supplement-units/{id}/review` | Review Supplement Unit | object |
| POST | `/api/v1/admin/learning/courses/{id}/chapter-links` | Links | Links |
| POST | `/api/v1/admin/learning/courses/{id}/chapters` | Create | Title |
| POST | `/api/v1/admin/learning/courses/{id}/chapters/reorder` | Reorder | Order |
| PATCH | `/api/v1/admin/learning/courses/{id}/chapters/{chapter_id}` | Rename | Title |
| DELETE | `/api/v1/admin/learning/courses/{id}/chapters/{chapter_id}` | Delete | app__api__chapter_structure__Revision |
| POST | `/api/v1/admin/learning/courses/{id}/skills` | Share Course Skill | CourseSkillLink |
| GET | `/api/v1/admin/learning/question-coverage` | Question Coverage | 见规范 |
| DELETE | `/api/v1/admin/model-configs/{id}` | Delete Config | 见规范 |
| POST | `/api/v1/admin/model-configs/{id}/quality-runs` | Start Quality Run | object |
| GET | `/api/v1/admin/model-configs/{id}/quality-runs/{run_id}` | Quality Run Status | 见规范 |
| POST | `/api/v1/admin/model-configs/{id}/quality-v5-pilot` | Quality V5 Pilot | object |
| GET | `/api/v1/admin/model-configs/{id}/quality-v5-pilots` | Quality V5 Pilots | 见规范 |
| GET | `/api/v1/admin/model-configs/{id}/quality-v5-pilots/{report_id}` | Quality V5 Pilot Detail | 见规范 |
| POST | `/api/v1/admin/model-configs/{id}/quality-v5-pilots/{report_id}/review` | Quality V5 Pilot Review | object |
| GET | `/api/v1/admin/open-rubrics` | Queue | 见规范 |
| GET | `/api/v1/admin/open-rubrics/{id}` | Detail | 见规范 |
| POST | `/api/v1/admin/open-rubrics/{id}/reviews` | Review | object |
| GET | `/api/v1/course-offerings` | Listing | 见规范 |
| POST | `/api/v1/course-offerings` | Create | Draft |
| GET | `/api/v1/course-offerings/catalog` | Catalog | 见规范 |
| GET | `/api/v1/course-offerings/public/catalog` | Public Catalog | 见规范 |
| POST | `/api/v1/course-offerings/video-preview` | Video Preview | Video |
| PUT | `/api/v1/course-offerings/{oid}` | Update | Draft |
| GET | `/api/v1/course-offerings/{oid}` | Detail | 见规范 |
| POST | `/api/v1/course-offerings/{oid}/archive` | Archive | app__services__course_offerings__Revision |
| PUT | `/api/v1/course-offerings/{oid}/enrollment` | Join | 见规范 |
| DELETE | `/api/v1/course-offerings/{oid}/enrollment` | Leave | 见规范 |
| GET | `/api/v1/course-offerings/{oid}/lessons/{lid}/assets/{vid}` | Asset | 见规范 |
| PUT | `/api/v1/course-offerings/{oid}/lessons/{lid}/extensions/{key}` | Visit | 见规范 |
| PUT | `/api/v1/course-offerings/{oid}/lessons/{lid}/progress` | Progress | Progress |
| GET | `/api/v1/course-offerings/{oid}/lessons/{lid}/study-guide` | Study Guide | 见规范 |
| GET | `/api/v1/course-offerings/{oid}/lessons/{lid}/videos` | Videos | 见规范 |
| PUT | `/api/v1/course-offerings/{oid}/lessons/{lid}/videos` | Configure | array |
| GET | `/api/v1/course-offerings/{oid}/lessons/{lid}/videos/{vid}/progress` | Read Checkpoint | 见规范 |
| PUT | `/api/v1/course-offerings/{oid}/lessons/{lid}/videos/{vid}/progress` | Update Checkpoint | Checkpoint |
| POST | `/api/v1/course-offerings/{oid}/publish` | Publish | app__services__course_offerings__Revision |
| GET | `/api/v1/course-offerings/{oid}/report` | Report | 见规范 |
| GET | `/api/v1/course-offerings/{oid}/video-report` | Video Report | 见规范 |
| GET | `/api/v1/curriculum/courses/{id}/coverage` | Curriculum Coverage | 见规范 |
| GET | `/api/v1/curriculum/skills/search` | Search Catalog Skills | 见规范 |
| GET | `/api/v1/desktop-setup` | Status | 见规范 |
| POST | `/api/v1/desktop-setup` | Create | Setup |
| POST | `/api/v1/desktop-setup/content` | Prepare Content | 见规范 |
| GET | `/api/v1/diagnostic-preparations/{ident}` | Read | 见规范 |
| DELETE | `/api/v1/engineering-goals/drafts/{id}` | Delete Draft | 见规范 |
| POST | `/api/v1/engineering-goals/{id}/milestones/{milestone}/submissions` | Submit | object |
| GET | `/api/v1/engineering-goals/{id}/workspace` | Workspace | 见规范 |
| PUT | `/api/v1/engineering-goals/{id}/workspace` | Save | object |
| POST | `/api/v1/goals/from-interpretation` | Create Interpreted | object |
| POST | `/api/v1/goals/interpretations/{id}/supplement` | Supplement Goal | object |
| GET | `/api/v1/goals/interpretations/{id}/supplement` | Supplement Status | 见规范 |
| POST | `/api/v1/goals/{goal_id}/diagnostic-preparations` | Start | 见规范 |
| DELETE | `/api/v1/goals/{id}` | Delete Archived | 见规范 |
| GET | `/api/v1/goals/{id}/content-gaps` | Content Gaps | 见规范 |
| POST | `/api/v1/goals/{id}/curriculum-snapshot` | Accept Curriculum Snapshot | 见规范 |
| GET | `/api/v1/goals/{id}/learning-plans` | Learning Plans | 见规范 |
| PUT | `/api/v1/goals/{id}/replan-settings` | Replan Settings | object |
| PUT | `/api/v1/learners/me/profile/details` | Update Profile Details | object |
| PUT | `/api/v1/learners/me/profile/shares/{class_id}` | Update Portrait Share | object |
| GET | `/api/v1/learning-records/time-summary` | Study Time Summary | 见规范 |
| GET | `/api/v1/learning-records/today-time` | Get Today Study Time | 见规范 |
| PUT | `/api/v1/learning-records/today-time` | Save Today Study Time | object |
| POST | `/api/v1/learning/courses/{cid}/tutor` | Tutor | TutorRequest |
| GET | `/api/v1/learning/courses/{cid}/tutor/history` | History | 见规范 |
| GET | `/api/v1/learning/courses/{id}/chapter-structure` | Structure | 见规范 |
| POST | `/api/v1/learning/courses/{id}/content-gaps/fill` | Fill Course Content Gaps | GapFill |
| GET | `/api/v1/learning/courses/{id}/question-bank` | Course Question Bank | 见规范 |
| POST | `/api/v1/learning/questions/{id}/review-content` | Review Question Draft | 见规范 |
| DELETE | `/api/v1/paths/{id}` | Delete Plan | 见规范 |
| GET | `/api/v1/paths/{id}/daily-study` | Daily Study List | 见规范 |
| POST | `/api/v1/paths/{id}/daily-study` | Daily Study Save | DailyStudyInput |
| POST | `/api/v1/paths/{id}/daily-study/{record}/submit` | Daily Study Submit | object |
| POST | `/api/v1/paths/{id}/items/{item}/retests` | Path Retest | 见规范 |
| DELETE | `/api/v1/planning-runs/{id}` | Delete Planning Run | 见规范 |
| POST | `/api/v1/planning-runs/{id}/retry-review` | Retry Review | 见规范 |
| GET | `/api/v1/project-deliveries/review-inbox` | Inbox | 见规范 |
| GET | `/api/v1/project-deliveries/{id}/artifacts/{resource}/download` | Artifact | 见规范 |
| POST | `/api/v1/project-deliveries/{id}/review` | Review | object |
| GET | `/api/v1/project-material-pack/{name}` | Material | 见规范 |
| GET | `/api/v1/question-bank/pickable` | Pickable | 见规范 |
| GET | `/api/v1/resources/{id}/publish-readiness` | Publish Readiness | 见规范 |
| GET | `/api/v1/submissions/{id}/open-rubric-feedback` | Student Feedback | 见规范 |
| POST | `/api/v1/tasks/question-import` | Import Questions | 见规范 |
| GET | `/api/v1/teacher/submissions/{id}/open-rubric-review` | Grade Detail | 见规范 |
| POST | `/api/v1/teacher/submissions/{id}/open-rubric-review` | Grade | object |
| DELETE | `/api/v1/teacher/tasks/{id}` | Delete Draft | 见规范 |
| POST | `/api/v1/teacher/tasks/{id}/open-rubric-binding` | Bind | object |
| GET | `/api/v1/teacher/tasks/{id}/open-rubric-drafts` | Drafts | 见规范 |
| POST | `/api/v1/teacher/tasks/{id}/open-rubric-drafts` | Draft | object |
| GET | `/api/v1/teacher/tasks/{id}/open-rubric-status` | Binding Status | 见规范 |
| POST | `/api/v1/teacher/tasks/{id}/open-rubric-suggest` | Suggest | 见规范 |
| GET | `/api/v1/teacher/tasks/{id}/publish-preview` | Preview Publish | 见规范 |
| GET | `/desktop-setup` | Page | 见规范 |
