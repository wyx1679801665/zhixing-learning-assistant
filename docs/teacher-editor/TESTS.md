# 测试与验收记录

## 本机结果

在 Windows 本机使用独立临时数据库和无头 Edge 运行以下五组浏览器测试，全部通过。正式库未用于创建测试课程。TypeScript 类型检查与 Vite 生产构建通过。

| 参数 | 验证范围 |
| --- | --- |
| --editor | 阻止空内容发布、定位、关联知识点和读取练习数、复制课时、删除及撤销、390 像素宽度、自动保存期间继续输入、另一客户端写入后触发 409 并保留输入 |
| 不加参数 | 教师上传 WebM 和讲义、保存预览、发布、学生选课与续播、阅读、窄屏与学情 |
| --video | 两个公开课分集、播放器加载、讲义、计划、手动完成与教师端记录 |
| --guide | 初测、答疑限制与引用、生成和接受学习路径、重新规划 |
| --school | 教师提交、管理员审核共享、教师引用、学生查看、统计与窄屏 |

## 复现

在仓库根目录执行，需项目已有的 Python 测试依赖、前端依赖和 Edge。各命令独立运行，检查退出码与 PASS 行。冲突专项里出现预期的 HTTP 409 属于断言场景。

```powershell
$py = "$PWD/.venv/Scripts/python.exe"
$env:PYTHONUTF8 = "1"
Push-Location backend
& $py tests/run_offerings_browser.py --editor
& $py tests/run_offerings_browser.py
& $py tests/run_offerings_browser.py --video
& $py tests/run_offerings_browser.py --guide
& $py tests/run_offerings_browser.py --school
Pop-Location
```

可设置环境变量 TEACHER_PREVIEW 为可写 PNG 绝对路径，让 --editor 在测试时保存编辑器截图。

## 启动器核验与边界

本机保留正在运行的知行启动.exe 及其 Python 服务。访问 http://127.0.0.1:8000/api/v1/health 返回 ok，代码目录为 D:\卓工。由首页脚本 index-Bb7zmLYw.js 找到 CourseCenter-DOvvgzzQ.js，HTTP 响应与新构建产物字节一致，并含新版创建、智能学习和发布检查文案。其他机器构建的文件哈希可能不同。

启动器验证覆盖服务和静态文件，真实账号未执行正式发布。外站登录、地域限制、第三方播放器长期可用性及云端模型效果不在自动化保证范围。建议合并后再用测试班检查多文件拖入、跨章拖动、替换文件、资料撤回后的发布拦截和实际设备触屏操作。
