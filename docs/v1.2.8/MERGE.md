# 知行 1.2.8 团队同步

建议保留本地改动到单独分支后，从干净的 main 同步。

```powershell
git status --short
git switch main
git pull --ff-only origin main
```

如有分叉请先比较双方改动。已同步 main 无需重复应用补丁。沿用 0054_school 结构，无需重建数据库。重建前端并重启服务。前端在 frontend 下用现有依赖运行 `node node_modules/typescript/bin/tsc --noEmit` 和 `node node_modules/vite/bin/vite.js build`。安装版直接使用 Release 的完整 EXE，升级前先备份并退出托盘。

## 离线合并

[完整增量包](../../delivery/v1.2.8/Zhixing-1.2.8-Merge.zip) 以 1.2.7 的 6bc249b 为基线，已包含 AI 配置、首次准备、课程库及 BANK-01。解压到源码外的同级 merge128 目录。在干净分支执行以下命令。

```powershell
git apply --check ../merge128/Zhixing128.patch
git apply ../merge128/Zhixing128.patch
```

仅在检查通过后应用。部分合入过试用版的项目请与 source 逐文件比对。课程与题库权限、发布和审核操作会改变业务数据，回退程序不能撤销业务操作。安装与数据恢复见 [GUIDE.md](GUIDE.md)。
