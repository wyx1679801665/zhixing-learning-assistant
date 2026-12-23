# 知行课程学习｜第一至六阶段一次合并

[下载完整补丁](https://github.com/wyx1679801665/zhixing-learning-assistant/raw/5a8369ee28661e2ff318d750539008f8719596f8/delivery/course-learning/course-learning.patch) · 2026-12-24

此分支是交付载体。请在团队的完整知行源码仓库应用补丁。直接合并此交付分支只会得到说明和补丁。这里的 main 及 codex/cloud-planning-handoff 缺少原有辅导、重规划组件和 0049 迁移，不适合作为应用基线。

## 适用范围

适合尚未合入任何课程学习阶段的完整项目。已合入前四阶段请使用原第五六阶段增量包，已完成六阶段则无需再应用。基于本地 2026-12-08 源码快照，未对团队最新分支作兼容性承诺。

共 33 个路径，新增 21 份源码、测试与迁移文件，9 份文档及接口定义，修改 3 个共享文件。包括教师开课、学生选课、视频和讲义、进度与学情、测验与辅导、目标与重规划。无用户数据库、实际教学文件、密钥、构建产物或依赖目录。

## 一次更新（PowerShell）

先在 GitHub 登录后下载原始文件到下载目录，保留文件名 course-learning.patch。在团队仓库根目录执行。确保已有工作已提交或另行保存。若存在同名功能或迁移分叉，先协调保留双方改动。

```powershell
$patch = Join-Path $HOME 'Downloads/course-learning.patch'
if ((Get-FileHash -LiteralPath $patch -Algorithm SHA256).Hash -ne 'e60aa1bb8d4b43ee22ecf92f6d971009e6a25b8c6c25a27c5c9c77de990073e9') { throw '请重新下载原始文件' }
if (git status --porcelain) { throw '请先保存工作区改动' }
foreach ($f in @('backend/migrations/versions/0049_diagnostic_candidates.py','backend/app/api/tutor.py','frontend/src/LearningTutor.tsx','frontend/src/LearningReplanning.tsx')) {
  if (!(Test-Path -LiteralPath $f)) { throw "缺少基线文件 $f" }
}
git switch -c feature/course-learning-all
if ($LASTEXITCODE) { throw '请检查分支' }
git apply --check --whitespace=nowarn $patch
if ($LASTEXITCODE) { throw '基线不匹配，请检查差异，不要强行覆盖' }
git apply --index --whitespace=nowarn $patch
if ($LASTEXITCODE) { throw '应用失败，请检查工作区和索引' }
git diff --cached --stat
```

检查冲突重点为 backend/app/main.py 的路由注册、frontend/src/main.tsx 的导航与班级入口、backend/app/services/engineering_goals.py 的自动重规划条件。补丁保留原文件末尾空行。文档中的旧分阶段补丁仅供历史参考，无需再次应用。

## 合并后验证

```powershell
$env:PYTHONUTF8='1'
$env:PYTHONPATH="$PWD;$PWD\backend"
Push-Location backend
..\.venv\Scripts\python.exe -m alembic heads
..\.venv\Scripts\python.exe -m pytest -q tests/test_course_offerings.py tests/test_offering_guide.py
Pop-Location
.\.venv\Scripts\python.exe backend/tests/run_offerings_browser.py
.\.venv\Scripts\python.exe backend/tests/run_offerings_browser.py --guide
Push-Location frontend
node node_modules/typescript/bin/tsc --noEmit
if ($LASTEXITCODE -eq 0) { node node_modules/vite/bin/vite.js build --emptyOutDir=false }
Pop-Location
```

唯一新增迁移 0050_offerings 接在 0049 后，新增六表。若出现多个 head，停止部署，按团队迁移规则合并。先备份、验证数据库副本，确保只有一个迁移头再升级。正常启动本地版时由原启动器执行迁移。确认测试和差异后提交本次暂存内容，向团队目标分支提 PR。回退优先恢复兼容版本并保留数据，降级会删除新增表。

## 验收与资料

整合补丁已在三个开发前共享文件副本上检查并应用，33 个路径与本地最终文件按 LF 比对一致。此前同一功能版本的针对性测试 41 项通过，两套浏览器流程通过。全量回归 771 通过、20 失败、3 收集错误，未通过项均在前四阶段基线复现。云端模型使用模拟响应，未验证实际外部服务。教师需关联基础课程及知识点，管理员需准备正式题库和校级正文。自动重规划生成候选，学生确认后才替换当前路径。

应用后在 docs/course-learning 下查阅 integration.md、openapi.json、tests.md 及 phases-5-6 下的 README.md、API.md、openapi.json、TESTS.md。两部分文档中的旧交付包说明以本页为准。
