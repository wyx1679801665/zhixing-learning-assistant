# 全校课程的教师预览与引用权限

## 一次同步

本次整合教师与管理员权限优化、教师全校课程卡片和课程编号显示优化。基线为 main 的 71dd949296da79e1a2afa3d43ed09117f1e9bc8b，沿用 0054_school。保存当前工作后在项目根目录执行以下命令，再按下文构建并重启。

~~~powershell
git switch main
git pull --ff-only origin main
~~~

已拉取 main 的队友无需再应用补丁。离线合并包在 delivery/school-access/zhixing-school-access-0054.zip，旁边有 SHA-256 校验文件。

## 使用与权限

教师进入课程管理，展开全校课程。默认按版本展示所有已发布的校级课程，可引用的排在前面。选择「可引用课程」可与标题、学科组合筛选。搜索无结果时调整关键词，未开放引用时联系课程负责人。没有可用班级时先创建或加入有管理权限的班级。引用后在本人课程中编辑班级草稿。

|版本状态|教师预览|引用到班级|
|---|---|---|
|已发布、允许引用|允许|有班级管理权时允许|
|已发布、关闭引用|允许|禁止|
|草稿或归档|禁止|禁止|

**发布即允许教师查看课程内容**，包括未开放学生选课的版本。预览沿用原有课程快照，可能包含课时正文、视频和材料信息。仅可预览限制平台的引用操作，无法阻止手动摘录。旧版仍处于已发布状态时也能预览。需要停止展示时请评估归档影响。关闭引用不会删除已生成的班级课程。

管理员在全校课程库 → 课程管理 → 本人负责的已发布课程 → 设置开放范围，勾选或取消「允许教师引用到班级」，核对学生选课与学科分类后保存。草稿仍从更多菜单设置。非负责人需按原有流程接管。新建空白校级课程的编辑器默认勾选两项，发布前可取消。已有草稿、审核入库和新版沿用原有数据，直接调用创建接口的默认值未变。

## 改动范围

- backend/app/api/school.py 分离列表、预览与引用校验。仅预览处理函数传入 preview_only，引用仍按原权限执行。筛选在统计总数与分页之前完成。
- frontend/src/offerings/SchoolLibrary.tsx 增加筛选、加载状态、权限标签和空结果提示。不可引用时隐藏班级选择与提交，保留历史引用信息。
- frontend/src/offerings/SchoolLists.tsx 将负责人的已发布课程设置按钮移出更多菜单，复用现有弹窗。
- frontend/src/offerings/SchoolCourseSettings.tsx 调整新建默认值并说明预览范围。
- backend/tests/test_school_library.py、frontend/tests/admin-editor.mjs、frontend/tests/school-library.mjs 补充或调整回归测试。

## 接口说明

以下均以 /api/v1/school-courses 为前缀，沿用登录会话。无新增端点、表、迁移或依赖。

|方法和相对路径|参数与返回|
|---|---|
|GET 根路径|q 标题、subject 学科、page 从 1 开始，每页 30 条。教师省略 status 获取全部已发布版本，status=reusable 仅返回已发布且可引用版本。管理员原筛选保留。items 含 id、number、revision、selectable、reusable 等，total 为筛选后的版本数。|
|GET /{oid}/preview|返回 snapshot、changes、previous。教师访问草稿、归档或不存在的版本返回 404。|
|PUT /{oid}/availability|负责人提交完整设置，返回新 revision。非负责人 403，修订冲突、归档或尝试重新开放已有后续正式版本的旧版返回 409。|
|POST /{oid}/versions/{number}/adopt|教师提交 revision、class_id、mode，模式为 class_required 或 class_optional。返回班级草稿 id。关闭引用返回 404，班级权限不足可返回 403，修订或版本冲突返回 409。重复引用沿用原有去重。|

开放设置示例，subject 要传回当前学科，省略会清空。number 是课程版本，revision 是并发校验值，每次变更后重新获取。

