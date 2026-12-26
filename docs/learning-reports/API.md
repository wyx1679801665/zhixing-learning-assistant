# 学情接口说明

以下路径统一添加 /api/v1，沿用知行会话认证。分页从 1 开始，20 条一页。查询不接受前端传入的角色作为授权依据。

## 1. GET /course-offerings/{oid}/report

沿用原有单课报告。教师限本人班级与本人课程，管理员旧入口仍限本人校级课程，返回空 students 和 total=0。学生无权访问。

| 参数 | 默认值与行为 |
| --- | --- |
| lesson_id | 空，指定后仅保留未完成此课时的学生 |
| page | 1，正整数 |
| q | 空，姓名或账号子串，忽略大小写 |
| state | 空为全部，done 已完成，learning 学习中，idle 未开始，pending 未完成 |
| sort | 空为姓名和 ID 顺序，asc 或 desc 按已完成必学课时数排序 |
| student_id | 空。指定后切换到教师个人详情响应，其他名单筛选不生效，请单独使用 |

名单请求示例 `GET /api/v1/course-offerings/{oid}/report?state=pending&sort=asc&page=1`。筛选只影响 students 和 total，顶部统计、课时及视频始终覆盖完整有效名单。

```json
{
  "report_version": 2,
  "learner_count": 1, "not_started_count": 1, "completed_count": 0, "required_count": 1,
  "lessons": [{"id":"L1","chapter":"基础","title":"检索","required":true,"completed_count":0}],
  "students":[{"id":"S1","name":"示例","username":"student","started":false,"completed_required_count":0}],
  "videos":[], "page":1, "total":1
}
```

个人请求示例 `GET /api/v1/course-offerings/{oid}/report?student_id=S1`。返回 student 对象与 completed 数组，数组列出该学生已完成课时 ID（含选学）。按课程目录原顺序渲染，不能按 ID 推断学习先后。不存在或已离开名单返回 404。管理员不得查询个人。

视频项保留 lesson、title、started、completed、manual、seconds，新增 source_type（local、direct、bilibili、external）及 duration_seconds。seconds 为累计覆盖秒数，duration_seconds 是视频标称时长。原 GET /course-offerings/{oid}/video-report 继续复用该结构。

## 2. GET /school-courses/{oid}/learning-report

新增。仅管理员，限定 school_versions 内的校级版本，沿用全校统计可见范围。允许查看其他负责人课程的汇总，无编辑权限变化。响应在单课结构上增加 school，含 number、subject、selectable、reusable。students 永远为空，total 为 0，无个人详情参数。草稿返回 409。

## 3. GET /school-courses/reports/overview

新增。仅管理员。示例 `GET /api/v1/school-courses/reports/overview?status=open&sort=rate&direction=desc&page=1`。

| 参数 | 说明 |
| --- | --- |
| q、subject | 课程标题、学科分类子串 |
| status | 空为全部已发布，open 在招，paused 停招，archived 归档 |
| start、end | 可省略，YYYY-MM-DD，含边界，只影响活跃和引用 |
| sort | enrolled（默认）、started、rate、adoptions |
| direction | desc（默认）、asc。无选课记录的完成率始终排最后 |
| page | 1 起，每页 20 个版本 |

```json
{
 "total":1,
 "totals":{"enrolled":20,"completed":12,"adoptions":3},
 "items":[{"id":"O1","title":"算法","number":2,"subject":"计算机","selectable":1,"reusable":1,"status":"published","enrolled":20,"started":13,"completed":12,"adoptions":3,"rate":60.0}]
}
```

total 为全部匹配版本数，totals 在分页前计算，rate 为百分数，保留一位小数，无分母为 null。按当前授权数据动态生成。SQL 以版本、学生为单位合并课时和视频活跃记录后聚合，避免多次连接放大人数。大规模部署可进一步评估查询时间。

## 4. 复用与异常

- GET /school-courses/{oid}/statistics 与 POST /school-courses/{oid}/export 沿用 start、end 查询参数。原 JSON 导出保留审计。CSV 由前端读取筛选结果生成，没有新增上传或导出接口，不是事务快照。
- 无会话 401，角色不允许 403，资源不可见或不在名单 404，草稿 409，日期顺序、分页及枚举不合法 422。失败后可在页面重试。
- 兼容旧服务时，新增管理员路径返回 404 才切换到原有列表、统计和本人单课接口。教师端根据 report_version 检测，旧接口通过授权名单分页、课时未完成名单计算筛选及个人完成状态。旧服务不能查看其他课程负责人名下的详细课时汇总。不会在 401 或 403 后尝试其他权限路径。
