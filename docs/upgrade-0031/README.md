# 知行统一升级指南

基线为 GitHub main 的 `0c29d336c68e56d7baf6ba919d77d3e96dd299e3`，数据库目标为 `0053_unified`。本次已包含课程 1–7 阶段和公开课，不要再叠加旧补丁或 delivery 分支。数据库版本相同并不能证明源码相同。

## 先准备可恢复的副本

1. 停止网页服务、桌面启动器和后台写入。记录当前 Git 提交、环境变量、实际数据目录及模型位置。默认数据在 backend/data，设置了 ZHIXING_DATA 时以它为准。
2. 将整份数据目录、上传文件、本地配置与密钥复制到项目外的安全位置。保留旧程序及虚拟环境。先在副本上演练。不要共享数据库、密钥、模型或个人文件。
3. 运行 git status，先在个人分支提交或保存工作。两种更新方式只选一种。

## 方式一　同步 GitHub

在干净仓库根目录执行。已有个人提交时在个人分支合并 origin/main，手工处理冲突并回归。快速前进失败时保留个人历史。

```powershell
git fetch origin
git switch main
git pull --ff-only origin main
```

## 方式二　离线补丁

解压 ZIP 到项目外，例如 D:\handoff。对照 SHA256SUMS 校验补丁。使用完整 Git 基线，补丁包括全部改动及文档，排除交付 ZIP 自身。files 是逐文件对照副本，避免整目录覆盖。

```powershell
git switch -c integrate-0053 0c29d336c68e56d7baf6ba919d77d3e96dd299e3
git apply --check --index --whitespace=nowarn D:\handoff\upgrade.patch
git apply --index --whitespace=nowarn D:\handoff\upgrade.patch
git diff --cached --stat
git commit -m "Integrate Zhixing through 0053"
```

检查不通过则停止应用，确认基线、换行和本地改动。与队友分支合并时重点核对 backend/app/api/goals.py、services/planning.py、课程目录、题库、前端入口及路由。已有本地同号迁移文件的分支应对照统一版迁移目录，保留队友额外业务，禁止同时加载两套同号脚本。遇到未知迁移或多头先在副本上解决，不要手动改版本表、stamp 或删表。

## 构建与迁移

Windows PowerShell，测试环境 Python 3.12、Node 24。已有匹配的 .venv 可跳过创建。逐条确认成功再继续。确保数据目录指向演练副本。首次空库需要初始化账号时运行 scripts/init.ps1，隔离演示环境可使用 -Demo。已有数据直接走启动检查。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
Push-Location frontend
npm ci
npm run build
Pop-Location
.\.venv\Scripts\python.exe scripts/run.py --check
.\.venv\Scripts\python.exe scripts/run.py --open-browser
```

**--check 会迁移数据库**。启动脚本检查唯一迁移头，旧库升级前在数据目录 upgrade-backups 下自动备份。保留独立备份，预留磁盘空间。核对输出 code_root、data_root、migration_head 和 /api/v1/health，确认数据库与文件检查正常。默认地址 http://127.0.0.1:8000 。已有知行启动.exe 时核对它指向的项目目录和启动脚本，本次不分发或替换 EXE。

## 迁移与代码变更

| 范围 | 更新及验收重点 |
|---|---|
| 0029–0031 | 保留 main 的课程审核员、工程提交及评审、发现草稿。两条历史中相同编号对应不同表，0031_unify 补齐本地答疑、交付、课程对象版本和知识点别名。部分表组残缺会中止 |
| 0032–0035 | 课程证据、个人学习时间、档案详情、班级画像分享。核对历史数据及可见范围 |
| 0036–0039 | 填空题、每日学习、共享知识、内容缺口。核对提交、打卡与缺口提示 |
| 0040–0044 | 补充内容审核和发布、规划运行编号、补充包、观测排除。核对审核权限与重规划 |
| 0045–0049 | 开放题评分标准绑定、审核和成绩，诊断准备与候选题。核对复核和诊断后规划 |
| 0050_offerings | 教师设计章节课时、班级发布、学生选修、资料学习与报表，衔接诊断测验、AI 答疑和规划 |
| 0051_public_study | 公开课拓展与访问、自报完成。独立于视频播放进度 |
| 0052_course_video | 多视频、字幕、检查点、续播及教师视频报表 |
| 0053_unified | 为已越过 0031 的本地历史补齐 main 专有表，保留已有内容。回滚采用完整恢复 |

实现分布在 backend/migrations/versions、backend/app/api、backend/app/services、frontend/src 及 frontend/src/offerings。详细索引见 [接口说明](API.md)、[回归记录](TESTS.md)、[课程设计](../course-learning/README.md)、[公开课](public-study.md)、[视频改动](video-changes.md)、[视频来源](video-sources.md)。旧阶段文档中的独立补丁和迁移头仅供追溯。

## 可选演示与验收

演示数据依赖已发布且完成解析索引的校级讲义、课程知识点和对应账号，详见公开课说明。空库可先由教师自行创建、发布课程。已有条件的演练库可按顺序执行以下命令，脚本只写入课程及引用，不打包第三方视频。

```powershell
.\.venv\Scripts\python.exe scripts/demo_courses.py import
.\.venv\Scripts\python.exe scripts/demo_courses.py verify
.\.venv\Scripts\python.exe scripts/seed_course_videos.py import
.\.venv\Scripts\python.exe scripts/seed_course_videos.py verify
```

教师创建草稿、绑定班级和视频并发布。学生加入班级、选课、观看后刷新续播、提交测验、查看答疑引用并预览规划。教师检查报表。再用未选学生验证访问限制。第三方播放受网络、地区及平台策略影响。

## 回滚

停止程序，保留失败目录与日志，恢复原提交、旧前端构建和原依赖。将完整备份恢复至独立空目录，指回原配置与数据位置，确保没有混入新版 WAL 文件。启动旧版核对版本、账号、课程、附件及进度。升级后新增记录需另行核对，避免仅回退代码后打开新版数据库。
