# 1.2.2 验收记录 · Windows x64

## 真实外站检查

对 40 条链接分别发出 HTTPS GET，允许重定向，全部 HTTP 200。38 条标题直接包含预期名称，2 条 C 语言课程标题在统一全角与半角括号后匹配。逐条记录见 LINKS.md。只核对页面和标题，未登录 MOOC，未验证每段视频的播放、版权授权、课程有效期及知识点逐章对应。浏览器自动化拦截外站以验证按需加载，不能替代播放验收。

## 回归

- TypeScript 与 Vite 生产构建成功，主 JS 555.63 kB，仍有超过 500 kB 分块提示。
- 后端 49 项通过，59.02 秒，覆盖课程映射、课程管理、视频、学习助手、全校课程库、章节、学习规划证据和每日测验修复。
- 独立 Edge 组件测试覆盖全部 37 个课程编号、无匹配时搜索、知识点可用性、无题禁用、手动打开及关闭原站窗口。修正测试中切回 C01 未展开组件造成的超时。
- 三端浏览器脚本使用隔离 FastAPI 服务、合成账号及已匹配课程。管理员和教师关联课程后均定位到 BIT-268001，未自动创建 iframe。另验证创建、自动保存、预览、发布保护、版本冲突及移动布局。学生选课后能看到匹配入口，保留旧拓展资料，走通初测、答疑锁、本地引用说明、确认学习路径及重排。没有新增付费云端调用或 60 场景评估。

## 安装实测

- 在隔离验证目录实际安装 1.2.1 轻量版，创建合成管理员、两门示例课及学生限额 7，退出后覆盖安装 1.2.2 标准版。验证模式不登记卸载项及快捷方式。知行启动.exe --check 退出码 0；服务启动及再次重启后账号、课程数量和限额均保留。
- 用新安装目录的 runtime/python.exe 与 scripts/run.py 在空白临时数据目录初始化，实际创建管理员和学生、完成首次改密。Edge 从课程知识库打开 Python 基础课，核对 MOOC 网址、初始无 iframe、点击预选后测验展开。390 像素视口无横向溢出。
- 可选导入实测拒绝学生账号。管理员首次导入新增 40 条中文导读，再次导入新增 0 条。重启后以学生身份读取 37 个课程详情接口全部成功，目录内共 40 条 MOOC 链接。搜索 Python 后再次进入测验通过。候选课程需要后续审核和配题。
- 12160 个打包候选文件检查未发现本机千问密钥明文。没有打包用户业务库、用户日志或 .env。安装程序 987590136 字节，未签名。未替换正式安装、写入真实用户数据或推送 GitHub。未测试跨机器、桌面托盘与卸载操作。未使用真实付费 AI 做本轮回归。

## 复测命令

在已安装后端依赖、前端锁定依赖及 Edge 的开发机上运行。确保隔离环境不继承真实密钥。

~~~powershell
Set-Location frontend
node video-study-test.mjs
Set-Location ../backend
python -m pytest -q tests/test_mooc_entries.py tests/test_course_offerings.py tests/test_course_video.py tests/test_offering_guide.py tests/test_school_library.py tests/test_chapter_structure.py tests/test_cloud_evidence.py tests/test_daily_quiz_repair.py
python tests/run_offerings_browser.py --admin
python tests/run_offerings_browser.py --editor
python tests/run_offerings_browser.py --guide
~~~
