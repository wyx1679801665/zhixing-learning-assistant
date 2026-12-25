# 知行 · 全校课程创建与编辑

适用基准为教师端编辑器已合入的 main 提交 `3fc10d6a7509b37abf22522707d604db456e8b79`。沿用 0054 数据库和原有接口。前端与测试代码改动共 10 个文件，另附两份文档。无需替换启动器、升级依赖或执行迁移。

## 1. 管理员操作手册

用管理员账号进入「全校课程库」，找到「我负责的校级课程」，点击「＋ 创建课程」。如果课程较多，可先收起上方课程库。

| 想做的事 | 操作 | 结果 |
| --- | --- | --- |
| 新建独立课程 | 创建新课程 | 默认第一章和一个课时，未开放选课和引用 |
| 借用已有课程内容 | 复制已有课程 → 在本人课程中选择复制课程 | 生成独立副本，另填学科分类和开放范围，不带学生记录 |
| 审核教师推荐课程 | 从教师申请入库 → 查看快照 → 通过入库 | 直接打开审核生成的草稿，按服务端范围加载 |
| 修改未发布内容 | 编辑课程或编辑草稿 | 读取原分类、版本和开放范围 |
| 更新已发布课程 | 创建新版 | 继承原范围和分类，保留同一版本系列，失效附件可能被移除，请检查 |
| 临时停招或调整引用 | 全校课程 → 设置开放范围 | 沿用原管理入口，无需新建版本 |

### 第一步 · 课程信息

填写课程名称，按需填写学科分类（最多 60 字）及简介。更多设置中可关联知识库、填写先修建议。管理员课程使用 school_optional，class_id 为 null。全校课程无需班级，课时仍可设为必学或选学。

### 第二步 · 教学内容

左侧目录用「•••」重命名、移动、复制课时或删除，支持拖动排序。撤销删除会恢复最近一次删除前的快照，同时撤销此后的编辑。窄屏时目录位于编辑区上方。

- 视频支持 BV 视频页、原站链接、直链及已有视频文件。检查视频名称、播放方式和许可，更多设置可填时长、字幕及简介。原站访问受平台登录和网络限制。
- 资料可多选、上传、替换或移除。管理员只从全校资料库选择，上传不传班级。确认上传并发布后，资料可先于课程对全校可见。移除关联不撤销资料发布。上传前核实授权。
- 拓展阅读为选学材料。课时需有可用视频或讲义，不能只关联拓展链接。
- 智能学习为选填。选择知识库及知识点后展示已发布练习数、辅导资料覆盖、初测或项目课条件及云端提示。切换整门课程的知识库会清除原知识点关联。学生实际可用内容依其权限和学习状态而定。
- 可保存的教学内容在停止编辑约 2.4 秒后自动保存。基本信息页、弹窗、预览中暂停计时。离开前确认保存状态。学生预览先保存草稿，不生成学生进度。

### 第三步 · 预览发布

先检查章节、必学要求、课时内容、资料发布状态、版本及访问范围。点击「去完善」定位问题。简介、分类、拓展阅读、视频时长和关联知识点等建议可按需处理。外部视频使用现有地址校验，无法承诺持续可播放。

| 学生自主选课 | 教师引用 | 发布后的效果 |
| --- | --- | --- |
| 关 | 关 | 暂停新选课与引用 |
| 开 | 关 | 仅学生选课 |
| 关 | 开 | 仅教师引用 |
| 开 | 开 | 学生选课和教师引用均开放 |

可用「仅保存草稿」保留范围，或预览后确认发布。关闭检查窗口会保留当前编辑中的范围，回到教学内容页后可能自动保存。**发布新版会停止旧版的新选课和引用，即便新版两项都关闭。** 已选学生仍能学习旧版。已发布结构锁定，更新需创建新版。

## 2. 开发变更与接口

| 位置 | 调整 |
| --- | --- |
| frontend/src/offerings/CourseCenter.tsx | 创建入口、角色分流、副本及创建新版快捷操作 |
| 同目录 SchoolLibrary.tsx | 申请审核定位，审批通过及创建新版后进入草稿 |
| 同目录 SchoolCourseSettings.tsx | 新增校级范围读取、归属与版本核对、开放范围卡片 |
| 同目录 TeacherEditor.tsx | 复用教师工作台，以可选 access 参数区分校级模式，处理范围保存、冲突和发布 |
| 同目录 TeachingContent.tsx | 按有无授课班级区分查询、上传、授权提示和发布前权限检查 |
| 同目录 teacherTools.ts、teacher-editor.css | 校级校验与确认窗口间距 |
| frontend/tests/admin-editor.mjs、school-library.mjs | 新增管理员专项，更新入库流程回归 |
| backend/tests/run_offerings_browser.py | 增加 --admin 测试分支和知识库测试数据 |

