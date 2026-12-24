# 全校课程库接口

前缀 `/api/v1/school-courses`，沿用 zhixing_session 和现有 api 客户端。13 项操作、12 个路径。oid 为校级开课 ID，number 为同系列版本号，sid 为申请 ID，lid 为当前版本课时 ID。接口模型见 [openapi.json](openapi.json)。修改时使用最新 revision，课程和申请各自独立计数。

| 方法与相对路径 | 角色与输入 | 返回或影响 |
|---|---|---|
| GET 根路径 | 管理员、教师。q、subject、status、page 从 1 开始 | items、total、counts，每页 30。open、paused、draft、published、archived。教师只见可引用的发布版，管理员可见检查结果 |
| GET /{oid}/preview | 管理员或获准引用的教师 | snapshot、previous、changes，教师比较其此前已引用的版本 |
| POST /{oid}/transfer | 管理员提交 revision、reason | 当前管理员接管，记录双方 ID 和原因，返回新 revision |
| PUT /{oid}/availability | 负责人提交 revision、subject、selectable、reusable | 分别控制学生新选课和教师引用。关闭选课不影响已选学生 |
| POST /{oid}/versions | 负责人提交 revision | 从最新非草稿版本生成独立草稿，返回 id。旧版继续运行至新版发布 |
| PUT /{oid}/checks/{lid} | 负责人提交 revision、state、note | broken 待修复，verified 已复核，返回新 revision |
| POST /submissions | 教师提交 offering_id、revision、note | 返回申请 id。同一来源已有待审申请时复用，不覆盖快照 |
| GET /submissions | 管理员看全部，教师看自己 | 申请列表，含来源、状态、处理意见、结果草稿 ID |
| GET /submissions/{sid} | 审核员或申请人 | 冻结的大纲 snapshot，排除学情与旧章节、课时标识 |
| POST /submissions/{sid}/review | revision、decision、comment。管理员 approve 或 return，申请人 withdraw | 返回 state 和 id。退回需意见，通过生成关闭选课与引用的校级草稿。重复处理返回 409 |
| POST /{oid}/versions/{number}/adopt | 教师提交 revision、class_id、mode | 返回班级草稿 id。仅本人有效班级，同版本同班重复引用复用原 id |
| GET /{oid}/statistics | 管理员，选填 start、end | 当前版本汇总，日期为 YYYY-MM-DD，两端包括在内 |
| POST /{oid}/export | 管理员，日期参数同上 | 返回 offering_id、start、end、summary，记录导出审计 |

### 请求示例

管理员 PUT /{oid}/availability 开放教师引用并停止学生新增报名。

```json
{"revision":2,"subject":"计算机基础","selectable":false,"reusable":true}
```

教师 POST /{oid}/versions/1/adopt，使用列表返回的最新 revision。必修用 class_required，选修用 class_optional。

```json
{"revision":3,"class_id":"班级ID","mode":"class_optional"}
```

### 统计口径

- enrolled 按当前有效选课关系去重。completed 表示已完成全部必学课时的人数。rate 为完成百分数，保留一位小数，空名单为零。
- started 为当前选课学生中课时进度或已开始视频的最近更新时间落在区间内的人数。adoptions 为区间内新增的引用次数。按服务器存储日期比较，未提供日期时统计全部。进度是最新快照，无法还原所有历史学期的逐日活动。
- visits、self_reports 分别为当前选课学生的拓展访问项和自报完成项。manual、coverage 分别为视频手动完成项和播放覆盖达标项。上述四项是累计记录数，不按人数计，也不随日期筛选。
- 原 GET /api/v1/course-offerings/{oid}/report 对校级管理员返回空 students 和 total=0，汇总人数仍在 learner_count。教师本班明细不变。

### 权限和异常

401 检查登录，403 检查角色、负责人和班级授权，404 表示不存在或不可见，409 表示版本变化、归档、重复审核或前置条件不满足，422 检查请求字段、授权、资料版本及大纲结构。写入复用 SQLite 事务锁，审批及引用通过状态检查和唯一约束避免重复创建。客户端应在写入后刷新 revision。
