> 本文记录第七阶段开发历史。统一版升级、测试及交付以本目录 README 和 TESTS 为准。

# 修改说明与验证记录

## 代码边界

| 文件（仓库相对路径） | 修改 |
|---|---|
| backend/migrations/versions/0052_course_video.py | 新增迁移，基于 0051_public_study，回填旧课时本地视频及原首项视频的断点 |
| backend/app/services/course_video.py | 新增 Video、Checkpoint 校验、链接规范化、有序写入、个人进度及学情 |
| backend/app/services/course_offerings.py | 扩展草稿、课程摘要、课时详情和发布校验，允许纯视频课时，复用现有文件权限 |
| backend/app/api/course_offerings.py | 视频设置、进度、汇总、WebVTT 返回，支持无讲义课时保存学习状态 |
| scripts/demo_courses.py | 兼容新迁移，清理体验课时保护视频记录 |
| scripts/seed_course_videos.py、scripts/course_videos.json | 新增可重复导入、核对及移除工具与分集配置 |
| frontend/src/offerings/VideoDesk.tsx、video-desk.css | 新增编辑、来源选择、排序、切换、倍速、字幕、续播、外站提示、手动完成、观看日期 |
| 同目录 CourseEditor.tsx、model.ts | 编辑器增加明确上传按钮和视频配置，沿用原资料库上传、许可与发布操作 |
| 同目录 CourseCenter.tsx、Player.tsx | 展示关联数量、已知时长、目录视频标记，播放区与首份讲义并存，其他资料仍可打开 |
| 同目录 Report.tsx、StudyGuide.tsx | 视频学情汇总，课程内按日期显示已安排的视频，复用关联知识点的测验与规划 |
| frontend/src/LearningTutor.tsx | 新增可选上下文和明确点击引用按钮，原有辅导模式、同意流程和未交卷限制不变 |
| backend/tests/test_course_video.py、run_offerings_browser.py | 新增接口测试及 --video 入口 |
| frontend/tests/course-video.mjs、video-sources.mjs | 新增站内双分集、原站播放器短时实播测试 |
| frontend/tests/offerings-browser.mjs、offering-guide.mjs | 验证专用上传按钮、引用时间点，并回归原流程 |

## 数据和兼容

- offering_lesson_videos 保存 id、lesson_id、position、config（规范化视频配置 JSON），课时与位置唯一，关联删除级联。原有本地文件不复制。草稿重建，已发布结构锁定。示范导入只补充指定四门课程，不重建章节或课时。
- offering_video_progress 使用 video_id、student_id 复合主键。保存断点、已覆盖区间、累计覆盖秒数、开始及完成状态、计划日期、版本和更新时间。课时记录仍在 offering_progress。课程内的观看日程独立于全局学习目标，不自动重写已接受的学习路径。
- 教师填写视频时长为预计秒数，演示数据使用平台目录时长。浏览器原生视频使用实际播放位置及 played 区间，播放中约每 10 秒、暂停、离开时尝试同步。意外断电或网络中断可能丢失最近进度。不会把 B 站播放器载入推算成观看时长。
- 视频时间点引用由学生主动操作。本地或直链读取当前位置，外站需手填。辅导依据已有知识点与可引用正文，字幕仅作播放辅助。没有知识点或可用资料时，原有测验、辅导限制继续适用。Python 后三节仍为拓展，数据结构原讲义的待审核状态未变。

## 本次实测

| 场景 | 结果 |
|---|---|
| 后端课程、拓展、视频及学习助手 | 14 通过、1 跳过。旧 0050 迁移回退用例仅适用于该迁移头 |
| 0052 迁移与体验导入 | 数据库副本完成 0052 → 0051 → 0052、重复导入、清理和重导入 |
| 前端 | TypeScript 检查与 Vite 生产构建通过 |
| Edge 本地 WebM | 真实 MediaRecorder 测试片段，仅测试过程中创建。上传、教师预览、发布、选课、解码、暂停、刷新续播、讲义、窄屏、教师学情通过 |
| Edge 公开课 | 34 个不同分集全部在本机解码，播放位置超过 1 秒，实际时长与分集目录匹配，详见 sources.md |
| Edge 站内公开课 | 教师配置两段、保存预览、学生加入、点击 B 站播放器播放键、切换第 6 和第 7 分集，两段各超过 2 秒，讲义同屏、手动完成、观看计划刷新保留、窄屏和教师统计通过 |
| 学习助手 | 测验暂存恢复、未交卷限制、答疑引用 08:35、讲义来源、规划生成和重规划通过 |
| 本机 | 运行 scripts/run.py --check 和知行启动.exe，首页 200，未登录访问新视频报表 401。四门课 30 课时、39 关联、34 不同分集，SQLite 完整性正常，外键无异常。升级前后账号、班级成员、选课、课时进度、课时资料与原拓展关联及访问记录双向差集为空 |

端到端操作使用临时师生账号和隔离数据库，启动器验证未使用本机真实用户凭据。播放器测试静音且只验证短时播放，未逐节看完，未验证所有浏览器、网络、第三方平台策略、MOV 编码组合、外部授权直链和字幕文件的真实显示。未进行云模型付费调用。第三方平台可能要求登录、限流、展示广告弹幕或下架视频。B 站内容包括公开分享分集，未核定全部上传者均为院校官方账号。只嵌入原播放器，未下载重传。公开推广前应复核来源、使用范围与课程内容。
