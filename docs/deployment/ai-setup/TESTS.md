# 安装部署验证记录

## 本次已完成

|检查|结果|
|---|---|
|项目源码与团队 c520172 适配源码|两套分别通过 TypeScript、Vite 和下列相同的 68 项后端测试。Vite 提示个别代码块大于 500 kB|
|独立 Windows 安装程序|Inno Setup 编译成功，实际在开发机独立目录静默安装推荐组件，安装日志成功，无需重启|
|安装版知行启动.exe --check|退出码 0。使用内置 Python 检查数据库迁移、健康接口与首页|
|源目录 scripts/run.py --check|临时数据目录下返回 ok。未中断用户正在运行的旧服务|
|安装目录运行的真实浏览器测试|Edge 无头浏览器通过首次管理员初始化、基础课程准备、登录、管理员面板、启动内置 Ollama、JSON 及算术题测试、模型登记、真实能力试验、未经质量复核时拒绝激活、停止服务、保存学生限额、390px 面板宽度和用量检查|
|真实模型|Qwen3 0.6B，独立首次探测约 6.7 秒、109 Token。安装版真实探测约 2.2 秒，回答 1+1 为 2。不同运行环境的结果不用于性能承诺|
|本地文档组件|断开 Hugging Face 在线获取，中文向量生成 512 维；Whisper tiny 本地加载并处理一秒静音；RapidOCR 初始化成功。未验证真实授课音频转写质量|
|凭据与权限|使用无价值测试串验证 Windows DPAPI 加密、解密、删除、不回显和密文落盘；覆盖非管理员、跨来源、任意端点、服务商不匹配、仅本地限制和每日用量|
|云端接口|百炼、DeepSeek、OpenAI 通过模拟兼容服务验证。未获得可用的专用环境变量，未发送真实付费请求，未验证真实余额、联网搜索和云端教学质量|

## 限制与注意事项

- 验证在同一台 Windows 开发机完成。没有在零开发依赖的第二台机器上试装，没有真实跨设备并发、卸载升级、GPU 性能或完整教学质量集验收。真实浏览器测试直接启动安装目录的服务入口，未自动操作交互式托盘和安装向导。
- 仅在隔离目录验证安装，使用 /VERIFY=1 跳过卸载登记。测试额外生成开始菜单「知行学习平台 → 知行」指向 output/deploy63/installed。原桌面快捷方式仍指向旧试用版。正式安装请正常运行安装程序，勿传 /VERIFY。测试环境没有替换原课程数据库。
- 本机 Qwen 是小模型，算术题不代表教学质量。请先按既有流程评测。较大的可选模型没有实际下载。只有经过授权的本机管理员才能使用新增服务设置端点；已有云端登记和质量管理继续沿用原权限。
- 用量限制按实际请求计数，不能替代供应商预算。未取得当前云端密钥，不将模拟结果标为真实成功。账号授权、余额和区域权限需部署者核实。

## 可复现的验证

在项目根目录执行，测试账号仅用于临时库。真实浏览器流程需要 Node、Playwright、Edge、具有完整组件的安装目录及空闲的 11434 端口。脚本自动结束自己启动的临时服务。

~~~powershell
Push-Location backend
../.venv/Scripts/python.exe -m pytest -q tests/test_deepseek_configuration.py tests/test_openai_configuration.py tests/test_cloud_proxy_policy.py tests/test_cloud_contracts.py tests/test_model_connection_evaluation.py tests/test_school_library.py tests/test_cloud_evidence.py tests/test_cloud_source_scope.py tests/test_ai_setup.py tests/test_diagnostic_search_budget.py tests/test_cloud_empty_plan.py
Pop-Location
.venv/Scripts/python.exe scripts/verify_deployment_ai.py "D:\Verified"
~~~

真实云端单次验收需在服务进程具有专用环境变量且账号明确允许计费时运行。下面以北京百炼账号有权访问的 qwen-plus 为例，合成请求不带业务数据。也可从管理员界面测试。脚本使用临时目录，不读取原业务库内保存的密钥。

~~~powershell
.venv/Scripts/python.exe scripts/check_cloud_ai.py dashscope qwen-plus --confirm-billable
~~~

成功应返回 json_ok、exercise_ok、elapsed_ms 和服务商给出的用量。失败仅显示分类，不要将密钥或服务商原始响应发送到团队群。
