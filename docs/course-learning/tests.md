# 验证记录 · 2026-12-23

本机 Windows，Python 3.12.14，Node 24.22.3，Vite 8.3.5，Edge 无头浏览器。使用项目已有依赖。未对运行中的用户库做迁移或写入。测试用账号、上传文件及生成的示例视频仅用于隔离验证。

| 项目 | 实测结果 |
| --- | --- |
| 最终针对性回归 | 20 passed，14.18 秒，含下列 6 个新用例与 14 个既有用例 |
| 数据库 | 夹具从空库升级，新迁移回退到 0049 后旧用户仍在，重新升级到 0050_offerings，完整性和外键检查通过 |
| Python 静态检查 | 5 个新增 Python 文件通过 Ruff check |
| 前端 | TypeScript --noEmit 通过，Vite 生产构建通过，课程 JS 与 CSS 按需加载 |
| 浏览器 | 真实后端与临时构建，教师发布、学生选课、解码 WebM、暂停保存、刷新续播、讲义、完成、移动宽度、学情通过 |
| 入口补丁 | 在本地基线文件副本检查、应用并对照入口结果。尚未在队友最新分支应用 |
| 开发中全量测试 | 763 passed，20 failed，3 errors，414.59 秒。其后新增 3 个用例并调整筛选、编辑与播放器，最终重跑上述针对性回归及浏览器测试 |

## 本次新增用例

1. 班级必修自动加入、新入班、拒绝退课、退班失权、归档、非本人管理拒绝、并发版本冲突、选学不影响完成率。
2. 班级选修、未选时隐藏资源、重复加入、Range 字节范围、退出重选恢复位置、撤回后拒绝读取和写入。
3. 空草稿、跨班绑定、非本人写入、伪造节点事务回滚、校级开课、无班级学生自主选课、正文读取、版本失效。
4. 同内容独立开课、顺序、完成筛选、分页和跨课进度隔离。
5. 迁移回退与重新升级。仅在隔离测试夹具运行，未来 head 改变时需重新核对迁移链。
6. 基础目录、知识点归属、学生访问管理目录被拒、发布前资料撤回。

## 复现

从项目根目录使用 PowerShell。backend/tests/conftest.py 会为 pytest 指定独立目录，浏览器入口自行创建临时目录、本机随机端口和测试账号。不要单独把 mjs 指向工作服务器。Windows 默认使用 Edge，安装了 Chrome 的环境可临时设置 $env:OFFERINGS_BROWSER='chrome'。

```powershell
$env:PYTHONUTF8 = '1'
$env:PYTHONPATH = "$PWD;$PWD\backend"
Push-Location backend
..\.venv\Scripts\python.exe -m pytest -q tests/test_course_offerings.py tests/test_resource_batch.py tests/test_class_supplement.py tests/test_chapter_structure.py --tb=short
Pop-Location
.\.venv\Scripts\python.exe backend/tests/run_offerings_browser.py
Push-Location frontend
node node_modules/typescript/bin/tsc --noEmit
Pop-Location
```

浏览器脚本以 API 登录和建立班级，之后通过页面创建班级选修课、上传两份文件、保存、预览、发布。用浏览器 MediaRecorder 生成短 WebM，播放超过 1 秒后暂停，刷新后校验真实播放位置，再阅读讲义并完成两节，检查教师端 2/2 和未完成名单为 0。移动端检查范围为 390×844 学习页面无横向溢出。未做真机兼容、长视频压力、不同编码组合、实际生产数据迁移和外部服务联调。

## 全量套件的既有问题

第一次直接从 backend 收集时另有 backend.tests 导入路径问题，设置上面的 PYTHONPATH 后消失。以下命令保留其余收集错误并继续运行。请在隔离环境执行，部分既有测试会读取仓库中的课程样例。不要启用 live 模式。

```powershell
Push-Location backend
..\.venv\Scripts\python.exe -m pytest -q --tb=short --disable-warnings --continue-on-collection-errors
Pop-Location
```

在独立副本中去掉新增模块、迁移、测试及后端路由注册，使用相同基础课程样例，按失败节点复跑。相同 20 个用例仍失败，3 个文件仍无法收集。部分旧测试涉及随机题目，不能保证每次断言文本相同。此次未改动这些旧模块和断言。

| 文件 | 失败用例或原因 |
| --- | --- |
| test_batch4.py | SF-GOAL-02、03、04、06、07，目标解析字段或局部变量 |
| test_batch5.py | SF-PATH-01、02、05、07，SF-REPLAN-07，SF-AI-05、07，test_remaining_work_fits_without_unnecessary_global_fallback，test_membership_change_invalidates_pending_preview |
| test_course_route_preview.py | test_route_catalog_gate_and_identity |
| test_cross_course_daily_schedule.py | test_opposite_diagnoses_schedule_opposite_skills 的两个参数组 |
| test_platform.py | test_full_planning_accept_reject_and_stale_preview |
| test_stage3.py | test_save_resume_submit_retest_and_shortage、test_question_exposure_survives_new_goal_and_path |
| test_discovery_drafts.py | 缺 app.api.discovery |
| test_p0_engineering_catalog.py | 缺 app.services.p0_engineering_catalog |
| test_project_work.py | 缺 app.services.p0_project_rubric |

合入团队最新版本后需再次比对其自身基线。如果队友已经补全上述模块，保留队友实现并重新运行。

