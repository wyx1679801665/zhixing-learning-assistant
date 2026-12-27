# 知行 1.2.2 修改及合并

主基线 [知行 1.2.1 · d8f86ba](https://github.com/wyx1679801665/zhixing-learning-assistant/commit/d8f86bad0103a6549f23fcbf2257f5940dd63484)。选择性整合 [TIAN-lab300/my-github · da35b06](https://github.com/TIAN-lab300/my-github/commit/da35b0692fa36f0d0f86893dfd6ac08f5b99006a) 的七个文件并适配现有分支。补丁共 17 个文件，新增 545 行，删除 28 行，包含资源清单重新排版。没有替换双方整仓，无数据库迁移。

## 分阶段修改

1. docs/curriculum/mooc-course-links.json 与 backend/app/services/course_links.py 保留旧 10 个入口，扩至 40 个，支持独立条目日期。内置清单打包到浏览器和后端，按课程编号匹配。
2. frontend/src 下 CourseLearning.tsx、CourseLinks.tsx、CurriculumCatalog.tsx、VideoStudy.tsx 复用原站窗口和测验表单。原版课程页与队友代码存在上下文差异，已手工合入，保留 1.2.1 的教师评审与资料功能。按现有 30 点预选上限处理，按钮说明会替换原选择。
3. offerings/TeacherEditor.tsx 复用教师和学校共用编辑器，两处关联选择均展示拓展信息。offerings/Player.tsx 在预览和学生课时资料区显示匹配内容，优先保留教师已添加的同址资源。无需更新已关联的课程版本。新增 scripts/import_mooc_catalog.py 随可选包分发，详见 GUIDE.md。
4. 复用现有视频窗口、测验、答疑、学习规划。新增入口不向外站同步学习数据，未将未核验视频当作 AI 资料。原有课时视频播放器与学情计量保持原规则。
5. scripts/build_ai_installer.py 升级安装版本和文件名。backend/tests 新增 test_mooc_entries.py，调整 offering_guide_fixture.py、run_offerings_browser.py 使用隔离课程映射。前端 video-study-test.mjs 修正切回 C01 后跳过展开的测试逻辑；frontend/tests 下 admin-editor、teacher-editor、offering-guide 三项浏览器脚本增加资源和按需加载检查。

## 一次性合并

把增量 ZIP 解压至仓库外。以下命令在工作区干净且有 1.2.1 历史的仓库根目录执行，按实际路径替换 D:/merge。先检查当前工作，再新建集成分支。已有队友 da35b06 提交的分支请勿再次直接叠加，建议按以下方式先在 1.2.1 上生成一次提交，再在目标分支 cherry-pick 并核对重叠部分。

~~~powershell
git status --short
git switch -c integration/mooc-122 d8f86bad0103a6549f23fcbf2257f5940dd63484
git apply --check --whitespace=error D:/merge/MOOC-1.2.2.patch
git apply --index D:/merge/MOOC-1.2.2.patch
git diff --cached --check
git diff --cached --stat
~~~

检查完再提交。若检查失败，请先核对分支、补丁是否已应用及锁文件状态，不要强制覆盖。安装程序、测试库、用户配置及依赖不包含在源代码补丁中。前端必须和后端使用同一份清单构建。复现测试见 TESTS.md。

## 重新构建

Windows x64，安装 Node、项目锁定的前端依赖、Python 后端依赖、Inno Setup 和 .NET Framework 编译器。源码目录需要保留 docs/curriculum。请准备不含用户数据的离线资源，目标 payload 目录必须尚不存在。

~~~powershell
Set-Location frontend
npm ci
npm run build
Set-Location ..
python scripts/build_ai_installer.py --runtime D:/clean/runtime --compiler "D:/Inno Setup 7/ISCC.exe" --ollama D:/clean/local-ai --models D:/clean/models --payload D:/build/payload122
~~~

产物为 output/installer/Zhixing-Complete-Setup-1.2.2.exe。可选目录包需保留 scripts/import_mooc_catalog.py、docs/curriculum/bit-cs-all-years-draft.json 和 docs/curriculum/public-sources-catalog.json 的相对路径。
