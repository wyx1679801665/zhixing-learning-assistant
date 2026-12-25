# 管理员课程编辑器测试记录

## 验收结果

Windows 环境，TypeScript 类型检查和 Vite 生产构建成功。六组 Edge 浏览器测试均通过（外部播放器单独复测一次）。后端相关用例 12 项全部通过。测试创建临时数据库及账号，未对本机正式课程执行发布。

| 脚本参数 | 覆盖范围 |
| --- | --- |
| --admin | 无班级建课、缺少内容拦截、全校讲义上传与 scope 断言、关联知识点、BV 视频添加及预览框、自动保存和重开、390 像素编辑页与弹窗、四种开放组合保存、失败重试、新版继承、原版停招、已选学生继续访问、独立副本 |
| --school | 教师提交、管理员通过创建入口审核并进入草稿、开放范围、教师引用、学生选课中心及统计 |
| --editor | 教师侧发布校验、知识点、课时复制与撤销、自动保存期间继续输入、跨窗口冲突、窄屏 |
| 不加参数 | 教师上传 WebM、讲义、预览发布、学生选课、视频续播、阅读及学情 |
| --guide | 初测、答疑、引用说明、候选路径、学习规划、重新规划 |
| --video | B 站第 6、7 分集播放与切换、学习记录、规划、窄屏和教师学情 |

专项测试主动模拟一次开放范围接口 HTTP 503，确认未发布、没有重复草稿，重试成功。教师冲突测试的 409 属预期。两组单项开放测试检查草稿标记，双开放测试还覆盖实际发布与新版替换。全量并行测试时 B 站播放器加载曾超过 20 秒，单独复测保留原断言，两集画面宽度均为 640，播放进度分别约 2.35 秒。网络、登录、第三方平台限制仍可能影响实际播放。

## 复现命令

项目根目录，使用原有虚拟环境及 Edge。测试相互独立，可逐条运行。截图可通过设置 ADMIN_PREVIEW 为可写目录中的 admin-preview.png 绝对路径生成，同时在该目录写入 admin-publish.png。

```powershell
$py = "$PWD/.venv/Scripts/python.exe"
$env:PYTHONUTF8 = "1"
Push-Location backend
& $py -m pytest -q tests/test_school_library.py tests/test_course_offerings.py tests/test_course_video.py
& $py tests/run_offerings_browser.py --admin
& $py tests/run_offerings_browser.py --school
& $py tests/run_offerings_browser.py --editor
& $py tests/run_offerings_browser.py
& $py tests/run_offerings_browser.py --guide
& $py tests/run_offerings_browser.py --video
Pop-Location
```

## 本机启动器

核对已运行的知行启动.exe 及其 Python 子进程，端口 8000 由其服务监听。GET /api/v1/health 返回 ok，代码根目录 D:\卓工。首页 index-BE_po9w-.js 引用 CourseCenter-ieTWpNWM.js。通过 HTTP 取回的该脚本以及 CourseCenter-Bj371UNC.css 分别与本机构建字节一致，包含管理员创建与开放范围文案。其他机器构建的文件哈希可能不同。

此项验证使用现有服务，未重启启动器或在正式账号下试发课程。建议团队合并后用测试环境抽查多文件拖入、超大视频、跨章拖动、第三方登录、资料撤回和云端模型的实际配置。有真实学生的课程请勿直接试发新版。
