# 1.2.4 修改与增量合并

本次提交范围为 11 个文件，未新增数据库迁移。以本地知行 1.2.3 为基线。为方便从 1.2.1 同步，合并包附带两个前置补丁。无需复制整个测试工作区。

## 文件分工

| 文件 | 改动 |
|---|---|
| backend/app/api/professional.py | 新增清单读取、导读文件、知识点关联、审核发布、权限及归档 |
| backend/app/main.py | 挂载资源包路由 |
| backend/app/api/course_offerings.py | 列表查询增加方向过滤 |
| backend/tests/test_professional.py | 角色、批次、幂等、版本冲突及归档测试 |
| docs/curriculum/professional.json | 37 门课程模板、380 条导读、40 个 MOOC 地址及 3000 道题的关联数 |
| frontend/src/offerings/Professional.tsx | 批量管理与备课组件 |
| 同目录 AdminSchool.tsx | 全校课程库接入资源包 |
| 同目录 TeacherEditor.tsx | 选中知识点后显示备课参考 |
| 同目录 CourseCenter.tsx | 学生选课方向筛选 |
| scripts/build_desktop.py | 将资源清单加入打包白名单 |
| scripts/build_ai_installer.py | 完整安装程序版本改为 1.2.4 |

## 合并步骤

备份数据库。在干净集成分支操作，先核对队友当前版本。不要用强制重置或整目录替换。每组先 check 再 apply，失败时停止并检查同文件变动。PowerShell 示例假设解压到 D:\ZXMerge。

~~~powershell
git status --short
git switch -c integrate/professional-124
$dir='D:\ZXMerge'
# 仅从 1.2.1 开始时执行
git apply --check "$dir\MOOC-1.2.2.patch"
git apply --index --whitespace=nowarn "$dir\MOOC-1.2.2.patch"
# 当前达到 1.2.2 时执行
git apply --check "$dir\Practice.patch"
git apply --index --whitespace=nowarn "$dir\Practice.patch"
# 已有 1.2.3 从这里开始
git apply --check "$dir\Professional.patch"
git apply --index --whitespace=nowarn "$dir\Professional.patch"
git diff --cached --stat
git write-tree
~~~

纯净 1.2.1 基准提交 d8f86bad0103a6549f23fcbf2257f5940dd63484。已用独立索引验证三次顺序应用。各阶段对应的 Git 树如下，队友若有额外改动树值会不同。

- 1.2.2 为 a33a154e9fe87b82b3d4873603ab7210f4400a9b
- 1.2.3 为 5da784520f2400d0e1d7ba7884906a8c2af59da0
- 1.2.4 为 d6ca97d3e8ecf548e0364182bd5e3aa450cdbda5

注意 Windows 换行与空白提示。不要重新序列化 B01-B06.json，题包依赖字节摘要。保留来源及题目审核标记。补丁包含公开题答案，不放入前端静态目录。不要把 qa124、payload、数据库、真实密钥、浏览器配置或模型缓存提交到仓库。

## 复测和打包

使用项目原有 Python 环境与前端依赖。在项目根目录执行：

~~~powershell
Set-Location backend
python -m pytest -q tests/test_professional.py tests/test_school_library.py tests/test_course_offerings.py tests/test_course_video.py tests/test_offering_guide.py tests/test_practice_pack.py
Set-Location ../frontend
node node_modules/typescript/bin/tsc
node node_modules/vite/bin/vite.js build
Set-Location ..
python scripts/build_ai_installer.py --runtime D:\ZXBuild\runtime --ollama D:\ZXBuild\local-ai --models D:\ZXBuild\models --compiler "D:\Inno Setup 7\ISCC.exe" --payload D:\ZXBuild\new124
~~~

替换为本机可信运行时、Ollama、模型及编译器路径，payload 用不存在的新目录。安装后走 GUIDE.md 三端流程。合并前审查暂存内容并在集成分支提交。回滚代码可对该提交执行 git revert，已导入的数据需另行归档或恢复备份。
