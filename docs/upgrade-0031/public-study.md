# 公开课拓展

统一安装参见 [升级指南](README.md)。

## 可选导入

要求已有有效 teacher、admin 账号，可用 --teacher 和 --admin 指定用户名。需要对应基础课、知识点与已发布且解析索引完成的校级讲义。空库不能直接导入，缺讲义时业务事务回滚，迁移单独保留。脚本在 import 和 remove 前自动备份 SQLite 到数据目录 upgrade-backups。

```powershell
.venv/Scripts/python.exe scripts/demo_courses.py import
.venv/Scripts/python.exe scripts/demo_courses.py verify
```

固定 public-demo-v1- 前缀，重复导入复核已有课程，不覆盖。两门校级选修直接在选课中心可见。教师为知行 · 公开课体验班生成邀请码，学生加入后在我的课程查看 Python 必修，在选课中心选择数据结构考前强化。Python 后三节只作拓展。数据结构讲义有待审核标记，正式教学前需要复核。

## 改动及接口

- 0051 新增 lesson_extensions 保存课时与有序链接，extension_visits 按学生、课时、链接记录首次访问及首次自报完成。无视频托管，不计学时或成绩。
- backend/app/services/course_offerings.py 校验和读写大纲。API 前缀 /api/v1/course-offerings，沿用登录鉴权。POST 创建和 PUT 修改草稿时 chapters[].lessons[].extensions 为有序字符串数组，例如 ["h0"]，默认空，最多 10 项，重复或未知键返回 422。详情给管理者和已选学生返回 extensions 及 public_links，后者含 link_key、title、source、url、visited_at、finished_at。未选学生隐藏链接。
- backend/app/api/course_offerings.py 新增 GET /public/catalog，教师及管理员获取按键索引的名称、来源、网址。PUT /{oid}/lessons/{lid}/extensions/{key}?state=visited 或 finished，无请求体，仅有学习权限的学生可用。返回 visited_at 和 finished_at，重复调用保留首次时间，未访问先完成返回 409，角色错误 403，越权班级或未绑定键 404。
- frontend/src/offerings 下 model.ts 扩展类型，CourseEditor 使用 PublicLinks.tsx 的选择器，Player 使用同一文件的原站跳转与标记按钮。外站登录、地区和开课状态由平台控制。维护配置时保留已使用的键。

