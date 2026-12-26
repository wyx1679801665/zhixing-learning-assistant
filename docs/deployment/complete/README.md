# 知行 1.2.0 · AI 服务快速配置五阶段及安装部署第四至第六阶段

基线为 [GitHub main 的 a34af12](https://github.com/wyx1679801665/zhixing-learning-assistant/commit/a34af12d26375a8fe5e4b7a62afbedd50ece1619)。安装程序版本 1.2.0，沿用应用内部 school-library-0054 和数据库 0054_school。本次没有新增数据表、迁移脚本或前端依赖。

## 本次集成

请阅读 [快速配置](QUICK-AI.md)、[部署指南](GUIDE.md)、[接口](API.md)、[测试与限制](TESTS.md)。源码、两条增量路径与安装包对应同一版业务代码。无需重复合入 1.1.0。

|基线|只选一个补丁|
|---|---|
|GitHub main a34af12，已含安装第一至三阶段|deploy.patch，包含部署第四至六阶段及本轮全部更新|
|已完整应用上次交付的 1.1.0 增量包|from-1.1.patch，只补本轮差异。先确保上一版已提交，从那个提交创建集成分支，再执行下方检查与应用，将文件名换成 from-1.1.patch。不要切回 origin/main|
|无法确认或已有手改|先核对 git diff，使用 files 对照合并。不要先复制后再应用补丁|

## AI 服务五阶段变更

|阶段|文件及实现|
|---|---|
|首次引导|desktop_setup.py 用标签页 sessionStorage 记录一次性跳转标志，main.tsx 在管理员登录后消费。保留登录、强制改密与角色守卫。|
|简化输入|QuickAI.tsx 与 quick-ai.css 提供服务商卡片、申请教程、密码框、推荐模型、超时、费用确认和本地入口。原 AiDeployment 收进高级配置。|
|检测与启用|quick_ai.py 复用 ai_setup.check、models.create/evaluate/activate、原质量任务及审计。临时凭据由 ai_runtime.py 的 ContextVar 隔离并在 finally 清理。ModelQuality.tsx 只在快速流程复核成功时执行额外启用回调。|
|运行概览|本机管理员汇总密钥来源、已启用模型、今日请求与可估算费用。区分配置状态和真实业务可用性。|
|费用与异常|在 ai_runtime.reserve 的原计数事务内检查紧急暂停，连接探测也计入限额。新增安全策略记录和告警。tutor.py 只允许经过复核的本地备用，重新检查证据、模型和权限，按实际执行模型记账。|

新增设置保存在既有 ai-runtime.sqlite，未改业务表。新配置项为 paused、fallback、resume、held、incident。若回退旧程序，旧版不会识别这些保护项。回退前请先在供应商侧限制费用，备份并停止服务。强制改密、模型审核和班级权限沿用原逻辑。

## 交付选择

- 使用者直接运行单独交付的 Zhixing-Complete-Setup.exe。具体步骤见 [部署指南](GUIDE.md)。
- 开发者解压增量包。两个补丁与 files 为不同合并路径，三选一。ZIP 根目录的文档链接请在 files/docs/deployment/complete 内打开。包中不包含运行环境、模型、真实密钥、数据库、日志或 node_modules。
- [接口清单](API.md) 和 [验收记录](TESTS.md) 随源码放在 docs/deployment/complete。

## 队友合并

在干净克隆中执行，先保存自己的未提交修改。下例假定补丁在 D:\merge。若 main 已前进，请在新分支保留队友提交，并逐项处理冲突。

```powershell
git status --short
git fetch origin main
git switch -c integrate/deploy-4-6 origin/main
git merge-base --is-ancestor a34af12d26375a8fe5e4b7a62afbedd50ece1619 HEAD
git apply --check D:\merge\deploy.patch
git apply --index D:\merge\deploy.patch
git diff --cached --stat
git diff --cached --check
```

每行成功后再执行下一行。基线不同先核对历史。普通检查失败时勿继续覆盖，可在干净集成分支执行 git apply --3way --index D:\merge\deploy.patch，审阅未合并文件，保留两侧的路由、后台任务和打包资源，解决后 git add 指定文件。没有 Git 时只对照 files 逐文件合并，勿覆盖数据目录。运行测试后再执行 git commit -m "Integrate deployment phases 4-6" 并由队友审阅。撤销已提交更新用 git revert，代码回退不会自动撤销课程发布或恢复的数据。

## 变更与复用

|阶段|关键文件|实现及合并注意事项|
|---|---|---|
|四：初始化与离线资源|backend/app/api/desktop_setup.py、services/deploy_content.py、deploy_models.py、model_files.json|复用原管理员向导、Python 包、公开课目录、课程草稿及视频验证器。新增可选发布、同名保护、大纲导入导出。固定语音与向量模型清单，支持下载进度、失败重试、空间检查、离线 ZIP 校验和移除。|
|五：服务与访问|scripts/browser_app.py、lan_panel.py、instance.py、run.py|保留原托盘启动、退出和健康探测，增加维护、AI 配置与离线二维码入口。实例锁避免同库并发启动。局域网沿用 Host 过滤。|
|五：浏览器|frontend/src/main.tsx、Deployment.tsx、deployment.css、requestId.ts、api.ts、readingClock.ts、offerings/TeachingContent.tsx|管理员四个页签。用 getRandomValues 生成 UUID，兼容局域网 HTTP 下没有 randomUUID 的浏览器。|
|六：维护|backend/app/api/deployment.py、app/main.py、services/deploy_backup.py、ai_runtime.py、scripts/migration_backup.py|复用 admin、审计、SQLite CLI、后台调度。增加本机检查、每日轮换、升级快照、校验、准备恢复与启动切换。凭据固定到实例根目录。迁移跳过服务锁。|
|构建与验证|scripts/build_desktop.py、build_ai_installer.py、desktop-installer.iss、verify_deployment_ai.py、verify_lan_local.py、frontend/tests/deployment-ai.mjs、backend/tests/test_deployment.py|打包启动依赖、视频目录和版本号。验证模式不注册卸载项或快捷方式，普通安装维持原 AppId。|

## 构建与回归

先按仓库原指南准备 Python 环境、前端锁文件依赖、Edge 与 Playwright。后端在 backend 下运行 python -m pytest -q tests/test_quick_ai.py tests/test_deployment.py tests/test_ai_setup.py tests/test_school_library.py。前端在 frontend 下执行 node node_modules/typescript/bin/tsc 和 node node_modules/vite/bin/vite.js build。使用独立测试数据，不要在正式库执行测试。

完整离线构建需要已审定的 Windows x64 Python 运行时、Inno Setup、.NET 编译器及原版 AI 资源目录。以下命令从仓库根执行，runtime、local-ai、models 可取自标准版安装目录，payload 须为不存在的新目录。构建前核对模型来源和许可，不使用含用户上传文件的目录。

```powershell
python scripts/build_ai_installer.py --runtime D:\clean\runtime --compiler "D:\Inno Setup 7\ISCC.exe" --payload D:\build\payload64 --ollama D:\clean\local-ai --models D:\clean\models
```

产物位于 output/installer。开发模式应从 scripts/run.py 启动，直接运行 uvicorn 不执行实例选择和升级检查。生产使用知行启动.exe。
