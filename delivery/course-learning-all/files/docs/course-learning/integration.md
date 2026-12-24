# 课程学习 API v1

适用于前四阶段。见[合并手册](changes/2026-12-23-phases-1-4.md)、[接口清单](openapi.json)和[回归记录](tests.md)。OpenAPI 从实际 FastAPI 路由筛出，包含请求模型，动态响应字段以本文和集成测试为准。

## 访问约定

统一前缀 `/api/v1/course-offerings`，以下路径相对此前缀，根路径不带末尾斜杠。前端通过 `frontend/src/api.ts` 请求时只传 `/course-offerings` 起的路径。复用同源登录 Cookie `zhixing_session` 和原有写请求来源检查，身份从会话取得。文件流以外均使用 JSON。成功默认 200。所有分页从 1 起，每页 20 条。

- 教师管理本人在本人班级开设的课，写入要求班级处于 active。管理员管理本人创建的校级课。其他教师、其他管理员无法查询或修改该课的学情和编排。
- 学生仅见已发布或归档的全校课程、本人有效班级课程。没有加入时可看目录，资料数组为空。归档后学生只读摘要，不能选退课、读取课时文件或写进度。班级被归档、退班、成员被移除后不再可见对应班课。
- class_required 随有效班级成员关系生效，不插入选课记录。class_optional 与 school_optional 由学生主动加入。退出后保留历史进度，重新选课恢复。退班后再入班也将恢复尚未退出的选修关系。
- oid 是开课 ID，course_id 是可空的基础目录 ID，lid 是课时 ID，vid 是资源版本 ID。前端不可用基础课程 ID 替代开课 ID。

## 12 个操作

| 方法 | 相对路径 | 调用方与参数 | 响应 |
| --- | --- | --- | --- |
| GET | /catalog | 教师、管理员。省略 course_id 返回基础课程，传入则返回对应知识点 | 数组，含 id、name，基础课另含 status |
| GET | 根路径 | view 必填，另可传 q、class_id、mode、completion、page | items、total、page |
| POST | 根路径 | 教师或管理员提交草稿，新增节点不带 id | 201，含生成的 ID 和 revision 的完整详情 |
| GET | /{oid} | 有权限的用户 | 课程详情，按角色裁剪 |
| PUT | /{oid} | 管理方提交完整草稿、当前 revision、保留节点的 id | 新详情，revision 加一 |
| POST | /{oid}/publish | 管理方，仅草稿，传 revision | 已发布详情，revision 加一 |
| POST | /{oid}/archive | 管理方，仅已发布，传 revision | 已归档详情，revision 加一 |
| PUT | /{oid}/enrollment | 学生选修，空请求体 | {"enrolled":true} |
| DELETE | /{oid}/enrollment | 学生退出选修，空请求体 | {"enrolled":false} |
| GET | /{oid}/lessons/{lid}/assets/{vid} | 管理方预览或在学学生。read=true 读取解析正文 | 文件流或 {"body":"讲义正文"} |
| PUT | /{oid}/lessons/{lid}/progress | 在学学生，传课时 revision、可选播放位置和完成标记 | 进度和必学统计 |
| GET | /{oid}/report | 管理方查询已发布或归档课程，选传 lesson_id、page | 学情和学生名单 |

### 列表与详情

- 学生 view=mine 包含必修和已选课，已发布优先，按本人最近学习时间倒序。completion 可为 ongoing（含未开始）、completed，仅此视图生效。view=discover 展示已发布的可选课程，包含已加入的选修。教师、管理员用 view=manage。
- q 匹配开课标题，class_id 精确过滤，mode 使用上述三种值。先按访问范围和筛选条件过滤再分页。
- 每张卡片返回 id、owner_id、teacher_name、class_id、class_name、class_status、course_id、course_name、title、description、prerequisites、mode、status、revision、updated_at、enrolled、lesson_count、required_count、completed_required_count、last_at、last_lesson_id。有记录时还含 last_title、last_seconds。管理方卡片进度不代表全班进度，使用 report 查看。
- 详情另含章节数组，结构与草稿一致。资料项附 title、kind、mime，不可用则回传 unavailable=true。学生有权限时每课时另含 progress，未开始为 null。教师预览不会创建学生进度。

### 教师开课样例

先 GET /api/v1/classes 取得有效班级，GET /api/v1/resources?scope=class&class_id=class-demo&status=published 取得资源。学校资料用 scope=school，资源列表每页 50 项。将资源 id 与 current_version 分别填入 resource_id、version_id。以下 ID 为占位示例。

