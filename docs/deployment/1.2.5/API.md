# 1.2.5 接口说明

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
