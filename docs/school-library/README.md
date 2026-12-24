# 知行全校课程库 · 0054_school

供 GitHub main 提交 `7059c28d859c47ee53230a365bcb049cda79486f` 或内容一致的 0053_unified 项目升级。完整目录树基线为 `c9b2ff69b58c0d6040a0745c699e16304e292cc2`。此次只交付增量，不含用户数据库、附件、模型、密钥、启动器和前端构建产物。

[接口及示例](API.md) · [机器可读接口](openapi.json) · [测试记录](TESTS.md)

## 三端体验顺序

1. 管理员进入「课程与资源 → 全校课程库」。上方是跨负责人目录，下方是本人负责的课程。旧校级课自动登记为 V1，沿用选修范围，默认关闭教师引用。可从已有课程开始，填写学科并勾选「教师可引用」，点击「保存范围」。其他管理员需先接管并填写原因。
2. 教师进入「课程管理 → 全校课程」，预览大纲，选择自己管理的有效班级和必修或选修，点击「引用到班级」。在本人课程中编辑新草稿并发布。引用不复制学生数据，同一版本和同一班级重复引用返回原课程。
3. 教师可在班级课点「提交入库」，在「我的申请」查看审核状态或撤回。仅班级可见的讲义不能提交。先替换为有权全校共享且已发布的材料。课程中至少要有一个必学课时，每节需具备有效的讲义或视频。教师仍需确认视频授权与文字内容适合公开。
4. 管理员进入「入库审核」查看冻结的章节、课时、视频与资源数量，选择退回或通过。通过后生成停招草稿。先设置选课和引用范围，保存后进入编辑器复核、发布。仅启用教师引用即可作为模板，学生不可直接选学。
5. 学生进入「课程学习 → 选课中心」加入全校选修课，班级必修在「我的课程」。继续使用原有视频、阅读、测验、答疑和规划。
6. 改版时从最新版本创建新草稿，再用「预览与版本差异」比较标题、先修、简介、基础课和变化章节。新版发布后旧版停止新增选课及引用，老学生可继续学习。教师可看到本班已引用版本并另建新草稿。归档会关闭旧版学习入口，需保留学习时只取消「开放选课」。
7. 「资源检查」显示未绑定知识点、撤回或失效资料及外部链接。站外视频由负责人打开检查并标记失效、记录复核意见。标记仅用于提醒，不自动封禁外部网址。发布新版可替换链接，修复草稿会移除不可用附件。平台内资源由原授权检查实时阻断。顶部待处理数按在开课程版本去重，统计人工标记和库内资料状态、版本、范围变化。磁盘文件缺失和知识点提示见课时详情。
8. 「学习统计」可选日期区间并导出 JSON。管理员仅见汇总。班级学生明细由原班教师查看。详见接口口径。

## 修改说明

| 文件或模块 | 用途 |
|---|---|
| backend/migrations/versions/0054_school.py | 增加 school_versions、school_submissions、school_adoptions、school_checks。条目与版本合表，用 series 分组，oid 关联开课实例。触发器自动登记新校级课 |
| backend/app/api/school.py | 新增目录、审核、接管、范围、版本、引用、复核、统计及导出，调用原课程校验、大纲保存、权限及审计 |
| backend/app/main.py | 挂载新路由 |
| backend/app/services/course_offerings.py | 学生只能看开放范围内或本人已选的校级课。原教师、管理员编辑权限仍按负责人控制 |
| backend/app/api/course_offerings.py | 发现与报名二次限制、发布新版时停招旧版、管理员报表隐藏个人名单 |
| frontend/src/main.tsx | 仅调整管理员菜单名称 |
| frontend/src/offerings/SchoolLibrary.tsx、school.css | 新增目录、审核、资源检查、统计和预览 |
| CourseCenter.tsx、CourseEditor.tsx、Report.tsx | 接入课程库、教师提交、版本发布提示、汇总显示 |
| scripts/demo_courses.py、seed_course_videos.py、release.json | 更新迁移检查和运行版本 |
| backend/tests、frontend/tests | 新增鉴权、迁移、三端流程验证，原浏览器脚本增加 --school 模式 |

复用原有课程编辑器。发布前保存开放范围和编辑内容是两个操作。每个版本按负责人单独管理，接管不会自动接管其他版本。若旧版仍由另一管理员管理，发布替代版本前需协调接管。旧学情、学生进度、成绩及规划不会自动合并到新开课。

## 合并步骤

1. 停止旧服务，保存团队分支工作，记录当前提交和实际数据目录。将完整 backend/data 或 ZHIXING_DATA、文件、配置及旧程序备份至独立位置。用副本演练。核对仓库已有 0053_unified，并且没有其他迁移头。旧版 0031 或分叉版 0052 先按统一版说明处理。
2. 将包解压至项目外，例如 D:\school54。核对 SHA256SUMS。upgrade.patch 已含文件和文档，files 仅用于逐文件对照。不要同时覆盖并打补丁。
3. 在干净基线上逐条运行下列命令。任一步失败先停止。队友有个人提交时先在基线分支应用并提交，再合并到个人分支。

```powershell
git status --short
git switch -c integrate-school-0054 7059c28d859c47ee53230a365bcb049cda79486f
git apply --check --index --whitespace=nowarn D:\school54\upgrade.patch
git apply --index --whitespace=nowarn D:\school54\upgrade.patch
git diff --cached --stat
git commit -m "Add school course library through 0054"
```

4. 沿用 0053 的 Python 3.12 虚拟环境及 Node 依赖，无新增运行依赖。缺依赖时先按原项目安装。若团队有并行迁移，先协调 down_revision 和唯一迁移头，禁止手工改版本表或直接 stamp。

```powershell
Push-Location frontend
npm ci
npm run build
Pop-Location
.\.venv\Scripts\python.exe scripts/run.py --check
.\.venv\Scripts\python.exe scripts/run.py --open-browser
```

5. --check 会写入数据库。旧库升级前自动生成 upgrade-backups 备份。核对 migration_head、code_root、data_root 和 /api/v1/health。启动可选命令行或原知行启动.exe，避免同时占用 8000。替换旧服务后刷新浏览器。
6. 验收时用另一管理员测试接管权限、教师验证引用和退回、学生验证仅模板不可见及旧进度保留。若遇冲突重点检查 main.py 路由、main.tsx 菜单、课程权限和发布逻辑，保留双方其他改动。

## 回退

停止程序，另存失败版本及升级后新增数据。恢复旧提交、旧前端构建和完整升级前数据目录，避免混用 WAL 文件。核对账号、课程、附件和历史进度。为防止丢失模板访问限制及审核历史，本次不提供破坏性降级。
