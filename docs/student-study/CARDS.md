# 三端课程卡片简化

适用于全校课程库 0054。仅涉及前端，无接口、数据库和依赖变化。

- frontend/src/offerings/CourseCenter.tsx 将总课时、视频数、时长合并为一行。必学数等于总数时省略重复说明。已选学生突出进度和上次课时。管理端保留编辑或学情与预览。更多菜单提供复制开课、提交入库、归档或退出，按角色和状态显示。示例课程前缀只在卡片中隐藏，保留试学提示与原始详情。
- frontend/src/offerings/SchoolLibrary.tsx 收起开放范围表单，负责人点击「设置开放范围」后修改并保存。未分类时不再显示占位。
- frontend/src/offerings/offerings.css 调整字号、间距、进度及菜单，覆盖全局折叠符号。
- frontend/tests/school-library.mjs 验证更多菜单、Esc 收起、提交申请及开放设置。

合并时以 e6266b6 为基线，按同名文件对照合并，保留队友后续修改。在 frontend 执行 npm run build 后刷新页面。无需迁移。回退时恢复上述文件并重新构建。

本机通过 TypeScript 检查和 Vite 构建。隔离 Edge 用例覆盖教师开课、学生选课和续学、课程引导、视频及管理员审核。增加 Esc 和修正菜单图标后复跑校级库用例，并使用演示数据核对卡片截图。