~~~json
{"revision":2,"subject":"计算机","selectable":true,"reusable":true}
~~~

引用示例

~~~json
{"revision":3,"class_id":"替换为班级ID","mode":"class_optional"}
~~~

## 卡片与引用流程

- frontend/src/offerings/school.css 配合 SchoolLibrary.tsx 复用课程网格和卡片样式，窄屏自动换行。卡片显示引用状态、学科、课程名和最多两行简介，隐藏试验前缀。完整内容和版本差异仍在「预览课程」中。
- 选择「引用到班级」才展开班级、必修或选修类型，点「确认引用」提交。取消操作不创建草稿。已引用该版本的班级不再列入候选，历史引用记录仍可查看。所有班级均已引用、暂无班级和仅可预览分别提示。
- 学生端无改动。权限按各自数据库保留，若希望开放已有课程，由负责人在课程管理中修改。合并包不带任何本机课程、账号、附件或数据库。

## 卡片文案更新

教师课程卡片只显示班级已引用或课程有更新，列表按结果条数计数。管理员课程管理与资源检查卡片、SchoolStatistics.tsx 统计列表、Report.tsx 学情概览也隐藏编号。学生课程卡片已隐藏试验前缀，本轮无需修改。管理员版本记录、编辑、发布和差异对比仍保留编号。接口和数据库中的版本标识不变，同名课程的不同版本仍分别统计。

## 离线合并、构建与回退

两个补丁只选一个。基线 71dd949 使用 access.patch，已经同步 26a4219 或已应用上次完整包时，将下方命令中的 access.patch 替换为 from-26a4219.patch。已拉取最新 main 直接执行构建步骤。

1. 在独立分支备份工作。解压到项目外，以下以 D:\access61 为例。核对压缩包 SHA-256 后从项目根目录执行。
~~~powershell
git apply --check D:\access61\access.patch
git apply D:\access61\access.patch
~~~
2. 若检查失败，请对照 files 下的文件手工合并，特别留意 SchoolLibrary.tsx 同时包含筛选、卡片、预览和提交逻辑。已有单项更新的项目避免重复覆盖。补丁包含十个业务与测试文件及本文。
3. 两种更新方式均要构建前端并重新启动后端。已有依赖的 Windows 项目可执行以下命令。全新环境请先按项目 README 初始化。
~~~powershell
Push-Location frontend
node node_modules/typescript/bin/tsc
node node_modules/vite/bin/vite.js build
Pop-Location
~~~
4. 保存编辑内容，退出旧服务，重新运行知行启动.exe，浏览器按 Ctrl+F5。仅刷新浏览器无法更新后端。旧后端不能正确处理新增筛选。
5. 已提交的整合更新使用 git revert 加整合提交号回退。手动应用补丁的项目先用 git apply -R --check 检查，再用 git apply -R 加同一补丁路径撤销。重新构建和启动。权限数据单独在管理页恢复。

## 联合验证

在上述 Git 基线叠加三次修改后验证，TypeScript 与 Vite 构建通过，Vite 提示部分代码块超过 500 kB。后端 11 项通过。隔离库 Edge 三组通过，覆盖教师仅预览与管理员开启引用、教师与管理员卡片无版本编号、卡片预览、390px 窄屏展开和确认选修引用、学生选课、管理端新建默认值、失败重试、版本排序、34 个系列管理和审核冲突。503 与 409 是故障模拟预期响应。未在真实班级创建测试草稿。

~~~powershell
Push-Location backend
../.venv/Scripts/python.exe -m pytest tests/test_school_library.py tests/test_course_offerings.py -q
Pop-Location
.venv/Scripts/python.exe backend/tests/run_offerings_browser.py --school
.venv/Scripts/python.exe backend/tests/run_offerings_browser.py --admin
.venv/Scripts/python.exe backend/tests/run_offerings_browser.py --manage
~~~
