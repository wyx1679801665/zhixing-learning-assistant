# 知行 1.2.0 验收记录

## 范围

使用 Windows 独立构建目录、临时数据库和临时模型目录，不替换正在使用的知行。未将真实密钥、用户库或测试日志放入 Git 增量包。安装程序提供单独的 SHA-256 校验，未签名。回归以本页为准，文末保留 1.1.0 历史记录。

|检查|实测结果|
|---|---|
|前端|TypeScript 和 Vite 生产构建通过。主 JS 约 543 kB，保留大于 500 kB 的构建提示。|
|后端|所选 15 个测试文件共 87 项通过。包含快速配置、管理员隔离和转发头、密钥脱敏、短测失败不保存、同名复用、备份恢复、模型契约、暂停限额、80% 提醒、备用保持、课程联动等。|
|合成模型|使用测试替身运行全套 60 场景任务，验证任务完成、未达标不可激活。通过模拟断网校验答疑改走本地及保持模式。未使用模拟结果宣称云端真实能力通过。|
|凭据|Windows DPAPI 随机生成测试值，在两个独立运行时进程中加密写入、解密并比对摘要、删除后确认不可用。未输出明文。|
|跨版本|用 1.1.0 安装目录建立临时实例，设置管理员、两门课和个人限额，再由 1.2.0 运行时打开，核对账号、课程与策略，验证自动升级备份。没有覆盖真实旧安装。|
|合并包|从 GitHub 基线及上次 1.1.0 两个独立索引分别检查并应用对应补丁，比较 Git 文件树。ZIP 另做 CRC 与 SHA-256 校验。|

|安装与启动|Inno Setup 1.2.0 标准组件在隔离目录执行 /VERIFY=1 /VERYSILENT /TYPE=standard /NOICONS，退出码 0。安装后知行启动.exe --check 返回 0。|
|真实 Edge 与本机模型|首次建号、登录进入 AI 服务、暂停与恢复、内置 Ollama 启动、Qwen3 0.6B 出题、自动登记、未复核拦截、原策略保存及 390px 布局检查通过。未把未复核模型开放给师生。|
|部署联动|两门课 25 个视频链接、运行检查、备份校验、Whisper ZIP 导出移除导入、恢复重启和旧库保留通过。回环双客户端通过登录、非本机管理拒绝和 Host 检查。|

## 关键复验

在 backend 下用开发环境执行以下命令。测试用例依赖 Windows DPAPI，云端服务由测试替身提供。

```powershell
python -m pytest -q tests/test_quick_ai.py tests/test_deployment.py tests/test_deepseek_configuration.py tests/test_openai_configuration.py tests/test_cloud_proxy_policy.py tests/test_cloud_contracts.py tests/test_model_connection_evaluation.py tests/test_school_library.py tests/test_cloud_evidence.py tests/test_cloud_source_scope.py tests/test_ai_setup.py tests/test_diagnostic_search_budget.py tests/test_cloud_empty_plan.py tests/test_offering_guide.py tests/test_provider_contracts.py
```

从仓库根执行下列脚本。目录参数应替换为隔离安装目录。要求测试账号具备写入临时文件权限，真实本地模型验收需 11434 空闲，前端已安装 Playwright 和 Edge。

```powershell
python scripts/verify_quick_store.py D:\Test12
python scripts/verify_quick_upgrade.py D:\Test11 D:\Test12
python scripts/verify_deployment_ai.py D:\Test12
python scripts/verify_lan_local.py D:\Test12 --loopback
```

## 尚未验证

本机没有可供验收的百炼、DeepSeek 或 OpenAI 专用密钥，未进行真实计费、云端密钥轮换、真实云端业务及云端与本地联机切换试验。未使用真实云端或本地模型跑完全部 60 场景，未验证合格报告真实批准后的自动启用。没有在独立第二台设备跨网测试，没有实际开放公用网络端口。未测试完整交互式安装、卸载或第三方模型在线下载。

真实云端验收应在独立测试账号下设置服务商预算，先只选短测试，不勾选 60 场景。核对服务商控制台、平台用量和重启读取；在具备完整评估预算时再运行质量任务。通过人工复核后分别测试含授权材料的答疑、出题及规划，最后测试暂停、限额和备用恢复。请勿上传真实凭据、管理员 Cookie、原始响应或教学数据。


## 上一版安装部署 1.1.0 验收记录（保留历史范围）

本次在 Windows 上构建并使用独立安装目录、临时数据库和临时模型副本执行。未替换用户正在使用的安装目录。未向 GitHub 推送。

|项目|结果与范围|
|---|---|
|代码基线|交付前再次通过 GitHub 查询 main，仍为 a34af12d26375a8fe5e4b7a62afbedd50ece1619。|
|前端|TypeScript 与 Vite 生产构建通过。主 JS 约 533 kB，Vite 提示超过 500 kB，未阻断构建。|
|后端|71 项通过，覆盖部署、模型配置、云端策略与契约、课程库、来源范围与诊断等选定回归。非全仓测试。|
|内容和权限|教师、学生和转发请求不能使用部署 API。两门示例重复导入不复制，教师可引用。大纲导出、同名冲突、导入为草稿、基础包重复导入通过。|
|安装与重装|Inno Setup 标准组件在同一隔离目录首次安装及重装均退出 0。使用 /VERIFY=1 /VERYSILENT /TYPE=standard /NOICONS，未测试真实桌面快捷方式、卸载注册或覆盖用户现有安装。知行启动.exe --check 返回 0。|
|安装版 Edge|首次创建测试管理员，导入 2 门课共 25 个视频链接，本机自检、备份和校验通过。390px 宽度检查模型、备份、运行页签。未逐个验证视频播放。|
|真实本地模型|启动内置 Ollama，Qwen3 0.6B 测试出题约 2.2 秒，返回 JSON 正常。正式激活被质量门槛拦截，符合测试预期。策略保存与停止服务通过。未发起付费云端请求。|
|离线资源|真实 Whisper tiny 导出 ZIP、移除和重新导入通过。直接访问固定 Hugging Face 配置文件超时，未证明在线下载成功。优先选标准安装或离线包。|
|备份及恢复|手动备份、校验、取消、篡改摘要拒绝、模拟每日轮换通过。安装版准备恢复并重启，活动路径切到新目录、旧库保留、会话清空，可重新登录看到两门课。|
|局域网|当前网络为公用网络，使用 --loopback 模式将监听限制到本机，两个不同回环地址测试登录、Host 拒绝、远程维护拒绝。打包运行时可生成二维码。未开放真实端口给其他设备。|

## 复验

在项目开发环境、空闲 11434 端口下，执行以下命令。第二个参数换成隔离安装目录。脚本使用临时管理员和临时数据，结束时停止自行启动的服务。请勿在生产机运行。

```powershell
python scripts/verify_deployment_ai.py D:\TestInstall
python scripts/verify_lan_local.py D:\TestInstall --loopback
```

仅在管理员确认专用网络与防火墙后，可将 --loopback 换为 --trusted-lan，经本机真实网卡复测。跨设备验收还应从第二台设备扫码，用独立学生和教师账号选课、引用并核对学习记录，确认无法进入服务器维护接口。网络故障时关闭局域网模式，恢复单机。

## 测试边界

未在另一台纯净 Windows 电脑上人工走完向导和托盘菜单，未做长期运行、多人压力、不同历史数据库版本升级、断电和真实磁盘耗尽测试。备份校验发现文件损坏，不证明文件来源可信。正式投用前保留独立离机备份并做一次试恢复。
