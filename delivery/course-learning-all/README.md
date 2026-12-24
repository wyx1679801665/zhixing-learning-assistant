# 知行课程学习 1–7 阶段及公开课拓展 · 一次更新

[下载合并包 ZIP](https://github.com/wyx1679801665/zhixing-learning-assistant/raw/delivery/course-learning-1-7-20261224/delivery/course-learning-all/course-learning-all.zip) · [查看源码](files/) · [接口总表](openapi-0052.json) · [视频实播记录](video-sources.md)

本目录是交付包。请在队友的完整知行源码仓库应用一次补丁。直接合并本交付分支只会添加 delivery 文件，不会升级应用。发布时 GitHub main 的最新迁移为 0031，缺少完整 0049 基线及 LearningTutor、LearningReplanning 等依赖。不要跳过中间迁移或仅复制这几个文件。拿到完整团队基线后再更新。

## 第一步 · 选择起点

| 已有课程代码 | 自动选择 | 一次应用后的版本 |
|---|---|---|
| 完整 0049 项目，未合入课程学习 | course-learning-all.patch | 全部 1–7、公开课拓展和 0052 |
| 1–6 全部完成，含 offering_guide.py 和 0050 | from-0050.patch | 补齐公开课拓展、第七阶段 |
| 已完成 1–6 和公开课拓展 0051 | from-0051.patch | 补齐第七阶段 |

三个补丁互斥。仅合入前四阶段的项目需先补第五、六阶段，或改用尚未合入课程模块的完整 0049 分支。团队有自定义迁移头、正在编辑的草稿或未提交改动时，先协调迁移分支并保留本地工作。

## 第二步 · 应用代码

停服，备份实际数据目录、文件、密钥及旧构建。将 ZIP 解压到仓库外，进入团队仓库根目录。PowerShell 中按实际位置设置 $pkg。检查失败时停止，不要强制覆盖。脚本只预检或暂存代码，不会改数据库、推送或提交。

~~~powershell
$pkg = Join-Path $HOME 'Downloads\course-learning-all'
git status --short
git switch -c integrate/course-learning-7
& "$pkg\Apply-Courses.ps1"
& "$pkg\Apply-Courses.ps1" -Apply
git diff --cached --stat
~~~

如果系统限制脚本运行，可手动按上表选择**一个**补丁，核对 checksums.json 后执行以下命令。已用脚本应用的跳过。

~~~powershell
$patch = Join-Path $pkg 'course-learning-all.patch'
Get-FileHash -LiteralPath $patch -Algorithm SHA256
git apply --index --check --whitespace=nowarn $patch
if ($LASTEXITCODE -eq 0) { git apply --index --whitespace=nowarn $patch }
~~~

完整补丁包含 48 个路径，44 个新增、4 个修改。冲突时对照 [文件指纹](manifest.tsv) 和 files/ 手工合并，特别注意 backend/app/main.py 注册课程路由、backend/app/services/engineering_goals.py 的自动重规划条件、frontend/src/main.tsx 导航及班级入口、frontend/src/LearningTutor.tsx 可选时间点上下文。保留队友的其他修改。已合入部分阶段的项目还要核对课程模块内部差异。不要将 files/ 整体覆盖项目。

## 第三步 · 升级、测试与构建

在 Windows 项目根目录使用现有 .venv、前端依赖及完整数据副本。以下默认 backend/data，请按实际部署位置修改。缺前端依赖时先在 frontend 运行 npm ci。每条命令成功再继续。确认 Alembic 只有 0052_course_video 一个 head。若出现多个 head 先处理迁移分支，不能直接 stamp。

~~~powershell
$env:PYTHONUTF8='1'
$env:PYTHONPATH="$PWD;$PWD\backend"
$env:ZHIXING_DATA="$PWD\backend\data"
Push-Location backend
..\.venv\Scripts\python.exe -m alembic current
..\.venv\Scripts\python.exe -m alembic heads
..\.venv\Scripts\python.exe -m alembic upgrade 0052_course_video
..\.venv\Scripts\python.exe -m alembic current
..\.venv\Scripts\python.exe -m pytest -q tests/test_course_offerings.py tests/test_offering_guide.py tests/test_public_extensions.py tests/test_course_video.py
Pop-Location
Push-Location frontend
node node_modules/typescript/bin/tsc --noEmit
node node_modules/vite/bin/vite.js build --emptyOutDir=false
Pop-Location
.\.venv\Scripts\python.exe scripts/run.py --check
~~~

完整迁移链为 0049 → 0050_offerings → 0051_public_study → 0052_course_video。发布时一起更新后端、迁移、public_courses.json 和新 frontend/dist，刷新旧页面，避免旧编辑器丢弃新字段。数据库实际版本以 alembic current 为准。验证后在团队分支提交代码并向团队目标分支发 PR。

## 第四步 · 可选体验数据与启动

正式部署可以跳过样例导入。导入依赖有效教师和管理员账号、匹配的基础课程、知识点及已发布并完成索引的校级讲义。空库无法自动生成这些教学资料。已有四门公开课的机器跳过前两条。账号名不同时给 demo_courses.py 传 --teacher 和 --admin。两个导入脚本分别提交，可重复运行，不自动为学生选课。

~~~powershell
.\.venv\Scripts\python.exe scripts/demo_courses.py import
.\.venv\Scripts\python.exe scripts/demo_courses.py verify
.\.venv\Scripts\python.exe scripts/seed_course_videos.py import
.\.venv\Scripts\python.exe scripts/seed_course_videos.py verify
.\知行启动.exe
~~~

学生进入课程学习 → 选课中心 → 数据结构与算法基础 → 加入学习 → 算法复杂度。可切换两个中文视频并阅读讲义。班级课程通过教师创建的邀请码加入体验班。4 门课程、30 课时、57 个拓展关联、39 个视频关联共用 34 个公开分集。第三方视频只记录打开与手动完成，需联网。没有打包真实数据、第三方教学视频、密码、模型、依赖或启动器。

## 验证范围和回退

- 本次在隔离目录按三种代码起点运行 Apply-Courses.ps1 -Apply，最终 48 个文件逐个比对一致。基线依据本地快照和三份历史补丁反向重建，未在队友未公开的修改上测试。
- 临时 SQLite 实测 0049 → 0052 → 0049 → 0052，各次完整性和外键检查通过。课程专项 14 通过、1 跳过（仅适用旧迁移头的测试）。TypeScript 与 Vite 生产构建通过。此次未重跑全仓测试。前六阶段历史全仓回归曾有 20 项失败和 3 项收集错误，历史记录显示均在开发前基线复现。
- 重新运行下列三条 Playwright 流程均通过，使用隔离师生账号及 Edge。覆盖本地 WebM 续播、测验与学习规划、时间点引用、站内点击播放两段公开课、移动布局与学情。完整分集短时抽测记录见 video-sources.md，来自第七阶段验收，未逐节看完。最后一条可联网重新检查全部分集。

~~~powershell
.\.venv\Scripts\python.exe backend/tests/run_offerings_browser.py
.\.venv\Scripts\python.exe backend/tests/run_offerings_browser.py --guide
.\.venv\Scripts\python.exe backend/tests/run_offerings_browser.py --video
node frontend/tests/video-sources.mjs
~~~

回退先停服、备份更新后数据库及文件。优先恢复匹配的旧代码、构建和升级前备份，注意会丢失后续新增记录。仅需清理无人使用的样例时，先执行 seed_course_videos.py remove 再执行 demo_courses.py remove，已有记录的课程保留并归档。若必须保留同期其他业务写入，在副本上先导出课程记录并确认允许删除新表，再按起点降级到 0051_public_study、0050_offerings 或 0049，随后回退对应代码提交，重新构建。不要在生产库直接试验降级。

## 接口和分阶段资料

[当前课程 OpenAPI](openapi-0052.json) 从 0052 的课程路由生成，含 16 个路径。动态响应及复用的资源、测验、辅导和目标接口参见下表。历史分阶段文档中的补丁、版本号和合并步骤以本页为准。

| 模块 | 资料 |
|---|---|
| 开课、选课、资源、进度和学情 | [基础接口](files/docs/course-learning/integration.md) · [修改记录](files/docs/course-learning/changes/2026-12-23-phases-1-4.md) |
| 测验、AI 答疑和学习规划 | [接口](files/docs/course-learning/phases-5-6/API.md) · [测试](files/docs/course-learning/phases-5-6/TESTS.md) |
| 公开课拓展 | [目录、资料关联与访问记录](public-study.md) |
| 第七阶段 | [视频接口和示例](video-api.md) · [修改及验证记录](video-changes.md) · [分集清单](video-sources.md) |
