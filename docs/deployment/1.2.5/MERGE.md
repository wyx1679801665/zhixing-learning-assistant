# 1.2.4 → 1.2.5 修改与合并

基于已发布的 v1.2.4 提交 667e68d0c58a829c795ad212e94ffed41362ebe4 所含应用源码。只更新 12 个文件，保留仓库内已有交付文档。无需重放更早补丁。

| 文件 | 修改 |
|---|---|
| docs/curriculum/companion.json | 六批课程的知识点补充数据，分集标题与地址 |
| backend/app/services/lesson_companion.py | 按知识点、资料和范围匹配，缓存内置数据，管理课程开关 |
| backend/app/services/course_offerings.py | 在已过滤的课时详情附加 companion |
| backend/app/api/professional.py | 管理员统计和开关，师生分类反馈 |
| backend/app/api/tutor.py | 仅本地模式补充例题、解析、课程背景及任务 |
| backend/tests/test_professional.py | 权限、选课、反馈、开关、进度和证据回归 |
| frontend/src/offerings/Companion.tsx | 讲义、例题、实践、试播、反馈和管理统计 |
| 同目录 AdminSchool.tsx、Player.tsx、model.ts | 入口、详情展示和类型 |
| scripts/build_desktop.py、build_ai_installer.py | 打包资源与 1.2.5 安装程序命名 |

## 同步

先确认 git status --short 干净，备份业务数据。在仓库根目录执行，修改补丁实际路径。

~~~powershell
git switch -c integrate/lessons-125
git apply --check D:\ZXMerge\Companion.patch
git apply --index --whitespace=nowarn D:\ZXMerge\Companion.patch
git diff --cached --stat
Set-Location backend
python -m pytest -q tests/test_professional.py tests/test_school_library.py tests/test_course_offerings.py tests/test_course_video.py tests/test_offering_guide.py tests/test_practice_pack.py
Set-Location ../frontend
node node_modules/typescript/bin/tsc
node node_modules/vite/bin/vite.js build
Set-Location ..
python scripts/build_ai_installer.py --runtime D:\ZXBuild\runtime --ollama D:\ZXBuild\local-ai --models D:\ZXBuild\models --compiler "D:\Inno Setup 7\ISCC.exe" --payload D:\ZXBuild\new125
~~~

使用项目原有依赖与干净的 Windows x64 运行时、模型及全新 payload 目录。补丁检查出现冲突时先合并队友修改，重点核对课时可见性和云端授权。空白警告来自行尾和空行。审阅后提交到集成分支，不提交数据库、密钥、模型缓存或验证目录。

未改 Alembic 版本。首次切换开关才创建 lesson_companion_switch，字段 cid 主键、enabled 和 updated。使用现有 audit_logs 存储反馈。程序回退不需要删除开关表。若后续迁移正式接管，应兼容已存在的表。
