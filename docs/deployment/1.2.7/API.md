# 1.2.7 接口说明

沿用会话认证，路径前缀 /api/v1。使用现有前端 api 函数处理请求标识。管理员无需上传任何外部地址或可执行文件。

## GET /professional/supplements

仅管理员。返回课程数组，每项含 id、title、enabled、items。每节包含 course、skill、batch、title、note、context、related、question、answer、task、lab、solution，可选 code、video。video 包含 b（BV号）、p（分集序号）、title、url。reports 为累计反馈数，issues 是分类计数。按知识点汇总不同班级的反馈，不返回提交者姓名。包内清单与实际开课名单分开。

## PUT /professional/supplements

仅管理员。示例请求 {"course":"public-C10","enabled":false}，返回 {"enabled":false}。未设置时默认开启。未知课程 404，非法布尔值 422，角色错误 403。开关写入本地库，记录 lesson_supplement 审计事件。暂停后重新获取详情生效，原导读、练习与学习进度不变。多管理员同时写入时以后一次为准。

## POST /professional/feedback

仅学生和教师。示例请求 {"offering":"professional-public-C10","lesson":"实际课时ID","issue":"分集不匹配"}。issue 限视频无法播放、分集不匹配、讲义需修订。沿用开课读取权限，补充内容不可见时返回 404。相同账号、知识点、类别只记一次，重复提交仍返回 {"recorded":true}。记录在 lesson_issue 审计中；当前提供累计统计，没有工单关闭流程。

## 兼容接口

GET /course-offerings/{oid} 的 chapters[].lessons[] 可新增 companion 对象，未选课或无匹配时省略。原编辑器和进度接口保持不变。外部试播不创建新的进度凭据。

POST /learning/courses/{cid}/tutor 的 local 模式对匹配的原始专业导读增加背景、例题及任务，仍使用原资料编号及摘录长度上限。cloud 模式不附加本包正文。原题库和学习规划接口不变。

## 1.2.7 只读字段（含沿用字段）

旧字段保留。课时对象来自 docs/curriculum/companion.json，以 skill 为键，进程缓存一次，替换文件后须重启服务。无新网络端点，无数据库升级。不要依赖数组位置关联知识点。

|字段|类型|用途|
|---|---|---|
|editionBatch|整数 1 到 4|1.2.6 交付批次。旧 batch 仍指历史批次|
|guide|字符串|概念辨析、解题步骤与实践预判|
|challenge、reason|字符串|迁移题与参考推理|
|workshop、review|字符串|情境演练和自查说明，本版自查与迁移题解析分开|
|lab|字符串|在原综合案例后加入进阶任务。solution 主要解释原案例|
|video.tip|可选字符串|观看重点以及视频未覆盖的部分|
|video.scope|可选字符串|取值「拓展参考」时仅辅助学习。缺省时按分集参考显示|
|video.probe|可选字符串|历史试播状态。「原站观看」只显示外链。状态不保证当前可用性|

没有 video 时仍显示讲义。旧课时包缺少新增字段时页面按条件渲染。播放器在手动试播后才加载第三方页面。打开原站会与第三方建立网络连接。反馈仍使用既有分类。题库、云端请求、密钥存储均未修改。管理清单按资源包计数，非逐门已发布课程的实时可用性监控。

### 联调顺序

在测试库创建管理员后导入专业目录，以管理员取得 supplements，选一个课程暂停再恢复，以教师身份请求同一路径应被拒绝。用学生已选课的实际开课编号查课程详情，比对课时标识、进度、challenge 和 video.p。暂停时重新请求，companion 不应出现。恢复后原进度不应丢失。测试反馈用实际的开课和课时标识，不能用知识点编号替代。

## 本次扩展
均为兼容旧包的可选字段。qualityBatch 为整数，取值 1 至 4。hint 为基础题提示，extension 为课程进阶案例参考，deliverable 为提交要求，均为文本。video.pending 为布尔值，true 表示需要人工复核内容相关性。它与 probe 播放记录相互独立，管理页筛选只影响当前列表。second 对象含 title、url 和可选 tip，使用原站链接。second 不额外创建视频进度或反馈类型。原有外链和课时完成逻辑沿用。
