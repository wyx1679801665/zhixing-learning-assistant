# 管理员接口说明

统一前缀 `/api/v1`。沿用登录会话、现有权限检查和 POST 请求的 Idempotency-Key。没有新增路由。以下为增量涉及的字段和原接口使用方式。

| 方法与路径 | 请求与返回 |
|---|---|
| GET /school-courses | page 从 1 开始，按每页 30 条读取 items、total，前端按 series 合并后每页展示 12 门。管理员 checks 增加 chapter、materials（标题列表）、has_extensions、missing_duration、has_video、pending_video。异常仍按 issues、state 判断。 |
| GET /school-courses/{oid}/preview | 返回 snapshot、changes、previous。仅管理员在 snapshot.chapters[].lessons[] 可获得可选 companion。依据原导读、可用性、知识点及补充开关匹配。没有补充内容时展示原资料。仍保留原快照字段白名单。 |
| GET /school-courses/{oid}/statistics | 已发布课程卡片引用次数。选课数来自列表 enrolled_count。 |
| PUT /school-courses/{oid}/availability | revision、subject、selectable 和 reusable，两项权限为布尔值。成功返回新 revision。 |
| POST /course-offerings/{oid}/publish 或 /archive | 请求体含 revision。校验负责人、状态与版本，发布时校验课程。课程列表批量操作复用单门接口，每门独立提交。 |
| GET /professional | 读取内置课程、current、missing、duplicate 等。id 为内置课程标识，oid 为原全校课程标识。 |
| POST /professional | action 可选 import、publish、permissions、archive。ids 为 1 至 37 个内置课程标识，revisions 为按 id 索引的版本号，confirm 为 true，selectable、reusable 为布尔值。沿用原批量事务，返回 changed、skipped。 |
| GET /professional/supplements | 每组含 id、title、enabled 和 items，课时包含 video、reports、issues 等。pending 表示教学匹配待核对。 |
| PUT /professional/supplements | course 为内置课程标识，enabled 控制补充内容。变更后刷新统计和课程列表。 |
| GET /practice-pack | batch、kind、status、search、page 及 BANK-01 的 course 精确课程名、selection=true。普通模式每页 10 题，选择模式返回当前授权范围内的 refs，每项含 id、revision。 |
| POST /practice-pack/review | items 为 1 至 20 个 id、revision 对象，action 为 approve、reject、publish 或单题 edit，附 comment 和 confirmed。每批单独提交，审核和发布分离。 |

401 需重新登录，403 核对权限或负责人，404 核对资源与可见范围，409 刷新后核对最新状态，422 检查参数和内容。批量中断后不要直接重发整批。不要在请求示例、日志或截图中附带密钥和会话信息。
