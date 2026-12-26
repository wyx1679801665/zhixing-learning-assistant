# 知行安装部署第一至第三阶段交付记录

- [安装、首次使用、模型配置和排障](GUIDE.md)
- [接口、密钥与费用规则](API.md)
- [测试记录与验收边界](TESTS.md)

## 交付物

- output/installer/Zhixing-AI-Setup.exe 是独立 Windows 安装包。推荐安装带本机推理组件和基础模型，可离线运行。首次编译环境和外部模型下载不属于离线步骤。SHA-256 在同目录 .sha256 文件。
- output/zhixing-deploy-1-3.zip 是源码增量包。面向开发者，不含 Python 环境、模型权重、业务库、实际密钥或安装包本体。需要本地推理时另取安装包或安装官方 Ollama。不要将约 942 MiB 的安装包直接提交到普通 Git 仓库。
- 安装包从本机应用源码构建。团队补丁按上次 GitHub main 的 c520172329cd90e7d990314b6102ab0bb3192337 适配，保留其独有的课程探索、项目协作、规划记录与试点先修逻辑。两套应用原有功能有差异，安装包不用于覆盖团队源码。

## 修改范围

|位置|变更|
|---|---|
|scripts/build_ai_installer.py、build_desktop.py、desktop-installer.iss、ZhixingLauncher.cs|复用原目录构建器，增加独立安装标识、运行时、可选模型组件、开始菜单和桌面入口、编译后启动自检|
|scripts/browser_app.py、browser-launch.pyw、run.py|复用托盘、用户数据和首次建号流程。新增显式 --lan、私网地址显示及安装版独立目录|
|scripts/migration_backup.py|升级快照排除本机凭据和用量文件|
|backend/app/api/ai_setup.py|本机管理、测试、DPAPI 保存与移除、搜索配置、本地服务控制及模型下载|
|backend/app/services/ai_runtime.py、managed_ollama.py|本机凭据解析、策略、请求计数、费用估算、受管 Ollama 启停|
|backend/app/api/models.py、tutor.py|保留云端兼容接口，扩展本地推理与混合答疑。保留质量检查、引用校验和资料发送授权|
|backend/app/main.py、core/security.py|路由、身份上下文、可用性检查|
|backend/app/services/web_evidence.py|沿用搜索与来源处理逻辑，增加加密密钥读取、服务选择和请求限额|
|curriculum_review_batch.py、engineering_goals.py、quality_*.py|统一模型可用性检查，兼容原密钥环境变量和本地模型|
|frontend/src/main.tsx、AiDeployment.tsx、ai-deployment.css|模型配置入口、服务状态、密钥录入、连接检查、自动回填登记表、模式、限额及用量|
|backend/tests/test_ai_setup.py、frontend/tests/deployment-ai.mjs、scripts/verify_deployment_ai.py、scripts/check_cloud_ai.py|权限、密钥及策略测试、带模型的全新安装流程测试、显式授权的单次云端检查|

主库沿用 0054_school，没有新增 Alembic 迁移。首次访问 AI 模块会建立独立的 ai-runtime.sqlite，包含 settings 和 calls。资料目录已加入本地模型排除规则。团队补丁还补齐原仓库缺少的浏览器构建入口和 PySide6 依赖说明。

## 合并步骤

1. 保存未提交修改，确认版本并备份业务库。解压增量包至项目外。一个项目只应用一种补丁。
2. 团队仓库以 c520172 为准，使用 team.patch。本地开发快照使用 workspace.patch。代码有变更先检查，不能直接覆盖整份目录。files/team 和 files/workspace 是对应的增量文件，供无 Git 环境或人工冲突处理使用。
3. 在项目根目录执行。建议新分支核验后再合回主线。

~~~powershell
git status --short
git switch -c feature/deploy-ai
git apply --check D:\deploy-patch\team.patch
git apply D:\deploy-patch\team.patch
git diff --check
git status --short --untracked-files=all
~~~

若上游已修改入口，分别保留现有路由和模型质量检查，合并新增 ai_setup 路由与 AI 管理面板。旧 .gitignore 可能忽略测试脚本，提交前按补丁清单逐个检查，必要时仅对确认过的测试文件 git add -f。禁止把本地数据库、模型或真实凭据加入提交。

4. 复用既有前后端依赖，开发机重建前端。新机器按项目说明安装开发依赖。以下命令从项目根目录运行。

~~~powershell
Push-Location frontend
node node_modules/typescript/bin/tsc
node node_modules/vite/bin/vite.js build
Pop-Location
Push-Location backend
../.venv/Scripts/python.exe -m pytest -q tests/test_ai_setup.py tests/test_model_connection_evaluation.py tests/test_school_library.py
Pop-Location
.venv/Scripts/python.exe scripts/run.py --check
~~~

最后一条使用当前数据目录并执行既有迁移，纯测试时请先设置独立 ZHIXING_DATA。重启服务，检查管理员的模型配置页。已有开发机可继续通过原知行启动.exe 使用。仅合并代码不会自动复制本地模型。

5. 回退前停止服务。Git 已提交时使用 git revert；补丁未提交且相关文件未再修改时，先执行 git apply -R --check，再用 git apply -R 加同一补丁路径。恢复旧版前端和后端后一起重启。回退代码不会撤销云端密钥，也不删除本机加密文件或模型目录。

## 重建 Windows 安装包

使用完整、可信的 x64 Windows Python 运行时，具备 Lib、DLLs、python.exe、pythonw.exe，按 backend/requirements-lock.txt 及 scripts/requirements-browser.txt 准备依赖并执行 pip check。本次使用原项目离线 3.14 运行时、Windows .NET Framework C# 编译器、Inno Setup 7 和简体中文语言文件。不能直接用仅含 Scripts 的虚拟环境代替完整运行时。

准备以下资源，可从本次推荐安装目录取得：

- runtime 完整运行环境。
- local-ai 含 ollama.exe、lib、Ollama-LICENSE.txt、Qwen-LICENSE.txt 及 models 下的 qwen3:0.6b 清单和对应 SHA-256 blobs。使用上游 Ollama v0.40.26 Windows x64 压缩包的非 CUDA 部分，主程序 Authenticode 签名有效。仅核对了所用 ZIP 条目解压完整性和主程序签名，没有下载及验证整份 CUDA 压缩包。模型按官方清单逐文件校验。不得将来源不明的程序放入此路径。
- models 含 whisper-tiny 和 embeddings/models--Qdrant--bge-small-zh-v1.5，使用既有准备好的资源，安装包只拷贝指定文件。新模型与依赖外部分发前应另行复核许可证及归属、更新和签名。
- 前端已完成生产构建。输出目录必须为新目录，避免混入其他数据。

~~~powershell
.venv/Scripts/python.exe scripts/build_ai_installer.py --runtime D:\Verified\runtime --ollama D:\Verified\local-ai --models D:\Verified\models --compiler "D:\Inno Setup 7\ISCC.exe" --payload D:\Build\ZhixingCandidate
Get-FileHash output\installer\Zhixing-AI-Setup.exe -Algorithm SHA256
~~~

安装器生成于 output/installer。构建脚本只检查运行时依赖、模型摘要、启动检查等，不替代对输入运行时、模型目录及第三方许可的人工审计。授课前应在目标机完成试装和备份恢复。
