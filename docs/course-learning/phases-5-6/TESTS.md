# 第五、六阶段测试与验收记录

2026-12-24 · Windows、Python 3.12、Node 24、Vite 8、Edge 无头模式。使用隔离 SQLite、临时测试账号和合成资料，未连接真实云端模型或修改实际用户库。

## 结果与覆盖

| 检查 | 结果 |
| --- | --- |
| 最终针对性回归 | 41 passed，63.61 秒。覆盖下列 6 个新增场景、前四阶段开课及原选项顺序、规划可用性、私人资料重规划和章节测试 |
| 新版浏览器流程 | 通过。真实后端、临时生产构建，校级开课、选课、暂存刷新恢复、未交卷答疑限制、错题讲解和引文、初测建目标、确认首次路径、交卷申请候选、原路径保留、390 像素布局 |
| 旧版浏览器流程 | 通过。班课编排发布、WebM 播放与断点续播、讲义、完成进度、教师学情及移动宽度 |
| 静态与生产构建 | TypeScript --noEmit、Vite build 通过。Ruff check 覆盖新增后端服务、课时路由、测试数据与 Python 测试入口，均通过。旧工程目标服务仅对变更段进行差异核对和功能验证 |
| 全量后端回归 | 112 个正式测试文件分三组，合计 771 通过、20 失败、3 个文件收集错误。全量运行期间补充了跨课时隔离用例和归档条件断言，最终针对性回归已包含 |
| 基线对照 | 独立副本还原本次改动前的工程目标服务、开课路由及测试入口，去掉本次新增模块。重跑上述 23 项，20 失败、3 收集错误，节点相同 |
| 增量交付 | 三个前四阶段文件与上版增量包基线一致。四文件补丁在基线副本通过 git apply --check 并应用，对照当前源码一致，换行格式统一后比较。未在队友远端分支实际合并 |

## 新增 6 个测试场景

- 课时状态从待学习变为待验证，练习错题进入优先复习，重测答对后解除。验证暂存、交卷、未交卷锁定、用户隔离、撤回后拒绝引用。
- 初测重复创建复用同一目标，首次生成并接受路径，练习重复交卷不重复写入证据。关闭自动时后台不生成，显式申请本地候选后保留原路径。
- 同一流程开启自动重规划，归档开课时不触发，恢复测试夹具的有效开课状态后由原 auto_replan_once 生成一个候选，连续调用去重。使用真实本地规划器。
- 用模拟模型和模拟准入状态测试云端请求约定。未同意时不发请求，已同意时验证已交卷答错上下文和正式引文，虚构引文被拒绝。未测试真实外部服务的网络、费用、模型质量或密钥配置。
- 独立开课、未选和退出后的访问限制、项目类课程仅允许辅助练习。
- 跨课时试卷包含选择与填空题。未交卷时锁定相关知识点，交卷后只显示相关评价，不暴露其他题目。

## 复现命令

在已安装原项目依赖的仓库根目录运行 PowerShell。测试文件通过 backend/tests/conftest.py 和独立浏览器入口创建临时库。浏览器入口自动创建本地临时服务，不要把 mjs 直接用于正式服务器。

```powershell
$env:PYTHONUTF8 = '1'
$env:PYTHONPATH = "$PWD;$PWD\backend"
Push-Location backend
..\.venv\Scripts\python.exe -m pytest -q --tb=short tests/test_offering_guide.py tests/test_course_offerings.py tests/test_option_order.py tests/test_planning_readiness.py tests/test_private_source_replan.py tests/test_chapter_structure.py
Pop-Location
.\.venv\Scripts\python.exe backend/tests/run_offerings_browser.py --guide
.\.venv\Scripts\python.exe backend/tests/run_offerings_browser.py
Push-Location frontend
node node_modules/typescript/bin/tsc --noEmit
if ($LASTEXITCODE -eq 0) { node node_modules/vite/bin/vite.js build --emptyOutDir=false }
Pop-Location
```

Windows 默认使用 Edge。使用已安装的 Chrome 可在该终端设置 $env:OFFERINGS_BROWSER='chrome'。浏览器脚本未启动正式常驻工作线程，因此自动触发由后端集成测试直接调用工作函数验证，浏览器验证手动申请重规划。未做大班并发、真实手机或线上部署演练。

## 全量回归与基线

首次从整个 backend 递归收集误包含先前测试副本，已移出并弃用该次结果。正式运行只选择 backend/tests 的 test*.py，按文件名排序后轮流分成三组。每组独立测试库，汇总结果如下。

| 组 | 通过 | 失败 | 收集错误 |
| --- | ---: | ---: | ---: |
| 0 | 356 | 10 | 1 |
| 1 | 215 | 2 | 1 |
| 2 | 200 | 8 | 1 |

复跑建议显式指定 tests 目录，避免误收集运行数据中的备份。顺序和抽题结果可能造成个别测试不同。

```powershell
Push-Location backend
..\.venv\Scripts\python.exe -m pytest tests -q --tb=short --disable-warnings --continue-on-collection-errors
Pop-Location
```

| 既有文件 | 失败项或缺失模块 |
| --- | --- |
| test_batch4.py | SF-GOAL-02、03、04、06、07 |
| test_batch5.py | SF-PATH-01、02、05、07，SF-REPLAN-07，SF-AI-05、07，test_remaining_work_fits_without_unnecessary_global_fallback，test_membership_change_invalidates_pending_preview |
| test_course_route_preview.py | test_route_catalog_gate_and_identity |
| test_cross_course_daily_schedule.py | test_opposite_diagnoses_schedule_opposite_skills 两个参数组 |
| test_platform.py | test_full_planning_accept_reject_and_stale_preview |
| test_option_order.py | test_path_http_scores_saved_order_and_reopen_keeps_it。全量和基线抽到的选项与断言不一致，本次针对性回归通过 |
| test_topic_curriculum.py | test_reviewed_new_topic_end_to_end。基线独立运行 5 次，3 次通过，2 次出现预期满分但实际为 0 的断言 |
| test_discovery_drafts.py | 缺 app.api.discovery |
| test_p0_engineering_catalog.py | 缺 app.services.p0_engineering_catalog |
| test_project_work.py | 缺 app.services.p0_project_rubric |

此次保留原用例和断言。团队分支若已补全上述模块，请按其基线复测，勿直接跳过失败项。

