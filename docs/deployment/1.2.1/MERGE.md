# 1.2.1 第 2 至 6 阶段一次合并

适用于 aab769e 基线。AI-2-6.patch 含 14 个文件，119 行新增、21 行移除。不要再叠加第 2、3、4、5 阶段单独补丁。未新增外部接口、数据库迁移或环境变量。安装包单独发放。

- 第二阶段修复快速配置与高级设置的状态同步及密钥输入清空。对应 frontend/src/AiDeployment.tsx 和 QuickAI.tsx。
- 第三阶段修正失败响应计量、课程答疑上下文、调用栈解释与引用约束。对应 backend/app/api/models.py、tutor.py 和 frontend/src/LearningTutor.tsx。
- 第四阶段补充出题图谱结构约束，将可学习星期传为数组，按每日预算拆分主题。对应 backend/app/api/management.py、backend/app/services/learning.py 和 planning.py。
- 第五阶段调整每日测验提示及低分保护。最新每日测验不足 2/3 时，模型不得将该知识点的时间权重降到 100% 以下，预算与实际进度规则仍生效。对应 path_daily_study.py、planning.py。
- 后端测试涉及 test_ai_setup.py、test_offering_guide.py、test_cloud_evidence.py、test_comfortable_schedule.py。第六阶段在 scripts/build_ai_installer.py 更新安装版本和文件名。

解压到仓库外，在干净的仓库根目录执行。先看 git status。若目标分支已合入部分补丁或检查失败，在独立分支从基线创建一次整合提交，再将该提交 cherry-pick 到目标分支并逐处核对冲突。不要强制覆盖同名文件。

~~~powershell
git status --short
git switch -c integration/zhixing-121 aab769e
git apply --check --whitespace=error D:/merge/AI-2-6.patch
git apply --index D:/merge/AI-2-6.patch
git diff --cached --check
git diff --cached --stat
~~~

将路径替换为本地解压位置。检查完成再提交。前端用锁文件安装依赖并执行 npm run build。后端使用项目既有虚拟环境，在 backend 目录执行以下命令。

~~~powershell
python -m pytest -q tests/test_comfortable_schedule.py tests/test_cloud_evidence.py tests/test_cloud_empty_plan.py tests/test_retest_content_review.py tests/test_stage4_cloud.py tests/test_ai_setup.py tests/test_platform.py tests/test_daily_quiz_repair.py tests/test_offering_guide.py tests/test_cloud_contracts.py tests/test_private_source_replan.py
~~~

重新打包需使用干净的 Windows x64 运行时和模型资源，以及 Inno Setup 编译器。构建前确保载荷目标目录不存在，勿把真实数据库、密钥或日志作为构建输入。

~~~powershell
python scripts/build_ai_installer.py --runtime D:/clean/runtime --compiler "D:/Inno Setup 7/ISCC.exe" --payload D:/build/clean121 --ollama D:/clean/local-ai --models D:/clean/models
~~~

输出为 output/installer/Zhixing-Complete-Setup-1.2.1.exe。按 TESTS.md 和 GUIDE.md 做安装回归。
