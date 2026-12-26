# 学情测试与验收

## 测试结果

- 基准 a09675a 应用本次增量，14 项后端测试通过。另在本机实际项目运行同组测试，13 项通过，1 项旧版迁移测试按原条件跳过。本机该测试只接受 0050，当前为 0054，合并基准已使用独立数据库进行迁移回归。没有覆盖本机不同版本的测试文件。
- Windows 本机 TypeScript 检查、Vite 生产构建通过。六组无头 Edge 测试均通过。新增兼容分支后再次分别用原版和新版后台跑通教师与全校学情两个流程。测试使用临时数据库，未使用真实学生记录。截图为测试账号和示例课程。
- 教师测试构造 23 名学生，覆盖跨页账号查询、状态、排序、未完成名单、逐课时详情、选学不计入必学、其他教师和未授权角色拒绝访问。
- 管理员测试构造 22 个课程版本，核对跨页总计、无分母、日期边界与原单版统计一致，检查草稿、学生/教师越权、管理员无学生明细。浏览器覆盖日期查询、名单与统计 CSV 下载、单版 JSON、窄屏宽度和返回。
- 视频测试实际播放 B 站第 6 和 7 分集，均读取到 640 像素画面宽度，进度分别约 2.35 秒、2.34 秒。另有 WebM 上传、播放续播、阅读和学情测试。外部平台后续播放仍受网络、登录和平台政策影响。

## 复现

仓库根目录 PowerShell，需已安装原项目依赖和 Edge。逐条检查退出状态。

```powershell
$py = "$PWD/.venv/Scripts/python.exe"
$env:PYTHONUTF8 = "1"
Push-Location backend
& $py -m pytest -q tests/test_learning_reports.py tests/test_course_offerings.py tests/test_course_video.py tests/test_school_library.py
& $py tests/run_offerings_browser.py
& $py tests/run_offerings_browser.py --school
& $py tests/run_offerings_browser.py --video
& $py tests/run_offerings_browser.py --editor
& $py tests/run_offerings_browser.py --admin
& $py tests/run_offerings_browser.py --guide
Pop-Location
```

可在运行前将 REPORT_DIR 设为已有的可写绝对目录，默认组与 --school 会输出 teacher-report.png、school-overview.png、school-report.png。--editor 与 --admin 包含主动制造冲突、保存失败的测试，检查最终 PASS。

## 启动器与限制

当前知行启动.exe 提供的 127.0.0.1:8000 服务健康检查为 ok。首页 index-xwtDdbnZ.js 引用的 CourseCenter-nch-BAcs.js 和 CourseCenter-KtIPKVrg.css 与 frontend/dist 新构建文件逐字节一致。隔离数据目录执行 scripts/run.py --check 通过，应用可以加载新后端。不同机器产物哈希可能不同。

自动审批阻止了结束旧服务并重启，未在正式服务上切换后端或执行真实账号登录。当前 8000 端口仍运行旧接口，前端兼容路径已在原版后台验证。正常退出知行后台并重新打开知行启动.exe 后，可使用新增接口。合并后可用管理员账号在浏览器网络面板检查 /api/v1/school-courses/reports/overview 返回 200，教师报告响应应含 report_version=2。建议另用学校规模数据复核导出速度、并发更新及小屏操作。
