# 全校课程库接口与统计说明

本次复用原 /api/v1 前缀、会话认证、POST 幂等键和服务端角色校验，未更改运行时接口和表结构。以下路径已省略前缀。请求体示例使用演示 ID，实际取最新列表或申请记录。

## 读操作

| 请求 | 用途及关键字段 |
| --- | --- |
| GET /school-courses?page=1 | items、total、counts。每页 30 个版本。id 标识具体版本，series 标识课程系列，number 为版本序号，revision 为并发校验号。管理员读取 mine、teacher_name、status、subject、selectable、reusable、enrolled_count、checks |
| GET /school-courses/{oid}/preview | 返回 snapshot、previous、changes。章节只显示发生变化，不推断具体增删。快照不包含学生记录 |
| GET /school-courses/submissions | id、source、created、author、class_name、title、state、note、revision、comment、result。管理员查看全部，教师查看本人的申请 |
| GET /school-courses/submissions/{sid} | 读取提交时冻结的 snapshot，与后来原课的编辑相互独立 |
| GET /course-offerings/{oid} | 负责人读取草稿、复制、学生视角预览及可用资源元数据。非本人负责的版本使用校级只读快照 |
| GET /resources/{rid} | 检查 status、scope、current_version、parse_status。若不能读取或已失效，在审核时提示处理 |
| GET /resources/{rid}/versions/{vid}/download | 有权访问且可用的资料链接，沿用服务端下载授权 |
| GET /course-offerings/public/catalog | 通过 extensions 键映射拓展资料名称和原站链接 |
| POST /course-offerings/video-preview | 传原有视频描述，使用现有地址校验与播放器预览，不代理下载第三方视频 |
| GET /course-offerings/catalog?course_id=…、GET /learning/courses/{id}、GET /learning/courses/{id}/question-bank、GET /health | 复用知识库与题库能力。状态未知时避免误判为缺题 |
| GET /school-courses/{oid}/statistics | 课程卡片引用次数。单课与全校学情继续使用上一阶段的 Report 和 SchoolStatistics，详见 ../learning-reports/API.md |

## 写操作

所有操作先校验权限与版本，界面隐藏按钮不能替代后端鉴权。课程 id、课时 id、申请 id 不能互换。写入成功后重新读取服务端状态。

### 审核申请

POST /school-courses/submissions/{sid}/review

```json
{"revision":1,"decision":"return","comment":"课程内容不完整。请补充第二章讲义。"}
```

管理员可用 approve 或 return，教师另有 withdraw。revision 取申请记录。通过时服务端重新验证冻结的课程内容，创建独立校级草稿，selectable 关闭。成功返回例如 `{"id":"新草稿ID","state":"approve"}`。退回时 id 为空，意见必填。重复处理或 revision 冲突返回 409。审核状态按 pending、approve、return、withdraw 显示。

### 调整范围

PUT /school-courses/{oid}/availability

```json
{"revision":3,"subject":"人工智能","selectable":true,"reusable":false}
```

两个布尔值独立控制选课和引用。subject 最多 60 字。归档版本不能修改，旧版本不可越过较新的已发布版本重新开放。

### 复核课时

PUT /school-courses/{oid}/checks/{lid}

```json
{"revision":4,"state":"broken","note":"第 2 集原站无法访问，请核验来源。"}
```

state 为 broken 或 verified，note 最多 500 字。revision 使用课程最新值。每个版本下同一课时保存一份当前复核状态，后续复核替换当前说明。服务端保留操作审计。该接口不更改资料发布状态、链接内容或学生学习记录。

### 其他操作

| 请求 | 请求体与结果 |
| --- | --- |
| POST /school-courses/{oid}/transfer | revision、reason，原因去空白后必填，最多 500 字，当前管理员接管所选版本 |
| POST /school-courses/{oid}/versions | revision，返回新草稿 id。已有新版时打开现有草稿，已发布版本不直接改动 |
| POST /course-offerings/{oid}/archive | revision，已发布课程转归档，保留记录 |
| POST、PUT /course-offerings 及 /course-offerings/{oid} | 继续使用原编辑器的新建和更新逻辑，复制使用 copyDraft 清除原课程、章节及课时标识 |
| POST /course-offerings/{oid}/publish | 使用保存后的最新 revision，发布前仍由原后端校验 |

## 数据处理及性能边界

为兼容正在运行的桌面服务，采用已有列表接口逐页收集，浏览器在完整版本集合上筛选、按系列归组和排序。校验总数与重复 ID，分页期间数据变化可点击刷新。每页卡片补取本人草稿或单版统计。审核列表按当前页依次读取快照摘要。资源页分批补齐课程内容，每批最多 3 个版本，快照资料每批最多 5 份。切换页面会忽略已过期响应。

课程或课时量很大时，首屏与资源补全时间会随规模增加。未进行全校生产规模压力测试。可优先从具体版本进入资源页。当前无需引入新的后台任务、服务端筛选协议或逐链接数据表。头像、教师姓名以系统现有数据显示，不新增个人学情权限。

常见错误包括未登录 401、无权操作 403、对象不存在或不可见 404、版本或状态冲突 409、参数或课程内容校验失败 422。操作失败先核对提示，遇到写入后网络中断或冲突应先刷新，以免重复创建或重复提交。
