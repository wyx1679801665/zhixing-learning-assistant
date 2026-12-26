# 测试与验收记录

## 测试环境和结果

Windows、项目已有 Python 虚拟环境和前端依赖、无头 Edge。隔离库生成教师、管理员和学生账号，专项模式再增加第二名管理员。未在正式数据库提交申请、接管课程、归档或写入演示内容。

- TypeScript 无输出类型检查与 Vite 生产构建通过。
- 基准 ceda0d1 加本次修改，后端课程、校级课程库、视频和学情共 14 项通过。
- 实际项目目录七组 Edge 测试全部通过。另将本次前端接到 a09675a 原版后端，--manage 和 --school 均通过，旧学情接口产生的 404 由上次兼容逻辑接管。
- B 站真实视频第 6、7 分集均读取到 640 像素画面，进度约 2.34 秒。外站登录与网络仍可能影响后续访问。

| 参数 | 主要覆盖 |
| --- | --- |
| --manage | 连续审核、退回理由必填、第二管理员先处理触发 409、接管和原负责人访问限制、归档、34 个系列跨后端分页查找、第二课时定位、资料提交后被撤回时禁用通过、窄屏对话框与 Esc |
| --school | 教师提交、快照视频预览、确认生成草稿、范围设置、引用、学生选课、学情统计与导出、窄屏标记及复核、创建新版、系列归并和版本差异 |
| --admin | 管理员建课、资料、智能学习、开放组合、模拟 503 后恢复、新旧版本与副本 |
| --editor | 教师编辑、复制与撤销、自动保存、并发冲突和窄屏 |
| 无参数 | 教师上传、发布、学生选课、WebM 播放续播、讲义和个人学情 |
| --guide | 初测、答疑与规划流程 |
| --video | B 站两集实际播放、切换、标记完成、规划和学情 |

## 复现命令

在仓库根目录 PowerShell 执行。每条测试独立建库，查看各自 PASS 行及退出码。建议视频组单独运行。若要保存截图，可提前把 SG_DIR 环境变量设为已存在的目录绝对路径。

```powershell
$py = "$PWD/.venv/Scripts/python.exe"
$env:PYTHONUTF8 = "1"
Push-Location backend
& $py -m pytest -q tests/test_school_library.py tests/test_course_offerings.py tests/test_course_video.py tests/test_learning_reports.py
& $py tests/run_offerings_browser.py --manage
& $py tests/run_offerings_browser.py --school
& $py tests/run_offerings_browser.py --admin
& $py tests/run_offerings_browser.py --editor
& $py tests/run_offerings_browser.py
& $py tests/run_offerings_browser.py --guide
& $py tests/run_offerings_browser.py --video
Pop-Location
```

## 启动器验收

保留本机已运行的知行启动.exe。核对其 Python 服务进程链及 http://127.0.0.1:8000/api/v1/health，状态 ok，代码目录 D:\卓工。首页 index-DPUQDaQX.js 引用了 CourseCenter-BJzmF2ns.js，课程脚本与 CourseCenter-BEHIC7WZ.css 的 HTTP 响应和新构建产物逐字节相同，已确认审核、复核及课程管理文案。不同环境构建文件名可能不同。

验证范围为启动器实际服务和独立库浏览器操作，没有替管理员登录正式账号。建议团队合并后用演示账号抽查全校实际规模加载速度、跨版本重复课时名提示、低带宽视频和表单输入法。
