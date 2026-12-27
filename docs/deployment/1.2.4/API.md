# 1.2.4 接口说明

统一前缀 /api/v1，沿用会话认证和 api 客户端的 Idempotency-Key。资源包接口仅限管理员，文件路径由服务端固定，不能传外部 URL 或任意文件路径。源码见 backend/app/api/professional.py。

## GET /professional

返回课程模板数组。id 是知识库编号，oid 是首个开课编号；title、subject、prior 分别为题名、方向、先修建议。lessons 每项含 skill、title、note、questions，最后一项为静态草稿题数。links 含 title、url、school、scope、preview，播放标志来自打包前抽测。missing 列出缺失知识点，duplicate 表示同名冲突。current 可为空，否则含开课 id、title、owner_id、status、revision、selectable、reusable。刷新以获得最新 revision。

## POST /professional

请求 JSON，示例只导入操作系统。

~~~json
{"action":"import","ids":["public-C10"],"confirm":true}
~~~

发布示例，revision 必须替换为实际读取值。

~~~json
{"action":"publish","ids":["public-C10"],"revisions":{"public-C10":1},"selectable":true,"reusable":true,"confirm":true}
~~~

- ids 为 1 至 37 个模板编号，批内去重。confirm 必须为 true。import 创建草稿，已导入或同名则跳过。每两个知识点组成一章，单数尾项独立。写入本地文本和索引，并建立 learning_material_links。课程视频使用 external，首课时放整门课的参考入口。
- publish 仅接受草稿，复用课程校验与版本处理。permissions 更新已发布课程权限。两项布尔权限缺省均关闭，客户端应显式传入。archive 仅归档已发布课程并关闭两项权限。非导入动作需原负责人及逐门匹配 revisions，以课程目录 id 为键。修改后 revision 递增。
- 成功返回 changed 和 skipped 两个编号数组。权限角色不符 403，目录缺项、版本或负责人冲突、状态不符 409，未知编号、缺少确认、字段不合规 422。整批使用同一数据库事务，异常回滚时清理本次写入文件，进程被强行终止时应检查残留。审计动作前缀 professional_。
- 接口不导入题目，不自动发布题库，不删除已有课程，不修改模型配置。导读为学校范围，cloud_allowed=0，导入即发布，资源审核状态为 approved。请在导入确认前完成人工内容审阅。归档课程不撤回这些独立资源。

## 沿用和扩展

GET /course-offerings 新增可选 subject，按 school_versions.subject 完全匹配，分页前过滤。示例 view=discover&subject=专业核心。省略参数保持原行为。

POST /school-courses/{oid}/versions/{number}/adopt 传 class_id、revision、mode，mode 为 class_required 或 class_optional。教师必须拥有可用班级及课程引用权限。现有引用按来源与班级复用。

PUT /course-offerings/{oid}/enrollment 学生选课。PUT /course-offerings/{oid}/lessons/{lid}/progress 交 revision、completed 和可选 position_seconds。

POST /learning/courses/{cid}/tutor 复用知识点辅导接口。备课传 skill_id、question、level=3、mode 和 cloud_consent。local 返回导读引用，不调用大模型；cloud 受配置、授权及证据检查约束。返回的解释、提示、引用仅供编辑者预览。
