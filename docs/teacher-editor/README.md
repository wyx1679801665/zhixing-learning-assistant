# 知行教师端课程创建与编辑

适用于已合入三端卡片、全校课程库及学生学习页优化的版本。打包基准为 main 提交 `778c9ae62cddeeb7c77099a3d64bf8fb33f12e4a` 对应的文件树 `4449cf8e0c7dfa2c63eea043fc82bc35d9a060bf`。沿用 0054 数据库结构。此次没有运行时后端改动、数据库迁移、依赖升级或启动器替换。

## 一、教师体验路径

打开知行启动.exe，使用有授课班级的教师账号进入课程管理。已打开的页面可按 Ctrl + F5 强制刷新。建议使用测试班试开一门课，上传并发布资料会立即对班级可见。

1. **创建或复用课程**。点「＋ 创建课程」，可从空白课程开始、引用全校课程或复制已有课程。引用保留原课程库准入规则，复制沿用原复制入口。新课填写名称、班级，选择必修或选修，简介和先修建议可稍后填写。编辑已有草稿可直接进入教学内容。已发布课程的结构继续锁定，用「复制并修改」另开课程，原课和学生记录保留。
2. **编排教学内容**。空白课预放第一章和一个课时。左侧展开章节，通过「•••」重命名、排序或删除，课时可复制或移至其他章节，也可拖动排序。窄屏改为上下布局，使用菜单移动。右侧填写课时名称与必学要求。撤销删除会恢复到最近一次删除前的整份快照，删除后所做的改动也会撤销，操作前有确认。撤销仅在当次编辑中可用。
3. **添加视频、讲义和拓展阅读**。粘贴 BV 视频页、视频直链或原站链接，核对播放方式、视频名称和使用许可。更多设置中可填秒数、分秒（如 06:33）或时分秒，选择字幕并写简介。浏览器能读取直链媒体信息时可补时长，第三方网页标题和时长可能需要手填。原站链接按原站权限观看。资料库支持选择已有文件，也可拖入新文件。可调整主资料、替换或移除关联。移除课程关联不会撤销资料库发布。普通附件和拓展阅读不能单独充当教学正文。
4. **按需关联智能学习**。点「关联知识点」，选择课程知识库并搜索勾选。切换知识库将清除全课已有知识点关联，请先核对。展示已发布练习数量、辅导资料覆盖和初测条件。未配置云端、缺少资料或题目时按实际状态提示。项目课沿用量规。未选知识点也可以发布。这里是教师备课参考，学生实际出题还取决于学习状态和可访问范围。
5. **保存、预览和发布**。教学内容页有可保存改动时，停止操作约 2.4 秒后自动保存。基本信息页、弹窗和预览中暂停计时，可手动保存。等待「草稿已保存」再离开。预览会先保存，使用学生视图查看本节或课程，不写入学生进度。发布前区分必须处理的问题和可选建议，点「去完善」定位。检查班级、章节、必学课时、正文、资料版本和权限后，再确认发布。服务器仍会做最终校验。

## 二、改动位置

| 文件 | 变更与合并注意事项 |
| --- | --- |
| frontend/src/offerings/CourseCenter.tsx | 教师新建入口和编辑器分流，保留管理员原编辑器、学情、复制等操作 |
| 同目录 SchoolLibrary.tsx | 接收从创建入口发起的课程库打开请求 |
| 同目录 Player.tsx | 支持预览指定课时，保留正常学生学习路径 |
| 同目录 TeacherEditor.tsx | 新增教师编辑状态、目录操作、保存队列保护、预览和发布检查 |
| 同目录 TeachingContent.tsx | 新增视频、资料、上传和拓展阅读弹窗 |
| 同目录 teacherTools.ts | 新增复制、格式转换、检查和智能学习条件汇总 |
| 同目录 teacher-editor.css | 编辑器、弹窗、窄屏与底部操作栏样式 |
| frontend/tests | 新增 teacher-editor.mjs，更新 offerings-browser.mjs 和 course-video.mjs 的教师操作步骤 |
| backend/tests/run_offerings_browser.py | 新增 --editor 测试入口，沿用隔离数据库和浏览器测试环境 |

## 三、接口与异常处理

下列路径统一以 /api/v1 开头，沿用登录会话及原有授权。无需队友新增接口。

| 请求 | 用途 |
| --- | --- |
| POST /course-offerings | 首次保存，提交课程名称、class_id、mode、可选 course_id 及 chapters 和嵌套 lessons |
| GET、PUT /course-offerings/{id} | 读取及保存草稿，更新携带 revision，服务端返回新版本和章节课时标识 |
| POST /course-offerings/{id}/publish | 通过检查后先保存，再以最新 revision 发布 |
| POST /course-offerings/video-preview | 沿用服务端地址校验和播放器信息，不代理抓取第三方课程内容 |
| GET /course-offerings/public/catalog | 获取已有拓展资源候选 |
| GET /resources、GET /resources/{id} | 查询资料、核对版本和发布范围 |
| POST /resources、POST /resources/{id}/publish | 表单上传、检查处理结果、发布资料。与课程发布是两个独立操作 |
| GET /course-offerings/catalog?course_id=… | 获取知识点 |
| GET /learning/courses/{id}、GET /learning/courses/{id}/question-bank、GET /health | 获取辅导资料、已发布题库及服务状态，教师端只展示统计与提示 |

保存进行中阻止并发重复提交。自动保存期间继续输入时，只接收必要的服务端标识和版本，保留新输入并等待下一轮保存。遇到 409 停止重试，先复制保留本地未保存的文字，再重新加载最新草稿并核对。网络或权限错误需处理后重试。预览与发布会保存草稿，请勿把预览用作无痕试改。

## 四、队友一次合并

把压缩包解压到仓库外，如 D:\merge\teacher。以下 PowerShell 命令在项目根目录执行。先确认工作区干净，已有未提交内容请先自行保存。

```powershell
git status --short
git switch -c feature/teacher-editor
git apply --check D:\merge\teacher\upgrade.patch
git apply --index D:\merge\teacher\upgrade.patch
git diff --cached --check
git diff --cached --stat
```

如果检查失败，停止应用，先核对基准和前置功能。较新分支可在干净工作树尝试 git apply --3way --index，重点人工核对三处原页面和已有测试入口。files 目录仅供逐文件对照，应用补丁后无需再次覆盖。不要把压缩包、数据库、依赖目录、dist 或个人配置提交。

使用项目原有 Node 依赖和 Python 虚拟环境。新检出仓库应先按项目说明安装依赖。执行以下构建，再按 TESTS.md 回归。

```powershell
Push-Location frontend
node node_modules/typescript/bin/tsc --noEmit
if ($LASTEXITCODE -eq 0) { node node_modules/vite/bin/vite.js build --emptyOutDir=false }
Pop-Location
```

检查构建成功后启动知行，按第一节验收。确认无误后执行 git commit -m "优化教师课程创建与编辑流程"。若要回退已合入的修改，使用 git revert 对应提交并重新构建。回退页面不会删除教师已上传或发布的内容。

包内 upgrade.patch 与 files 对应同一组变更，SHA256SUMS 提供逐文件校验。README.md 和 TESTS.md 另在包根目录各放一份供直接阅读。
