# 知行 1.2.3 合并说明

基于本地 1.2.2（即 1.2.1 提交 d8f86bad0103a6549f23fcbf2257f5940dd63484 加 MOOC-1.2.2.patch），选择性引入队友 [c3ecf77](https://github.com/TIAN-lab300/my-github/commit/c3ecf777a6d78b2408289b6723cbaec99d465abc) 的 JSON。不要把本补丁直接用在未整合 MOOC 的分支。在工作区干净的集成分支执行，路径按实际解压位置修改。已是 1.2.2 时跳过 MOOC 两条命令。补丁中带答案，不得放到前端 public 或 dist。

~~~powershell
git status --short
git switch -c integration/practice-123
git apply --check D:/merge/MOOC-1.2.2.patch
git apply --index D:/merge/MOOC-1.2.2.patch
git apply --check --whitespace=error D:/merge/Practice.patch
git apply --index D:/merge/Practice.patch
git diff --cached --check
git diff --cached --stat
~~~

若已有同名题包，先对比 TESTS.md 中的摘要，避免重复添加或改动编码。检查失败先处理分支差异，勿强制覆盖。提交后队友直接同步即可。1.2.3 增量 14 个文件，488 行新增、11 行删除，其中原始题包是单行 JSON。

- docs/curriculum/B01-B06.json、scripts/check_practice_pack.py 保存固定来源，后者在当前目录生成 Review.csv。题源说明和复核限制见 TESTS.md。
- backend/app/api/practice_pack.py、main.py、deployment.py、curriculum_catalog.py、question_bank.py 分别完成预检、导入、编辑、审核和发布事务、路由注册、本机目录准备、旧队列隔离及教师选题先筛后限量。
- frontend/src/PracticePack.tsx、main.tsx、QuestionEditor.tsx 增加管理员和授权教师共用面板、选题刷新。无需新建学生端题库。
- scripts/build_desktop.py 复制题包与目录依赖；build_ai_installer.py 更新版本；start-practice.cmd 为独立的可选启动辅助工具，不写入用户环境变量。
- backend/tests/test_practice_pack.py 覆盖真实全量导入、审批、三题型、回滚与本地答疑。原数据库结构不变。安装后管理员显式操作才会导入。

~~~powershell
Set-Location frontend
npm ci
npm run build
Set-Location ../backend
python -m pytest -q tests/test_practice_pack.py tests/test_subjective_question_bank.py tests/test_subjective_task_snapshot.py tests/test_offering_guide.py tests/test_course_offerings.py tests/test_chapter_structure.py tests/test_school_library.py tests/test_cloud_evidence.py tests/test_daily_quiz_repair.py tests/test_mooc_entries.py
Set-Location ..
python scripts/build_ai_installer.py --runtime D:/clean/runtime --ollama D:/clean/local-ai --models D:/clean/models --compiler "D:/Inno Setup 7/ISCC.exe" --payload D:/build/new123
~~~

构建使用干净的 Windows x64 离线资源，payload 目录不能已存在。安装包单独分发。若仅回退应用代码，旧界面可能看见不兼容的候选记录。先备份现状并配套恢复升级前数据库，勿直接删表。
