# 视频接口说明

统一前缀 `/api/v1/course-offerings`，沿用登录会话。POST 使用现有 api 客户端的 Idempotency-Key。下文 O 为课程 ID、L 为课时 ID、V 为视频关联 ID。文件访问使用资源版本 ID，不能与 V 混用。数组顺序即播放顺序。

| 方法 | 路径 | 使用者及返回 |
|---|---|---|
| POST | /video-preview | 教师、管理员提交一个 Video，得到规范化配置。只检查格式并生成播放器地址，网络可播放性由保存预览验证 |
| GET | /O/lessons/L/videos | 课程管理者或在开课程已选学生，返回 Video 数组，含 id，学生另含 progress |
| PUT | /O/lessons/L/videos?revision=1 | 管理者替换草稿视频数组，返回 revision、videos。草稿保存会重建视频关联编号，请取最新返回值 |
| GET | /O/lessons/L/videos/V/progress | 已选学生本人，首次 revision 为 0 |
| PUT | /O/lessons/L/videos/V/progress | 已选学生提交一次动作，返回最新个人状态，写入成功 revision 加一 |
| GET | /O/video-report | 课程管理者的已发布或归档课程，按课时、视频顺序返回统计数组 |

## 课程接口兼容

- POST 新建、PUT /O 保存课程使用 chapters[].lessons[].videos 数组，最多 20 项，传回完整草稿及原 revision。已发布不可改结构。视频和讲义至少有一项才能发布。GET /O 未选学生只见目录，不提供视频地址。课程列表及详情新增 video_count、video_seconds、timed_count 和 external_count（仅原站项数）。统计按关联求和，共用分集在不同课时分开计算。
- 本地文件复用 POST /api/v1/resources，multipart 字段 files、description、tags、source_license、class_id、cloud_allowed。复用 POST /api/v1/resources/{id}/publish，使用已发布当前版本。保留课时 resources 中的 resource_id、version_id，系统自动补入遗漏的本地视频。删除本地关联需同时从 resources 和 videos 移除。GET /O/lessons/L/assets/{version_id} 校验权限、发布状态和版本，沿用 Range 读取。单个视频上限 200 MiB。VTT 字幕必须是同一课时已绑定文件。
- 原 PUT /O/lessons/L/progress 仍负责课时是否已学。视频完成独立统计，不会自动改成绩、知识掌握或课时必学数。GET /O/report 新增 videos 数组，与 /O/video-report 同口径。

## Video 示例

```json
{
  "source_type": "bilibili",
  "title": "算法分析",
  "source_url": "https://www.bilibili.com/video/BV1nJ411V7bd/?p=6",
  "duration_seconds": 773,
  "source_license": "B 站公开播放器，保留原站入口",
  "description": "青岛大学数据结构课程",
  "required": false
}
```

- source_type 支持 local、bilibili、direct、external。title 为 1–200 字，source_license 为 1–1000 字，description 最多 500 字，duration_seconds 为 0–604800 整秒，0 表示未填。required 为视频学习提示。cover_url 可选 HTTPS 图片地址，原生视频作海报，原站链接作封面，B 站使用平台画面。
- local 指定 version_id 且不传外部地址。direct 仅填写有权使用的 HTTPS 视频文件地址，浏览器需能直接播放。local 和 direct 可用 caption_id 指向课时 WebVTT 版本。external 使用 HTTPS 原站链接。bilibili 使用 BV 视频页及可选 p 参数，服务端生成 embed_url，不接受任意 iframe。浏览器访问第三方站点，服务端不抓取外部视频。不应在地址中放账号、私有令牌或临时签名。

## Checkpoint 示例

以下为四种独立请求，revision 均以对应视频上一次返回值为准。

```json
{"revision":0,"action":"play","position_seconds":42.5,"duration_seconds":100,"ranges":[[0,10],[35,42.5]]}
```
```json
{"revision":0,"action":"visit"}
```
```json
{"revision":1,"action":"finish"}
```
```json
{"revision":2,"action":"plan","planned_date":"2027-01-15"}
```

- play 只适用于 local、direct。最多上报 100 个区间，按秒记录并合并，最多保留 1000 段。上例覆盖 17.5 秒，跳转经过的空白部分不计。有限时长覆盖达到 90% 后 completion_type 为 coverage。浏览器上报属于学习参考，不能作为防作弊考勤。
- visit 用于外部播放器载入或原站链接点击，不代表已观看。finish 要求已打开或开始播放，自报完成为 manual。plan 写入 ISO 日期，传 null 清除。返回 revision、position_seconds、watched_seconds、started，已有记录还含 video_id、updated_at、completion_type、planned_date。无记录时 started 为 false，数值为零。
- 报表返回 lesson、title、started、completed、manual、seconds。按当前有效名单计人数，manual 是 completed 子集，seconds 是个人去重覆盖时长之和。第三方视频不计覆盖时长。

## 异常处理

401 重新登录。403 检查角色、开课和选课状态。404 检查课程可见性、课时归属、视频编号或资源是否撤回。409 处理草稿状态、版本冲突或先访问再完成，刷新后核对本地修改再提交。422 检查地址、重复项、字段范围、字幕和本地资源关联。外站拒播或网络异常可重载播放器或打开原站。
