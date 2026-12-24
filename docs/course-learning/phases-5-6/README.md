# 知行课程学习第五、六阶段｜增量合并手册

2026-12-24 · [接口说明](API.md) · [OpenAPI](openapi.json) · [测试记录](TESTS.md) · [四处改动补丁](integration.patch)

**前置版本**为已合入课程学习第一至四阶段的分支。当前目录没有 Git 元数据，未确认团队远端版本。四处补丁依据本地开发前副本生成，三个前四阶段文件的基线与第一至四阶段增量包核对过。工程目标服务使用本地已有版本。已经接入此次代码的工作区无需重复打补丁。

## 实际使用

1. 教师在课程管理中选择基础课程，在课时设计里展开「关联知识点」并勾选知识点。已发布课程若缺少绑定，沿用复制开课流程补齐后重新发布。独立课程仍支持视频、讲义和进度建议。
2. 管理员在原课程知识库维护对应知识点的已发布试题和正式校级正文。初测需要选择题，重测要留未见题。AI 辅导需要正式关联且可检索的当前正文。班级上传的附件不会自动成为全校题库或云端依据。
3. 学生在「课程学习 → 我的课程 → 开始学习／继续学习」打开课时，下方出现「课时学习助手」。教师预览、尚未选课或已归档的学生不挂载助手。
4. 「课时测验」选择练习、初测或重测，勾选本节可用知识点，每点 1–5 题。暂存后可从记录恢复。交卷后查看得分、参考答案及解释。切换课时会提醒未暂存的作答，退出课程页面前请主动暂存。
5. 「AI 答疑」可直接提问，也可从已交卷题目进入。默认本地引导。选择云端需同意本次发送且管理员已配置合格模型和可发送正文。未交卷时对应知识点暂停辅导。课程视频本身不做自动转写、问答或上传。
6. 「学习规划」按最近错题、未学必修和待验证课时给出入口。使用已交初测，填写目标名称、截止日期和每周分钟，创建个人目标并申请第一份本地候选。展开并核对后点「保存学习路径」。目标也可在原「目标与诊断」「学习路径与重规划」管理。
7. 后续有两种更新方式。未启用自动重规划时，交卷前可以选择本次额外申请候选的目标。已有生效路径时，可通过原规划工具栏开启自动重规划，后台根据新增测验证据及原有条件检查是否生成候选。学生始终可以确认或拒绝候选。已开启云端自动模式的账号沿用其设置，部署时请说明新增的测验证据触发条件。

## 设计和边界

- 复用原题库、选项快照、暂存、判分、知识评价和证据去重。试卷仍归属个人与基础课程。不同班级开课若使用同一基础课程和相同知识点，学生可看到本人相关试卷。课时进度独立，教师学情仍按前四阶段的课时完成口径，不增加个人答疑或试卷可见范围。
- 复用 LearningTutor 以及原有模型准入、引用校验、本人历史和未交卷限制。辅导材料范围与原校级知识库一致，未经授权的班级附件不能直接供云端使用。项目型课程只开放辅助练习。
- 复用 LearningReplanning、DailyStudy 与目标和路径服务。建议在进入课时、完成课时、提交测验和手动刷新时重新取数，不单独建建议表。课时完成不等于通过测验，不凭播放位置伪造学习时长、掌握证据或每日打卡。
- 初测目标使用现有服务推导先修与预算，初测和先修合计超过原限制时需拆分。课程后台从原评测证据账本识别新证据，未选课、已退班、开课已归档、目标不涉及该知识点时不触发新增分支。相同基础课另有有效选课时仍可能符合条件。
- 自动生成需要原应用启动时的后台工作线程。已有进行中的规划、未完成的当日学习记录、无待学内容、过期候选或缺少材料均可能影响结果，按原规划组件提示处理。目标独立于开课，退出课程不删除个人目标。
- **不增加数据库迁移、表、运行依赖、环境变量或额外服务**。继续使用前四阶段六张表以及现有测验、资料、目标和路径表。新增接口只有一条，旧路由签名不变。

## 文件明细

增量包的 files/ 包含以下八个新增文件，路径相对仓库根目录。

| 文件 | 职责 |
| --- | --- |
| backend/app/services/offering_guide.py | 按在读课时查询当前知识点、题卷、资料资格、目标与建议。new_course_evidence 校验后台触发条件 |
| frontend/src/offerings/StudyGuide.tsx | 学习助手、知识点状态、答疑、个人目标创建和路径组件接入 |
| frontend/src/offerings/LessonQuiz.tsx | 题量预检、组卷、暂存、恢复、交卷、题解和选择交卷后操作 |
| frontend/src/offerings/guide.ts | 类型、阶段名称及首次规划或重规划选择 |
| frontend/src/offerings/study-guide.css | 限定在 .offerings .og 内的布局与移动样式 |
| backend/tests/offering_guide_fixture.py | 隔离测试使用的合成课程、知识点和题库 |
| backend/tests/test_offering_guide.py | API、辅导、证据、个人路径与自动重规划集成测试 |
| frontend/tests/offering-guide.mjs | 实际浏览器端到端脚本，通过下方 Python 入口启动 |

