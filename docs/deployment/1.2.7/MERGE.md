# 知行 1.2.7 增量合并

适用基线为知行 1.2.6。只选一种方式，已同步过本版本的分支不要再打补丁。先保留队友本地改动。安装用户使用完整 EXE 即可。

## 补丁合并

将 Merge.zip 解压到仓库外，在干净的 1.2.6 项目根目录打开 PowerShell。以下假设合并包在上一级的 merge127 文件夹。先检查解压路径与分支。

~~~powershell
git status --short
git switch -c integrate/course-127
git apply --stat ../merge127/Companion.patch
git apply --check ../merge127/Companion.patch
~~~

检查通过才执行以下命令。

~~~powershell
git apply --index ../merge127/Companion.patch
git diff --cached --stat
git diff --cached --check
~~~

提交前应只看到以下四项。补丁没有数据库、构建缓存、用户数据和安装程序。

|文件|合并注意事项|
|---|---|
|docs/curriculum/companion.json|按 skill 键合并。保留队友定制的正文与原视频，按需逐条核对变更。不可按数组位置拼接|
|frontend/src/offerings/Companion.tsx|保留已有反馈与管理员开关。核对视频提示、迁移题、实践复制及过滤条件|
|backend/tests/test_professional_edition.py|新增全量结构测试，不改变运行时业务逻辑|
|scripts/build_ai_installer.py|安装版本与文件名改成 1.2.7。若目标分支已有更高版本，不降级|

若补丁检查失败，先确认基线与换行符。使用包内 source 下的四份对应文件与当前代码逐项比较，在 1.2.6 的临时分支应用后用正常 Git 合并处理冲突。若正式仓库已经更新，不要覆盖整个目录。临时分支只提交通过测试的代码。

## 本地复测

复用团队现有 Python 虚拟环境和前端 node_modules。以下在仓库根目录开始，python 应指向已安装项目依赖和 pytest 的环境。

~~~powershell
Set-Location backend
python -m pytest -q tests/test_professional.py tests/test_professional_edition.py tests/test_course_offerings.py tests/test_school_library.py tests/test_offering_guide.py tests/test_topic_curriculum.py
Set-Location ../frontend
node node_modules/typescript/bin/tsc
node node_modules/vite/bin/vite.js build
Set-Location ..
~~~

运行后对照 TESTS.md 人工复测。服务重启后检查资源数字及进度。若需要重新构建完整安装版，沿用 1.2.6 的已准备 Windows x64 runtime、Ollama 目录、模型目录和 Inno Setup 7。构建脚本要求输出暂存目录不存在。以下为路径示例，需根据本机调整。

~~~powershell
python scripts/build_ai_installer.py --runtime ../payload/runtime --ollama ../payload/local-ai --models ../payload/models --compiler "D:/Inno Setup 7/ISCC.exe" --payload ../candidate127
~~~

产物位于 output/installer。增量包不包含模型和构建工具。发布前核对安装程序哈希，不在仓库保存个人配置。若尚未提交且没有其他变更，先执行 git apply -R --check 检查原补丁，再用 git apply -R --index 回退该补丁。已提交则使用 git revert 对应提交，重新构建前端并重启。
