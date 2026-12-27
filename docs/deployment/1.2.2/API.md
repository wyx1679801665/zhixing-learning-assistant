# 知行 1.2.2 接口与数据说明

未新增 HTTP 路由、数据库迁移、模型调用或鉴权方式。沿用登录会话，服务端继续校验角色和课程权限。下列相对路径统一以 /api/v1 为前缀。

|方法与路径|本次使用方式|
|---|---|
|GET /curriculum/catalog|读取 courses 和各课程的 external_courses。旧实例可能未建链接索引，前端按 id 补充内置资源。|
|GET /learning/courses/{id}|使用 skills、chapter_structure.chapters 与章节 skill_ids。无章节时展示课程知识点。|
|GET /learning/courses/{id}/assessment-readiness?phase=practice&kind=all|按当前测验阶段、题型获取 skills[].available_count。切换设置重新加载。|
|POST /learning/assessments|沿用原表单提交 course_id、skill_ids、phase、kind、per_skill。跳转按钮只改选择，不提交试卷。每点 1 至 5 题，本入口最多选 30 点。|
|GET /course-offerings/catalog|教师或管理员加载关联课程，带 course_id 查询对应知识点。|
|GET /course-offerings/{id}|课时学习依据已有 course_id、chapters、lessons、public_links 匹配。自带拓展资源不写入教师配置，不改课程版本。|
|POST /learning/courses/{id}/tutor|沿用原答疑授权与引用校验，MOOC 链接不作为已阅读的正文，不发送视频内容或观看记录。|

## 资源契约

docs/curriculum/mooc-course-links.json 含 checked_at、verification、courses。每条记录包含 course_id、title、school、url、note，条目 checked_at 优先，缺省回退文件日期。后端 course_links() 对域名、HTTPS、/course/ 路径和同课程重复链接做校验。保留队友原有核对日期，本轮独立核查另见 LINKS.md。

专业课程页按课程编号加载清单，同 URL 合并，优先已有接口条目。课时资料区排除已经在本节 public_links 的 URL。只有原站窗口按钮触发 iframe，原站自行管理登录与播放权限。新入口不写入点击、时长、观看完成或学分；原课时视频和已配置拓展资料的历史规则不变。没有匹配时专业课程页可按名称搜索中国大学 MOOC。

章节变更只更新知识点范围，不控制跨站播放器。只有学生显示随堂练习入口。预选范围会替换此前选中的知识点，按原知识点顺序取题量充足项。正式题库为空或审核未完成时不能保证可练。

## 可选维护工具

scripts/import_mooc_catalog.py 使用安装版 Python，按当前用户选择数据目录并获取服务锁，调用本机应用的 /auth/login、/auth/logout，要求管理员已完成首次改密；随后复用 public_catalog.import_catalog()。不开放外网接口。依赖仓库中既有的 bit-cs-all-years-draft.json 和 public-sources-catalog.json。导入后保留现有课程、跳过未变更的来源，资料变更时拒绝静默覆盖。