以下四个已有文件仅提供统一差异补丁，避免覆盖队友修改。前三个为业务文件，最后一个为测试工具。

| 文件 | 手工合并位置 | 保留内容 |
| --- | --- | --- |
| backend/app/api/course_offerings.py | 文件末尾加入 study_guide 路由，复用 authenticated、role、transaction、lesson_access | 不重复注册 router，保留原权限 |
| backend/app/services/engineering_goals.py | auto_replan_once 中原预算无变化且无用时偏差时的 continue 改为再检查 new_course_evidence | 保留原排队、当日学习、事件指纹、幂等、用户引擎设置和审计 |
| frontend/src/offerings/Player.tsx | 导入 StudyGuide，增加 quizDirty 引用及切换提示，在 oc-split 内播放区后按 canStudy 挂载，key 使用课时 ID | 保留原视频保存队列、权限、播放进度及目录 |
| backend/tests/run_offerings_browser.py | 新增 --guide 模式、临时管理员和测试内容，选择浏览器脚本 | 默认参数仍执行前四阶段验收 |

原有 main.py、main.tsx、LearningTutor.tsx、LearningReplanning.tsx、CoursePlanning.tsx、learning_catalog.py、tutor.py、视频播放器底层及数据库历史迁移本次没有整体替换。课程目标表单在助手中单独实现，使用原课程目标接口，避免在课时内重复加载整门基础课的管理和覆盖率面板。

## 团队合并步骤

1. 在团队最新且已合入前四阶段的分支上检查 git status，保留队友工作。尚未合入前四阶段时，先依照原包完成开课模块集成，确认 #offerings、course_offerings 六张相关表和前四阶段测试可用。
2. 解压到仓库外，先对照同名文件、已有路由以及工程目标服务。示例为 PowerShell，工作目录为团队仓库根目录。

```powershell
git status --short
git switch -c feature/course-learning-5-6
git grep -n -E 'study-guide|new_course_evidence|auto_replan_once|class Paper|function LearningTutor|function LearningReplanning'
```

3. 把包中 files/backend 和 files/frontend 的内容按相对路径合并。将 docs/course-learning/phases-5-6 放在仓库同名目录。不得将 files 本身作为仓库顶层模块。SHA256SUMS.txt 可用于核对解压内容。
4. 先检查补丁，成功后再应用。冲突时保留团队文件，按上一节位置和补丁逐段合并。此包不修改 main 入口，无需重复应用前四阶段 entrypoints.patch。

```powershell
git apply --check docs/course-learning/phases-5-6/integration.patch
if ($LASTEXITCODE -eq 0) { git apply docs/course-learning/phases-5-6/integration.patch }
git diff --check
git status --short
```

特别核对后台任务分支。原先「用时无偏差且预算版本不变」直接跳过，现改为下列逻辑。若队友调整了该条件，将新证据作为另一种可触发原因，其他保护条件继续生效。

```python
if not time_variance(db,ctx['student_id'],active) and snapshot.get('version')==budget['version']:
    from app.services.offering_guide import new_course_evidence
    if not new_course_evidence(db,ctx,active):
        continue
```

5. 对照[接口说明](API.md)检查课程目标 proposal_id 规则、证据来源和原组件 props 是否已被团队改名。确认 SQLite 支持现有 json_each 查询。使用[测试记录](TESTS.md)的命令跑隔离回归和浏览器验收。前端依赖沿用原项目；生产构建可在 frontend 目录执行 npm run build，或使用测试记录里的 Node 命令。
6. 后端及后台线程先升级，再发布同一次构建的前端资源并重启本地服务。现有前四阶段数据库无须单独升级。本机已更新 dist，团队需从合并后源码重建。不要提交 dist、node_modules、.venv、数据库、账号或本机日志。
7. 验收时至少准备一个课时已绑知识点、对应初测和练习均有题、校级正文已发布且已关联的案例。若学习助手提示缺少绑定，先查资料和题库，不要重复导入迁移。

## 回退

优先回退前端构建，再撤销 engineering_goals.py 的新增触发条件、课时查询路由、播放器和测试入口改动，最后移除本次新增文件并重启服务。若有并行修改应按差异手工恢复。补丁完全未变时可先 git apply --reverse --check 检查。无需降级数据库。正式保存的试卷、证据、目标、自动重规划偏好、候选与已确认路径均属于旧系统，回退代码不会删除它们或撤销已确认的学习计划。需要停止后台规划时由学生在原路径页关闭对应目标开关。

