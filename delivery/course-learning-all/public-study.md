# 知行公开课拓展增量

适用于已经合并课程学习 1–6 阶段、迁移头为 0050_offerings 的项目。补丁仅含源码和链接配置。请先停止服务、备份整个数据目录并在独立分支操作。若有新迁移头，请先协调 Alembic 分支与脚本版本检查，不要直接覆盖队友代码。

## PowerShell 合并

将压缩包解压至项目根目录的 output/public-study。使用现有虚拟环境和前端依赖。

```powershell
git apply --check output/public-study/public-study.patch
git apply output/public-study/public-study.patch
$env:ZHIXING_DATA="$PWD/backend/data"
$env:PYTHONUTF8=1
Push-Location backend
../.venv/Scripts/python.exe -m alembic upgrade 0051_public_study
Pop-Location
Push-Location frontend
node node_modules/typescript/bin/tsc --noEmit
node node_modules/vite/bin/vite.js build
Pop-Location
```

每步成功后再继续。检查冲突时保留队友修改，按补丁分块合并。仅需功能可到此重启，无需导入样例。部署时随服务一起复制 backend/app/services/public_courses.json，更新后重启。前后端同时更新，旧客户端保存草稿可能清空新增字段。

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

## 验证和回退

在 backend 下运行 ../.venv/Scripts/python.exe -m pytest -q tests/test_public_extensions.py tests/test_course_offerings.py tests/test_offering_guide.py。本次 12 通过，旧 0050 测试因迁移头变化跳过 1 项，另在数据库副本演练 0051 降级再升级、重复导入和清理。前端类型检查与构建通过。人工验收时检查跨班不可见、访问后标记、刷新保留和必学数不变。

仅清理未使用样例可在根目录执行 .venv/Scripts/python.exe scripts/demo_courses.py remove。先检查人工修改，已有选课、进度或访问记录时改用页面归档。有成员或邀请码时保留班级。回退整个功能前停服并另存最新数据，优先恢复匹配的旧代码与导入前备份，注意恢复会丢失备份后新增数据。若需保留其他业务数据，先处理演示课程，在 0051 仍为头时从 backend 执行 ../.venv/Scripts/python.exe -m alembic downgrade 0050_offerings（会删除拓展关联与访问记录），再从根目录执行 git apply -R --check output/public-study/public-study.patch，检查成功后去掉 --check 执行并重新构建。