```json
{
  "title": "Python 零基础",
  "description": "运行第一个程序",
  "prerequisites": "无需编程经验",
  "class_id": "class-demo",
  "mode": "class_optional",
  "course_id": null,
  "chapters": [
    {
      "title": "安装与运行",
      "lessons": [
        {
          "title": "认识解释器",
          "required": true,
          "skill_ids": [],
          "resources": [
            {"resource_id": "video-demo", "version_id": "version-1"},
            {"resource_id": "notes-demo", "version_id": "version-2"}
          ]
        }
      ]
    }
  ]
}
```

POST 创建返回 revision=1。PUT 保存使用上次响应里的 revision 和章节、课时 ID，按数组顺序全量替换，省略旧节点代表移除。跨课 ID 或重复 ID 被拒绝，事务回滚。发布与归档只传当前版本，例如 `{"revision":2}`。页面“发布课程”会先保存，再以保存结果的 revision 发布。保存成功但发布校验失败时草稿仍保留。复制开课通过前端移除旧 ID、状态、进度后重新 POST 完成，复制到其他班级需替换原班专属资料。

| 校验项 | 规则 |
| --- | --- |
| 标题与说明 | 课程、章节、课时名称去首尾空格后 1–150 字符。简介最多 3000，先修建议最多 500 |
| 结构 | 最多 50 章，每章最多 100 课时，每课总计最多 300 课时。课时最多 50 个知识点、20 项资料 |
| 关联目录 | 允许独立开课。选择目录后仅可关联其知识点，候选目录不自动授予教学内容发布权限 |
| 发布 | 至少一节必学，每章有课时，每课时有主资料。首项须为视频或已解析讲义。所有资源均已发布、文件可用、版本当前、范围为校级或同班级 |
| 状态 | draft → published → archived。已发布锁定，归档不可恢复，需重新开课可复制 |

POST 请求虽沿用 api.ts 自动生成的 Idempotency-Key，本模块未提供 POST 自动去重。创建超时先查询管理列表，避免重复。重复选退课以同一对开课和学生 ID 更新状态。

### 视频和讲义

文件端点再次校验开课、成员、课时归属、资料绑定、当前版本及发布状态。视频支持 Range 分段，响应 206。MP4、WebM、QuickTime、PDF 可内联，实际解码能力取决于浏览器。read=true 仅适用于 text。撤回、换版、文件缺失均拒绝旧绑定，旧完成记录保留。课程访问控制不改变原资料库权限，已发布资料仍可能从资料库单独访问。

上传复用 POST /api/v1/resources（multipart，files、description、tags、source_license、class_id、cloud_allowed=false）。校级资料 class_id 留空。每个媒体文件最多 200 MiB，普通文档 20 MiB。随后调用 POST /api/v1/resources/{id}/publish。待解析文档需先在原资料管理中完成处理和发布，回编辑器刷新并关联。发布资料与保存草稿为独立操作。

### 学习进度样例

```json
{"revision":0,"position_seconds":83.25}
```

```json
{
  "lesson_id":"lesson-demo","student_id":"student-demo","revision":1,
  "position_seconds":83.25,"completed":false,"updated_at":"2026-12-23T12:20:00+00:00",
  "required_count":1,"completed_required_count":0
}
```

初次 revision=0，其后使用同一学生、同一课时的最新 revision。位置单位秒，0–604800，省略则保留。完成传 `{"revision":1,"completed":true}`，后续普通写入不会清除完成。播放、每 15 秒播放中、暂停及切换时尝试同步，讲义读取后记开始。异常关闭可能损失最近一次未同步的位置。接口记录学生自报完成，不作为出勤、实际观看时长或掌握度证据。

### 学情样例

```json
{
  "learner_count":2,"not_started_count":1,"required_count":1,"completed_count":1,
  "lessons":[{"id":"lesson-demo","title":"认识解释器","chapter":"安装与运行","required":true,"completed_count":1}],
  "students":[{"id":"s2","name":"示例学生","username":"demo2","started":false,"completed_required_count":0}],
  "page":1,"total":1
}
```

示例传 lesson_id=lesson-demo，students 与 total 仅含该课时未完成人员。省略则返回全部名单。learner_count 和各课时统计始终针对整门课当前参与者，归档后也按查询时名单计算。分母为 0 时显示暂无数据。选学不计入课程完成条件。

### 错误处理

业务错误含 message、code、request_id，参数校验可能为 FastAPI detail 数组。401 重新登录，403 检查角色、必修退课限制或选课状态，404 检查班级、节点归属、版本和可见性，409 重载确认版本、课程状态或主资料可用性，422 修正字段、知识点或资料绑定。冲突时不要用旧草稿自动覆盖新版本。

