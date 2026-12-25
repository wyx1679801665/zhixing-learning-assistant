# 学生课程学习页测试记录

## 环境与结果

Windows、Edge、Playwright、TypeScript、Vite。统一版源代码副本及本机项目各运行四组浏览器测试，使用临时账号、独立数据库和临时端口。两套环境均通过。未对正式账号执行学习操作。

| 用例 | 主要检查 |
|---|---|
| offerings-browser.mjs | 教师开课，学生选择课程、本地 WebM 播放、断点恢复、讲义阅读、课时完成，390px 下展开目录切换课时，教师报表 |
| offering-guide.mjs | 展开拓展阅读、从制定计划进入初测、选择题作答、标签切换后保留答案、暂存恢复、交卷前限制、交卷后讲解、快捷问题、手动时间引用、候选路径确认、重规划保留活动路径、窄屏 |
| course-video.mjs | 未选学生看不到播放器，已选后展开讲义并播放 B 站第 6、7 分集。1366px 下主区宽于目录两倍。手动视频完成、设置计划日期、刷新恢复、教师视频统计 |
| school-library.mjs | 教师更多菜单及 Esc 关闭、提交入库、管理员审核和范围设置、班级引用、学生发现及统计 |

首轮实播发现旧样式把视频区压缩到约三成宽，第三方播放按钮无法正常显示。修正样式优先级后，使用播放器按钮复测通过。最终本机两段视频均检测到 640 像素解码宽度，采样位置约为 2.35 秒和 2.34 秒。仅验证短时播放，不保证所有平台或所有视频长期可用。

TypeScript 检查及前端构建通过。统一版存在大分块提示。本机原知行启动.exe 已有运行中的子服务，健康检查返回 ok，已通过 HTTP 核对实际提供的首页和课程资源包含新入口。未重启旧进程。无后端逻辑变更，本次未重复执行全量后端回归，未调用付费模型。终端使用系统降低动态效果偏好时页面关闭入场动画。

## 复现方法

在项目根目录执行。依赖沿用 0054 版，真实视频测试需能访问第三方站点。可选设置环境变量 STUDY_PREVIEW 为本机绝对 PNG 路径，保存视频用例的页面截图。

```powershell
$env:PYTHONUTF8 = '1'
$py = "$PWD\.venv\Scripts\python.exe"
Push-Location frontend
node node_modules/typescript/bin/tsc --noEmit
node node_modules/vite/bin/vite.js build
Pop-Location
Push-Location backend
& $py tests/run_offerings_browser.py
& $py tests/run_offerings_browser.py --guide
& $py tests/run_offerings_browser.py --video
& $py tests/run_offerings_browser.py --school
Pop-Location
```

交付检查包括 ZIP 完整性、逐项 SHA-256、基线补丁预检、实际应用及 Git 目录树比对。
