# 统一版验证记录

Windows、Python 3.12.14、Node 24.22.3，隔离数据库，测试数据未打包。

- 后端六组覆盖 826 项。最后一轮分组执行 824 通过、1 失败、1 跳过。复测题选项打乱后固定编号可能答对，已改用错误选项文本定位，test_stage3.py 全部 16 项复跑通过。旧 0050 专用回退用例改在独立临时库执行，单独复跑通过。累计 826 项均有通过记录，未在最后两处测试修改后重新全跑。
- 主线 0031 和本地分叉结构迁移到 0053 后再次升级，检查历史用户、草稿、必需表、外键和完整性。另测 0050 降至 0049 后升级到最新。
- 本机 0052 SQLite 只读备份升级后完整性 ok、外键错误 0，保留 39 条视频关联和 5 条播放进度。单拷数据库缺少附件时课程校验报资料不可用，补齐 files 副本后启动检查、课程及视频 verify 均通过，4 门、30 课时、57 个拓展项。请备份整个目录。
- 前端 TypeScript、Vite 构建与活动计时测试通过，构建有大分块警告。三组浏览器测试通过，覆盖发布选课、WebM 续播、阅读、诊断草稿、答疑限制与引用、规划预览、移动端、教师统计及双公开视频。两段 B 站实播采样约 2.36 和 2.40 秒，未逐条全程播放。video-sources.md 为第七阶段历史记录。
- 旧版 167 个 HTTP 方法和路径组合均可在新规范中找到。新规范含 283 项操作。仅核对路由存在性，业务兼容性以测试覆盖为限。
- 启动检查通过，未配置可用云模型密钥和搜索服务，未做真实付费调用。未替换桌面启动器，未在队友电脑验证。

## 复现

按升级指南安装依赖并构建，浏览器用例需要 Edge 及 Playwright。仓库根目录执行，测试使用独立库。不要给测试设置生产数据路径。

```powershell
$env:PYTHONUTF8 = '1'
$env:PYTHONPATH = "$PWD;$PWD\backend"
$py = "$PWD\.venv\Scripts\python.exe"
Push-Location backend
& $py -m pytest -q tests
& $py tests/run_offerings_browser.py
& $py tests/run_offerings_browser.py --guide
& $py tests/run_offerings_browser.py --video
Pop-Location
Push-Location frontend
node tests/activityClock.cjs
Pop-Location
```