保留旧 CourseEditor.tsx 供对照。教师仍通过 TeacherEditor 进入班级模式，学生沿用 Player。权限由原服务端校验。

以下路径统一带 /api/v1 前缀，沿用原登录会话。

| 方法和路径 | 调用约定 |
| --- | --- |
| GET /course-offerings/{id} | 取本人课程详情及 revision |
| GET /school-courses?q=…&status=draft&page=… | 原详情没有校级标志，按标题缩小范围，每页 30 条，按 id 精确匹配并核对 mine 与 revision。失败阻止进入编辑，避免覆盖设置 |
| POST /course-offerings、PUT /course-offerings/{id} | 首次创建或携 revision 更新。复用原课程、章节和课时结构 |
| PUT /school-courses/{id}/availability | 请求包含 revision、subject、selectable、reusable，后两项为布尔值。成功后取返回的新 revision |
| POST /course-offerings/{id}/publish | 使用最终 revision，发布通过后返回课程列表 |
| POST /school-courses/{id}/versions | 携带 revision，读取新草稿 id。已有更新版本时按服务端提示处理 |
| POST /school-courses/submissions/{id}/review | revision、decision、comment。通过后读取返回的草稿 id |
| GET /resources、GET /resources/{id} | 校级查询 scope=school，复核当前版本、可见性和可用状态 |
| POST /resources、POST /resources/{id}/publish | multipart 上传不传 class_id，核对返回资源为 school 后发布 |
| POST /course-offerings/video-preview、GET /course-offerings/public/catalog | 视频校验和拓展阅读 |
| GET /course-offerings/catalog、GET /learning/courses/{id}、GET /learning/courses/{id}/question-bank、GET /health | 复用知识点、资料、题库和服务状态 |

### 并发与失败处理

内容保存、范围设置和发布是独立请求。先保存内容，仅首次新建或设置变化时写入范围，再用最新 revision 发布。任何前置请求失败都停止发布。内容成功而范围失败时，保留草稿 id 与内容版本，当前窗口可重试。遇到 409 时停止写入，请先保留未保存文本，再重新加载核对。若网络中断导致服务器已写入而客户端未收到结果，先检查课程列表。

数据库原有触发器创建草稿时 selectable 默认值为 1。新建和独立复制的编辑器会在首次内容保存成功后立即提交两项关闭的设置。若两次请求之间断网，草稿仍未发布，重新打开时需核对服务器实际范围。已有草稿与新版按服务器设置回显。

## 3. 增量合并与回退

1. 在已有教师编辑器、全校课程库及学生学习页的仓库中确认基准。先保存自己的改动，确保工作区干净。将 ZIP 解压到仓库外，例如 D:\merge\admin。建议对照随包的 .sha256 校验压缩包。包内 SHA256SUMS 为内容校验。
2. 以下 PowerShell 命令在项目根目录逐条执行。任何一步失败先停止并检查输出。

```powershell
git status --short
git switch -c feature/school-course-editor
git apply --check D:\merge\admin\upgrade.patch
git apply --index D:\merge\admin\upgrade.patch
git diff --cached --check
git diff --cached --stat
```

3. 本包为 12 个文件的独立增量。files 下保留相对路径，供人工对照，打过补丁无需再复制。如果基线较新导致检查失败，可在干净分支用 git apply --3way --index，重点检查 CourseCenter 的角色入口、TeacherEditor 的 revision 处理、SchoolLibrary 的审核跳转、TeachingContent 的上传范围和测试分支。保留队友不相关修改，解决冲突再测试。
4. 使用项目已有依赖构建。新检出的仓库先完成项目初始化。

```powershell
Push-Location frontend
node node_modules/typescript/bin/tsc --noEmit
if ($LASTEXITCODE -eq 0) { node node_modules/vite/bin/vite.js build --emptyOutDir=false }
Pop-Location
```

5. 按 TESTS.md 执行回归。确认成功后，使用知行启动.exe 打开项目并按 Ctrl + F5 刷新。在管理员端确认创建入口、教学内容、开放范围，再用教师账号检查班级编辑。提交时执行 git commit -m "复用课程编辑器，完善校级课程发布与版本流程"。不提交运行数据、dist、依赖目录或本机配置。
6. 需要回退时，用 git revert 对应提交后重新构建前端。回退界面不撤销已发布资料、开放设置、课程版本及选课记录。
