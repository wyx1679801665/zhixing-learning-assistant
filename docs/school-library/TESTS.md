# 测试与交付记录

- 统一版后端全量分六组执行，218、100、145、126、112、129 项，共 830 项通过，无跳过。最后增加分项统计和导出后重跑课程库、课程、视频和统一迁移 14 项，全部通过，未再次全跑。
- 独立临时数据库验证教师冻结快照、班级资源拦截、撤回、退回、重复提交与审批、跨班拒绝、模板不可见、引用幂等、接管权限与审计、旧版进度、管理员报表去明细、统计导出及学生越权。
- TypeScript 检查和 Vite 构建通过，统一版有大分块提示。Edge 浏览器分别通过课程、引导、视频、校级库用例。校级流程覆盖教师提交、审核预览、配置范围、通过 API 发布、教师引用、学生发现、学习统计和 390 像素宽度。公开播放器实测两段短播放，未验证所有外部视频。
- 原 0052 数据库只读副本及 files 经过迁移，逐行比对 4 门课程、2 条选课、4 条课时进度、39 条视频关联、5 条视频进度一致。2 门校级课自动登记。另验证原主线及本地分叉历史均可达 0054。
- 本机启动器实测启动 0054，健康检查 ok、首页 200。最终统计扩展后本机重新构建并通过 --check 与独立临时端口浏览器用例。若旧进程仍运行，退出后重新启动以加载新接口。未用真实账号执行测试性审批或发布，未在队友电脑测试。
- 补丁按基线 Git 树验证。只包含源码、测试和文档，不含真实数据。包内 SHA256SUMS 可校验每项。

## 复现

使用测试环境和原项目依赖，浏览器测试需要 Edge、Playwright。不要以正式数据执行测试。

```powershell
$env:PYTHONUTF8='1'
$env:PYTHONPATH="$PWD;$PWD\backend"
$py="$PWD\.venv\Scripts\python.exe"
Push-Location backend
& $py -m pytest -q tests
& $py tests/run_offerings_browser.py --school
& $py tests/run_offerings_browser.py
& $py tests/run_offerings_browser.py --guide
& $py tests/run_offerings_browser.py --video
Pop-Location
```
