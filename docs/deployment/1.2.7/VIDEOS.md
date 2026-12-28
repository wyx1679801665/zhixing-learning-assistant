# 1.2.7 视频核对表

主链接去重 349 条，含配套共 367 条。原站记录到播放进度且地址符合检查条件的有 367 条，嵌入进度超过 3 秒的有 366 条。重点主链接中 37 节记录到原站进度至少 30 秒。

采用未登录 Edge 自动试播，复测取成功记录。原站列为跳播前后播放器位置（秒），跳转目标取 65 秒与时长六成的较小值。嵌入列为单独试播的进度，静音，非有效观看时长。时间使用 UTC。地址检查按视频编号和多分集参数进行。未确认包括超时，不能据此认定失效。

## 37 节教学复核清单

依据章节标题、专题范围和讲义任务初筛。下列分集参考仍待教师核听。复核时按导读逐项比对概念与示范，填入实际起止时间、中文讲解情况、缺失步骤和结论。不能覆盖核心步骤时保留拓展标记。原链接用于回退。

|知识点|原片|当前主片|分类|配套|观看任务|
|---|---|---|---|---|---|
|public-C07-K010 数组及字符串访问|[微型计算机原理之指令系统-串操作指令](https://www.bilibili.com/video/BV19i4y1d767/?p=1)|[微型计算机原理之指令系统-串操作指令](https://www.bilibili.com/video/BV19i4y1d767/?p=1)|分集参考|[8086数据寻址方式](https://www.bilibili.com/video/BV1GP4y1j73y/?p=1)|记录每次访问的地址和步长。字符串还要单独标出长度或终止条件。|
|public-C07-K011 汇编与高级语言对应|[【熟肉】C语言到汇编语言一例](https://www.bilibili.com/video/BV1d54y117af/?p=1)|[【熟肉】C语言到汇编语言一例](https://www.bilibili.com/video/BV1d54y117af/?p=1)|拓展参考|—|对照源语句与指令，标出变量、分支和返回位置。编译优化可能改变对应关系。|
|public-C13-K009 多核与并行体系|[【极客湾云飞】手机为何使用大核+小核？如果全用小核呢？](https://www.bilibili.com/video/BV1ZQU6YgEJp/?p=1)|[3-教学录像-并行计算机系统及结构模型（I）](https://www.bilibili.com/video/BV1U7411N78e/?p=3)|拓展参考|[【极客湾云飞】手机为何使用大核+小核？如果全用小核呢？](https://www.bilibili.com/video/BV1ZQU6YgEJp/?p=1)|先分清处理器和存储组织，再看不同核心的分工。用四核带宽练习检验扩展瓶颈。|
|public-C13-K010 体系结构权衡|[【计算机组成原理】快速记忆及计算计算机性能指标：主频, CPI, IPS](https://www.bilibili.com/video/BV1fu4WzmEsU/?p=1)|[计算机体系结构-CPU性能计算，CPI的计算](https://www.bilibili.com/video/BV1fuUjBcEmf/?p=1)|分集参考|[【计算机组成原理】快速记忆及计算计算机性能指标：主频, CPI, IPS](https://www.bilibili.com/video/BV1fu4WzmEsU/?p=1)|跟着示例算平均周期和运行时间，再用实践题补充能耗比较。|
|public-C14-K009 复杂性类别|[【作业】P问题，NP问题，NPH问题，NPC问题介绍](https://www.bilibili.com/video/BV1pF41127B3/?p=1)|[【作业】P问题，NP问题，NPH问题，NPC问题介绍](https://www.bilibili.com/video/BV1pF41127B3/?p=1)|分集参考|—|区分判定与求解，记录验证候选解所需的步骤。类别之间的包含关系还需对照讲义。|
|public-C16-K002 程序契约与不变量|[2-6 循环不变量](https://www.bilibili.com/video/BV1LN411p7K3/?p=1)|[2-6 循环不变量](https://www.bilibili.com/video/BV1LN411p7K3/?p=1)|拓展参考|—|识别循环入口、循环体与出口。补写函数的前置条件和后置条件。|
|public-C17-K003 技术选型|[消息队列如何技术选型？RabbitMQ&Kafka&RocketMQ各有什么优缺点？](https://www.bilibili.com/video/BV15j421f7Ni/?p=1)|[消息队列如何技术选型？RabbitMQ&Kafka&RocketMQ各有什么优缺点？](https://www.bilibili.com/video/BV15j421f7Ni/?p=1)|分集参考|[质量属性/效用树/软件架构评估-软件体系结构-西安电子厂](https://www.bilibili.com/video/BV1Nxg4eTEpQ/?p=1)|从消息队列的选型迁移到课程项目，先列不可妥协的约束，再比较性能与维护成本。|
|public-C18-K004 开题论证|[如何撰写开题报告2——四段法写清楚研究意义](https://www.bilibili.com/video/BV1t3WtekE7d/?p=1)|[本科毕业设计——开题报告](https://www.bilibili.com/video/BV1W34y1473W/?p=1)|分集参考|[如何撰写开题报告2——四段法写清楚研究意义](https://www.bilibili.com/video/BV1t3WtekE7d/?p=1)|从开题示例中提取问题、方法和可行性证据，再补充数据不可用时的备选路线。|
|public-C20-K010 视觉系统误差分析|[机器学习期末——混淆矩阵](https://www.bilibili.com/video/BV1Zi4y1B7Ey/?p=1)|[机器学习期末——混淆矩阵](https://www.bilibili.com/video/BV1Zi4y1B7Ey/?p=1)|拓展参考|—|从混淆矩阵找误报与漏报。再按照明和遮挡分组，判断错误集中在哪类画面。|
|public-C22-K010 探索与离线评价|[上海交大张伟楠强化学习课程第13讲：离线强化学习](https://www.bilibili.com/video/BV1Qopze2EYU/?p=1)|[上海交大张伟楠强化学习课程第13讲：离线强化学习](https://www.bilibili.com/video/BV1Qopze2EYU/?p=1)|分集参考|[上海交大张伟楠强化学习课程第2讲：探索与利用](https://www.bilibili.com/video/BV1jaHfekE2U/?p=1)|先看历史数据如何限制可选动作，再比较在线探索和离线策略评估的区别。|
|public-C23-K010 任务评价与偏差|[BLEU score 机器翻译评价指标](https://www.bilibili.com/video/BV1Jb411W7ah/?p=1)|[BLEU score 机器翻译评价指标](https://www.bilibili.com/video/BV1Jb411W7ah/?p=1)|拓展参考|—|从翻译评分入手，再把结果按文本长度、语种或群体拆开，观察总体分数掩盖了什么。|
|public-C24-K005 Web安全|[Web应用防火墙](https://www.bilibili.com/video/BV1tz4y147nU/?p=1)|[Web应用防火墙](https://www.bilibili.com/video/BV1tz4y147nU/?p=1)|拓展参考|—|认识应用防火墙的防护位置，再列出服务端仍须独立完成的授权与输入检查。|
|public-C24-K009 安全测试授权边界|[网络安全法律法规](https://www.bilibili.com/video/BV19nXCBGEA3/?p=1)|[网络安全法律法规](https://www.bilibili.com/video/BV19nXCBGEA3/?p=1)|拓展参考|—|关注法律与授权范围的区别。书面授权仍需写明系统、期限、允许操作及停止条件。|
|public-C25-K001 安全定义与攻击模型|[信息安全三元组CIA简介](https://www.bilibili.com/video/BV1NA411G7aS/?p=1)|[信息安全三元组CIA简介](https://www.bilibili.com/video/BV1NA411G7aS/?p=1)|拓展参考|[第四章 网络安全体系与安全模型](https://www.bilibili.com/video/BV172YizYEmZ/?p=1)|从保密性、完整性、可用性出发，补列受保护对象与可信边界。|
|public-C25-K005 公钥密码|[HTTPS是什么？加密原理和证书。SSL/TLS握手过程](https://www.bilibili.com/video/BV1KY411x7Jp/?p=1)|[现代密码学｜公钥密码体制概述](https://www.bilibili.com/video/BV1P34y1B72L/?p=1)|分集参考|[HTTPS是什么？加密原理和证书。SSL/TLS握手过程](https://www.bilibili.com/video/BV1KY411x7Jp/?p=1)|先区分公钥与私钥的用途，再对照证书案例说明身份如何核验。只需纸面分析。|
|public-C25-K008 密钥交换|[76-密钥分配](https://www.bilibili.com/video/BV1qB4y1a7Xm/?p=1)|[76-密钥分配](https://www.bilibili.com/video/BV1qB4y1a7Xm/?p=1)|拓展参考|—|对照密钥分配与会话协商，说明为什么还要验证通信双方的身份。|
|public-C25-K010 协议安全分析|[HTTPS是什么？加密原理和证书。SSL/TLS握手过程](https://www.bilibili.com/video/BV1KY411x7Jp/?p=1)|[HTTPS是什么？加密原理和证书。SSL/TLS握手过程](https://www.bilibili.com/video/BV1KY411x7Jp/?p=1)|拓展参考|—|用证书校验流程解释服务名不匹配时为什么应停止连接。|
|public-C26-K007 故障恢复|[数据库系统-分布式数据库](https://www.bilibili.com/video/BV11x4y147Qz/?p=1)|[6.5 具有检查点的恢复技术.mp4](https://www.bilibili.com/video/BV11Z4y147hQ/?p=1)|分集参考|[根据日志记录进行故障恢复、写出恢复后的数值](https://www.bilibili.com/video/BV18RXPYTEma/?p=1)|先圈出检查点位置与已提交前缀，再按日志实例求恢复结果。分布式副本的追赶还需结合讲义。|
|public-C27-K010 成本与可靠性|[阿里云ACP弹性计算-ESS弹性伸缩](https://www.bilibili.com/video/BV1A7rVBCE5k/?p=1)|[阿里云ACP弹性计算-ESS弹性伸缩](https://www.bilibili.com/video/BV1A7rVBCE5k/?p=1)|拓展参考|—|弹性伸缩可以调节实例数。请分别计算高峰与低谷成本，并检查单台退出后的服务容量。|
|public-C28-K010 渲染评价|[3dmax渲染后出现很多噪点是什么原因？为什么出现噪点？怎么解决？](https://www.bilibili.com/video/BV1JL39zwEfa/?p=1)|[3dmax渲染后出现很多噪点是什么原因？为什么出现噪点？怎么解决？](https://www.bilibili.com/video/BV1JL39zwEfa/?p=1)|拓展参考|—|把采样噪点当作一种质量问题。比较同场景的细节、噪声和耗时，避免只凭观感。|
|public-C29-K009 交互媒体|[原型效果规范设计之交互文档项目化](https://www.bilibili.com/video/BV1SL411B7hj/?p=1)|[交互动画--按钮控制动画](https://www.bilibili.com/video/BV18n4y1d7jL/?p=1)|拓展参考|[原型效果规范设计之交互文档项目化](https://www.bilibili.com/video/BV1SL411B7hj/?p=1)|记录点击前、播放中、返回后的状态。再把按钮交互迁移到视频分支，检查字幕与恢复位置。|
|public-C30-K001 以用户为中心设计|[好的设计不仅关乎美学，还关乎同理心](https://www.bilibili.com/video/BV1QXUkz2EaU/?p=1)|[【2.5】--用户画像－明确为谁而设计](https://www.bilibili.com/video/BV14A411n7kV/?p=6)|拓展参考|[【2.4】--交互设计流程](https://www.bilibili.com/video/BV14A411n7kV/?p=5)|从用户画像提取环境限制，再设计一个能验证使用场景的任务。|
|public-C30-K003 任务分析|[XD案例1-新用户注册页面](https://www.bilibili.com/video/BV13A4FzvEGo/?p=1)|[【3.4】--分析用户任务](https://www.bilibili.com/video/BV14A411n7kV/?p=18)|分集参考|[需求拆解总混乱？吃透用户故事 + 故事地图，产品设计不踩坑](https://www.bilibili.com/video/BV1PJzZBPEuC/?p=1)|记录目标、子任务与成功信号。将例子迁移到换班流程，补上失败分支。|
|public-C30-K004 交互模型|[VibeCoding做UI必会的概念：心智模型](https://www.bilibili.com/video/BV1Bc2Ez7Ea2/?p=1)|[【2.6】--交互模型－梳理用户与产品功能之间的关系](https://www.bilibili.com/video/BV14A411n7kV/?p=7)|分集参考|[【5.18】--界面元素交互逻辑3-操作与反馈](https://www.bilibili.com/video/BV14A411n7kV/?p=63)|先画用户与功能之间的关系，再给每个操作配上预期反馈。区分点击和提交成功。|
|public-C30-K010 隐私与设计伦理|[手机APP权限，会不会窃取我们隐私？](https://www.bilibili.com/video/BV1s44y1i75X/?p=1)|[手机APP权限，会不会窃取我们隐私？](https://www.bilibili.com/video/BV1s44y1i75X/?p=1)|拓展参考|—|将应用权限对应到具体功能，说明拒绝授权后哪些基础功能仍应可用。|
|public-C31-K009 交叉编译与调试|[交叉编译器安装，ARM-Linux完全入门，用最快的路径实现单片机到ARM-Linux的过度！](https://www.bilibili.com/video/BV1LWioYnEZZ/?p=1)|[交叉编译器安装，ARM-Linux完全入门，用最快的路径实现单片机到ARM-Linux的过度！](https://www.bilibili.com/video/BV1LWioYnEZZ/?p=1)|拓展参考|—|区分运行编译器的主机和运行产物的开发板，补充目标端调试检查表。|
|public-C31-K010 功耗与可靠性|[低功耗设计（1）--电流（功耗）测量分析工具](https://www.bilibili.com/video/BV13ZSTznEev/?p=1)|[STM32低功耗模式之睡眠、停止、待机](https://www.bilibili.com/video/BV1p24y1a79M/?p=1)|分集参考|[低功耗设计（1）--电流（功耗）测量分析工具](https://www.bilibili.com/video/BV13ZSTznEev/?p=1)|比较睡眠、停止、待机的唤醒要求，核对节电是否牺牲响应时限。|
|public-C32-K004 消息传递|[27-教学录像-分布存储系统并行编程（I）](https://www.bilibili.com/video/BV1U7411N78e/?p=27)|[第3讲 mpi常用函数及并行模式示例](https://www.bilibili.com/video/BV1kT421e7sT/?p=3)|分集参考|[27-教学录像-分布存储系统并行编程（I）](https://www.bilibili.com/video/BV1U7411N78e/?p=27)|定位发送、接收和进程编号。按讲义中的标签不一致情境追踪消息。|
|public-C32-K006 同步与通信|[24-教学录像-共享存储系统并行编程（I）](https://www.bilibili.com/video/BV1U7411N78e/?p=24)|[14-教学录像-基本通信操作](https://www.bilibili.com/video/BV1U7411N78e/?p=14)|分集参考|[24-教学录像-共享存储系统并行编程（I）](https://www.bilibili.com/video/BV1U7411N78e/?p=24)|先读通信操作的前置条件，再区分必须等待全组和只保护一次写入的场景。|
|public-C32-K007 负载均衡|[硬核讲解负载均衡以及服务应用负载均衡的架构设计](https://www.bilibili.com/video/BV1zb4y1W7Ki/?p=1)|[硬核讲解负载均衡以及服务应用负载均衡的架构设计](https://www.bilibili.com/video/BV1zb4y1W7Ki/?p=1)|拓展参考|[15-教学录像-并行算法的一般设计过程](https://www.bilibili.com/video/BV1U7411N78e/?p=15)|将服务请求类比为并行任务，按工作量比较最忙节点与空闲节点。|
|public-C33-K001 系统规格|[SoC系统设计与验证全流程详解（入门到实战）](https://www.bilibili.com/video/BV12XDrBRE5w/?p=1)|[SoC系统设计与验证全流程详解（入门到实战）](https://www.bilibili.com/video/BV12XDrBRE5w/?p=1)|拓展参考|—|从设计流程提取外部接口、时钟和吞吐量要求，把每项改写成可测条件。|
|public-C34-K003 转换系统|[SFC状态转移图超详细使用教程](https://www.bilibili.com/video/BV1q2s6ecE3Z/?p=1)|[SFC状态转移图超详细使用教程](https://www.bilibili.com/video/BV1q2s6ecE3Z/?p=1)|拓展参考|—|从状态图提取初始状态、动作和后继状态，再标出不可达的部分。|
|public-C34-K005 模型检测|[uppeal 模型检测工具的学习for：初学者](https://www.bilibili.com/video/BV1MA41127MU/?p=1)|[uppeal 模型检测工具的学习for：初学者](https://www.bilibili.com/video/BV1MA41127MU/?p=1)|分集参考|—|记录工具中的初始状态和转移条件，再手绘一条反例路径与工具结果对照。|
|public-C34-K008 精化|缺口|[【数据结构】环形缓冲区介绍，原理讲解+代码实现。（内核__嵌入式__c语言数组）](https://www.bilibili.com/video/BV1vi4y1277v/?p=1)|拓展参考|[数据结构-2-抽象数据类型-清晰讲解了抽象的含义、数据类型的含义、抽象数据类型的本质与实例的实现](https://www.bilibili.com/video/BV1F4G3zmE7L/?p=1)|这是具体实现示范。画出环形数组和逻辑队列的对应关系，再按讲义验证每次操作。视频不单独证明精化。|
|public-C34-K010 状态空间问题|缺口|[人工智能-八数码问题](https://www.bilibili.com/video/BV1GZhmetETs/?p=1)|拓展参考|[人工智能—启发式搜索（八数码问题）](https://www.bilibili.com/video/BV1k7rfBgEQC/?p=1)|以八数码为状态图示例。画出一次合法移动，区分候选排列与实际可达状态。状态爆炸和约简请结合讲义。|
|public-C35-K010 组合证明|[野人学派┃重复组合数公式证明(一)┃书到用时方恨少](https://www.bilibili.com/video/BV1pp4y1F7mM/?p=1)|[高中数学与组合数有关的证明，不会做不用怕！老师带你回忆！](https://www.bilibili.com/video/BV1wq4y1L7zv/?p=1)|拓展参考|—|用组合数证明练习拆解等式。再完成讲义中的队长双计数，说明为何没有重计。|
|public-C36-K008 无政府价格|[【数之道 12】路越修越堵？反常识的<布雷斯悖论>](https://www.bilibili.com/video/BV1j44y1r7QM/?p=1)|[【数之道 12】路越修越堵？反常识的<布雷斯悖论>](https://www.bilibili.com/video/BV1j44y1r7QM/?p=1)|拓展参考|—|布雷斯悖论展示个体选择与整体效率的差异。另算最差均衡成本与最优成本的比值。|

## 播放记录

|链接|原站位置|原站时间|嵌入位置|嵌入时间|
|---|---|---|---|---|
|[BV11EqZYiEAM?p=1](https://www.bilibili.com/video/BV11EqZYiEAM/?p=1)|5.01 → 65|2026-12-28T15:39:02.714Z|6.17|2026-12-28T15:30:05.227Z|
|[BV11Y411B77o?p=1](https://www.bilibili.com/video/BV11Y411B77o/?p=1)|5.03 → 66.89|2026-12-28T15:52:51.107Z|6.18|2026-12-28T15:40:44.495Z|
|[BV11Z4y147hQ?p=1](https://www.bilibili.com/video/BV11Z4y147hQ/?p=1)|30.02 → 67.88|2026-12-28T15:30:45.739Z|5.93|2026-12-28T15:35:06.424Z|
|[BV11Z5Y6kEMR?p=19](https://www.bilibili.com/video/BV11Z5Y6kEMR/?p=19)|5.01 → 65.15|2026-12-28T15:43:10.576Z|5.93|2026-12-28T15:33:10.898Z|
|[BV12N4y1M747?p=1](https://www.bilibili.com/video/BV12N4y1M747/?p=1)|5.03 → 66.5|2026-12-28T16:06:02.415Z|6.22|2026-12-28T15:52:23.477Z|
|[BV12XDrBRE5w?p=1](https://www.bilibili.com/video/BV12XDrBRE5w/?p=1)|30.02 → 67.94|2026-12-28T15:30:33.398Z|5.97|2026-12-28T15:26:03.705Z|
|[BV13E411p7cb?p=12](https://www.bilibili.com/video/BV13E411p7cb/?p=12)|5.02 → 65|2026-12-28T15:50:50.769Z|5.08|2026-12-28T15:38:47.290Z|
|[BV13E411p7cb?p=18](https://www.bilibili.com/video/BV13E411p7cb/?p=18)|5.01 → 65|2026-12-28T15:50:22.987Z|6.17|2026-12-28T15:38:16.935Z|
|[BV13E411p7cb?p=2](https://www.bilibili.com/video/BV13E411p7cb/?p=2)|5.01 → 65|2026-12-28T15:50:48.803Z|6.36|2026-12-28T15:38:55.672Z|
|[BV13E411p7cb?p=29](https://www.bilibili.com/video/BV13E411p7cb/?p=29)|5.02 → 66.76|2026-12-28T15:50:32.531Z|6.21|2026-12-28T15:38:36.304Z|
|[BV13E411p7cb?p=3](https://www.bilibili.com/video/BV13E411p7cb/?p=3)|5.02 → 65|2026-12-28T15:50:14.358Z|6.36|2026-12-28T15:38:27.446Z|
|[BV13E411p7cb?p=6](https://www.bilibili.com/video/BV13E411p7cb/?p=6)|5.03 → 65|2026-12-28T15:49:48.783Z|6.36|2026-12-28T15:38:17.289Z|
|[BV13J41117b9?p=43](https://www.bilibili.com/video/BV13J41117b9/?p=43)|5.02 → 65|2026-12-28T15:58:28.138Z|5.96|2026-12-28T15:46:00.686Z|
|[BV13P411N7r5?p=1](https://www.bilibili.com/video/BV13P411N7r5/?p=1)|5.03 → 65|2026-12-28T16:10:32.335Z|6.22|2026-12-28T15:57:18.711Z|
|[BV13ZSTznEev?p=1](https://www.bilibili.com/video/BV13ZSTznEev/?p=1)|30.02 → 67.95|2026-12-28T15:29:37.679Z|5.93|2026-12-28T15:25:50.865Z|
|[BV13ec1e3ETp?p=1](https://www.bilibili.com/video/BV13ec1e3ETp/?p=1)|5.04 → 65|2026-12-28T16:06:04.305Z|6.25|2026-12-28T15:52:20.254Z|
|[BV13ec1e3ETp?p=13](https://www.bilibili.com/video/BV13ec1e3ETp/?p=13)|5.36 → 66.86|2026-12-28T16:06:24.987Z|6.24|2026-12-28T15:52:47.140Z|
|[BV13ec1e3ETp?p=3](https://www.bilibili.com/video/BV13ec1e3ETp/?p=3)|5.03 → 65.71|2026-12-28T16:06:35.620Z|6.36|2026-12-28T15:52:56.045Z|
|[BV13ec1e3ETp?p=4](https://www.bilibili.com/video/BV13ec1e3ETp/?p=4)|5.03 → 65.71|2026-12-28T16:06:18.301Z|6.26|2026-12-28T15:52:32.053Z|
|[BV13ec1e3ETp?p=5](https://www.bilibili.com/video/BV13ec1e3ETp/?p=5)|5.03 → 65.91|2026-12-28T16:06:23.381Z|6.25|2026-12-28T15:52:39.709Z|
|[BV13v4y1w7yM?p=1](https://www.bilibili.com/video/BV13v4y1w7yM/?p=1)|5.03 → 65.13|2026-12-28T15:45:17.732Z|6.22|2026-12-28T15:34:45.699Z|
|[BV13z1izHE4e?p=1](https://www.bilibili.com/video/BV13z1izHE4e/?p=1)|5.03 → 66.51|2026-12-28T15:46:29.725Z|5.93|2026-12-28T15:35:35.186Z|
|[BV14A411n7kV?p=18](https://www.bilibili.com/video/BV14A411n7kV/?p=18)|30.03 → 67.93|2026-12-28T16:15:34.032Z|6.2|2026-12-28T16:13:41.722Z|
|[BV14A411n7kV?p=5](https://www.bilibili.com/video/BV14A411n7kV/?p=5)|30.03 → 67.89|2026-12-28T16:09:36.686Z|6.19|2026-12-28T16:04:08.814Z|
|[BV14A411n7kV?p=6](https://www.bilibili.com/video/BV14A411n7kV/?p=6)|30.03 → 67.91|2026-12-28T16:15:27.971Z|5.94|2026-12-28T16:13:32.562Z|
|[BV14A411n7kV?p=63](https://www.bilibili.com/video/BV14A411n7kV/?p=63)|30.02 → 65|2026-12-28T16:03:27.285Z|6.18|2026-12-28T16:04:30.908Z|
|[BV14A411n7kV?p=7](https://www.bilibili.com/video/BV14A411n7kV/?p=7)|30.03 → 67.94|2026-12-28T16:15:57.802Z|未确认|—|
|[BV14Anu6RE6m?p=1](https://www.bilibili.com/video/BV14Anu6RE6m/?p=1)|5.07 → 66.52|2026-12-28T15:59:25.586Z|5.96|2026-12-28T15:47:14.302Z|
|[BV14F411d72h?p=1](https://www.bilibili.com/video/BV14F411d72h/?p=1)|5.03 → 66.79|2026-12-28T16:05:31.263Z|5.94|2026-12-28T15:51:54.803Z|
|[BV14z42197x9?p=11](https://www.bilibili.com/video/BV14z42197x9/?p=11)|5.03 → 65.07|2026-12-28T16:09:27.812Z|6.18|2026-12-28T15:56:02.838Z|
|[BV14z42197x9?p=23](https://www.bilibili.com/video/BV14z42197x9/?p=23)|5.04 → 65.72|2026-12-28T16:09:41.540Z|6.18|2026-12-28T15:56:11.683Z|
|[BV14z42197x9?p=5](https://www.bilibili.com/video/BV14z42197x9/?p=5)|5.03 → 65|2026-12-28T16:09:21.231Z|6.18|2026-12-28T15:56:48.671Z|
|[BV14z42197x9?p=65](https://www.bilibili.com/video/BV14z42197x9/?p=65)|30.05 → 67.89|2026-12-28T16:14:27.272Z|6.18|2026-12-28T16:12:58.867Z|
|[BV15dKAzPEAa?p=1](https://www.bilibili.com/video/BV15dKAzPEAa/?p=1)|30.03 → 67.93|2026-12-28T16:14:51.011Z|5.93|2026-12-28T15:58:30.241Z|
|[BV15j421f7Ni?p=1](https://www.bilibili.com/video/BV15j421f7Ni/?p=1)|30.02 → 67.91|2026-12-28T15:35:58.716Z|6.18|2026-12-28T15:27:37.343Z|
|[BV16U4y177gM?p=1](https://www.bilibili.com/video/BV16U4y177gM/?p=1)|5.19 → 66.03|2026-12-28T15:49:49.850Z|6.47|2026-12-28T15:38:09.184Z|
|[BV172YizYEmZ?p=1](https://www.bilibili.com/video/BV172YizYEmZ/?p=1)|30.02 → 67.94|2026-12-28T15:30:32.237Z|5.93|2026-12-28T15:34:53.394Z|
|[BV17J4m1e7bA?p=1](https://www.bilibili.com/video/BV17J4m1e7bA/?p=1)|5.03 → 65|2026-12-28T16:07:06.746Z|5.93|2026-12-28T15:53:35.183Z|
|[BV17LB3BxE9D?p=1](https://www.bilibili.com/video/BV17LB3BxE9D/?p=1)|5.03 → 65.9|2026-12-28T15:52:01.364Z|6.24|2026-12-28T15:39:39.976Z|
|[BV17W41187gL?p=1](https://www.bilibili.com/video/BV17W41187gL/?p=1)|5.03 → 65|2026-12-28T15:54:19.041Z|6.27|2026-12-28T15:42:21.138Z|
|[BV17W41187gL?p=4](https://www.bilibili.com/video/BV17W41187gL/?p=4)|5.03 → 65|2026-12-28T15:54:34.597Z|6.29|2026-12-28T15:42:39.038Z|
|[BV17d4y167h4?p=1](https://www.bilibili.com/video/BV17d4y167h4/?p=1)|5.03 → 65|2026-12-28T15:56:35.562Z|6.11|2026-12-28T15:44:29.041Z|
|[BV18J411J7xa?p=1](https://www.bilibili.com/video/BV18J411J7xa/?p=1)|5.04 → 66.83|2026-12-28T16:07:13.681Z|6.4|2026-12-28T15:53:37.523Z|
|[BV18RXPYTEma?p=1](https://www.bilibili.com/video/BV18RXPYTEma/?p=1)|30.02 → 67.94|2026-12-28T15:33:16.840Z|5.93|2026-12-28T15:36:06.125Z|
|[BV18h411r7Z7?p=12](https://www.bilibili.com/video/BV18h411r7Z7/?p=12)|5.02 → 65.12|2026-12-28T16:02:48.657Z|5.93|2026-12-28T15:50:15.640Z|
|[BV18h411r7Z7?p=16](https://www.bilibili.com/video/BV18h411r7Z7/?p=16)|5.04 → 65|2026-12-28T16:05:15.702Z|5.93|2026-12-28T15:51:42.033Z|
|[BV18h411r7Z7?p=18](https://www.bilibili.com/video/BV18h411r7Z7/?p=18)|5.02 → 65|2026-12-28T16:02:56.917Z|5.93|2026-12-28T15:50:36.237Z|
|[BV18h411r7Z7?p=2](https://www.bilibili.com/video/BV18h411r7Z7/?p=2)|5.02 → 65|2026-12-28T16:02:20.339Z|6.13|2026-12-28T15:49:51.021Z|
|[BV18h411r7Z7?p=5](https://www.bilibili.com/video/BV18h411r7Z7/?p=5)|5.0 → 65|2026-12-28T16:02:33.940Z|6.13|2026-12-28T15:50:06.713Z|
|[BV18n4y1d7jL?p=1](https://www.bilibili.com/video/BV18n4y1d7jL/?p=1)|30.02 → 67.94|2026-12-28T15:31:15.043Z|5.93|2026-12-28T15:35:47.377Z|
|[BV19E411D78Q?p=18](https://www.bilibili.com/video/BV19E411D78Q/?p=18)|5.02 → 66.2|2026-12-28T15:41:59.161Z|5.96|2026-12-28T15:32:26.085Z|
|[BV19E411D78Q?p=21](https://www.bilibili.com/video/BV19E411D78Q/?p=21)|5.02 → 66.28|2026-12-28T15:42:26.203Z|6.2|2026-12-28T15:32:32.352Z|
|[BV19E411D78Q?p=38](https://www.bilibili.com/video/BV19E411D78Q/?p=38)|5.02 → 67.02|2026-12-28T15:42:22.742Z|6.2|2026-12-28T15:32:43.941Z|
|[BV19E411D78Q?p=48](https://www.bilibili.com/video/BV19E411D78Q/?p=48)|5.02 → 66.02|2026-12-28T15:42:23.895Z|6.2|2026-12-28T15:32:51.614Z|
|[BV19E411D78Q?p=57](https://www.bilibili.com/video/BV19E411D78Q/?p=57)|30.04 → 67.94|2026-12-28T16:10:52.615Z|5.96|2026-12-28T15:59:57.241Z|
|[BV19E411D78Q?p=74](https://www.bilibili.com/video/BV19E411D78Q/?p=74)|5.02 → 66.5|2026-12-28T15:42:55.294Z|6.2|2026-12-28T15:59:56.559Z|
|[BV19E411D78Q?p=85](https://www.bilibili.com/video/BV19E411D78Q/?p=85)|5.02 → 65|2026-12-28T15:42:50.883Z|5.97|2026-12-28T15:33:01.867Z|
|[BV19E411D78Q?p=89](https://www.bilibili.com/video/BV19E411D78Q/?p=89)|5.02 → 65|2026-12-28T15:43:17.854Z|5.96|2026-12-28T15:33:13.457Z|
|[BV19E411D78Q?p=9](https://www.bilibili.com/video/BV19E411D78Q/?p=9)|5.02 → 65.38|2026-12-28T15:41:58.266Z|5.96|2026-12-28T15:32:16.000Z|
|[BV19i4y1d767?p=1](https://www.bilibili.com/video/BV19i4y1d767/?p=1)|30.02 → 67.92|2026-12-28T15:28:06.650Z|5.94|2026-12-28T15:25:27.696Z|
|[BV19nXCBGEA3?p=1](https://www.bilibili.com/video/BV19nXCBGEA3/?p=1)|30.02 → 67.94|2026-12-28T15:32:22.491Z|5.93|2026-12-28T15:26:45.600Z|
|[BV19pxueuEqa?p=1](https://www.bilibili.com/video/BV19pxueuEqa/?p=1)|5.03 → 66.49|2026-12-28T16:08:37.163Z|6.18|2026-12-28T15:55:13.407Z|
|[BV1A7rVBCE5k?p=1](https://www.bilibili.com/video/BV1A7rVBCE5k/?p=1)|30.02 → 63.54|2026-12-28T15:31:36.616Z|6.21|2026-12-28T15:26:28.291Z|
|[BV1A8411i7Vb?p=21](https://www.bilibili.com/video/BV1A8411i7Vb/?p=21)|5.04 → 65.32|2026-12-28T15:49:26.392Z|5.93|2026-12-28T15:37:55.107Z|
|[BV1A8411i7Vb?p=24](https://www.bilibili.com/video/BV1A8411i7Vb/?p=24)|30.03 → 67.93|2026-12-28T16:05:43.855Z|5.93|2026-12-28T15:37:47.108Z|
|[BV1AL4y1b7er?p=1](https://www.bilibili.com/video/BV1AL4y1b7er/?p=1)|5.03 → 65|2026-12-28T15:49:27.159Z|6.22|2026-12-28T15:37:55.015Z|
|[BV1Az421m7Wc?p=1](https://www.bilibili.com/video/BV1Az421m7Wc/?p=1)|5.02 → 66.17|2026-12-28T15:44:13.510Z|5.93|2026-12-28T15:33:58.619Z|
|[BV1B44y1C7m1?p=1](https://www.bilibili.com/video/BV1B44y1C7m1/?p=1)|5.02 → 66.7|2026-12-28T16:05:53.094Z|6.79|2026-12-28T15:52:08.122Z|
|[BV1BE411D7ii?p=11](https://www.bilibili.com/video/BV1BE411D7ii/?p=11)|5.11 → 65|2026-12-28T15:59:01.564Z|6.18|2026-12-28T15:46:36.899Z|
|[BV1BE411D7ii?p=12](https://www.bilibili.com/video/BV1BE411D7ii/?p=12)|5.01 → 67.18|2026-12-28T15:39:20.974Z|6.18|2026-12-28T15:46:26.973Z|
|[BV1BE411D7ii?p=36](https://www.bilibili.com/video/BV1BE411D7ii/?p=36)|5.02 → 65|2026-12-28T15:40:06.631Z|5.93|2026-12-28T15:30:50.538Z|
|[BV1BE411D7ii?p=40](https://www.bilibili.com/video/BV1BE411D7ii/?p=40)|5.02 → 66.68|2026-12-28T15:40:06.394Z|6.15|2026-12-28T15:30:44.438Z|
|[BV1BE411D7ii?p=44](https://www.bilibili.com/video/BV1BE411D7ii/?p=44)|5.02 → 65.8|2026-12-28T15:39:25.715Z|5.97|2026-12-28T15:30:13.031Z|
|[BV1BE411D7ii?p=54](https://www.bilibili.com/video/BV1BE411D7ii/?p=54)|5.0 → 65|2026-12-28T15:39:45.249Z|6.16|2026-12-28T15:30:32.555Z|
|[BV1BE411D7ii?p=56](https://www.bilibili.com/video/BV1BE411D7ii/?p=56)|5.01 → 65|2026-12-28T15:39:42.440Z|5.96|2026-12-28T15:46:26.705Z|
|[BV1BE411D7ii?p=57](https://www.bilibili.com/video/BV1BE411D7ii/?p=57)|5.03 → 66.0|2026-12-28T15:59:07.571Z|5.97|2026-12-28T15:46:37.477Z|
|[BV1BE411D7ii?p=58](https://www.bilibili.com/video/BV1BE411D7ii/?p=58)|5.01 → 65|2026-12-28T15:40:27.778Z|5.96|2026-12-28T15:59:47.564Z|
|[BV1BE411D7ii?p=68](https://www.bilibili.com/video/BV1BE411D7ii/?p=68)|5.0 → 65|2026-12-28T15:40:29.235Z|5.96|2026-12-28T15:31:00.798Z|
|[BV1BE411D7ii?p=9](https://www.bilibili.com/video/BV1BE411D7ii/?p=9)|5.01 → 65|2026-12-28T15:40:07.685Z|5.96|2026-12-28T15:30:44.071Z|
|[BV1BW411n7gw?p=11](https://www.bilibili.com/video/BV1BW411n7gw/?p=11)|5.03 → 65|2026-12-28T15:52:37.799Z|6.29|2026-12-28T15:40:38.445Z|
|[BV1BW411n7gw?p=13](https://www.bilibili.com/video/BV1BW411n7gw/?p=13)|5.03 → 65.28|2026-12-28T15:52:49.472Z|6.3|2026-12-28T15:40:43.835Z|
|[BV1BW411n7gw?p=2](https://www.bilibili.com/video/BV1BW411n7gw/?p=2)|5.02 → 66.38|2026-12-28T15:48:13.939Z|4.91|2026-12-28T15:36:45.457Z|
|[BV1BW411n7gw?p=20](https://www.bilibili.com/video/BV1BW411n7gw/?p=20)|5.02 → 65|2026-12-28T15:50:47.181Z|6.29|2026-12-28T15:38:52.085Z|
|[BV1BW411n7gw?p=27](https://www.bilibili.com/video/BV1BW411n7gw/?p=27)|5.03 → 65|2026-12-28T15:52:57.695Z|6.29|2026-12-28T15:41:04.524Z|
|[BV1BW411n7gw?p=3](https://www.bilibili.com/video/BV1BW411n7gw/?p=3)|5.03 → 65|2026-12-28T15:52:16.378Z|6.21|2026-12-28T15:40:14.355Z|
|[BV1BW411n7gw?p=49](https://www.bilibili.com/video/BV1BW411n7gw/?p=49)|5.02 → 65|2026-12-28T15:53:14.590Z|6.73|2026-12-28T16:00:08.499Z|
|[BV1BW411n7gw?p=5](https://www.bilibili.com/video/BV1BW411n7gw/?p=5)|5.03 → 65|2026-12-28T15:52:29.456Z|6.29|2026-12-28T15:40:20.181Z|
|[BV1BW411n7gw?p=8](https://www.bilibili.com/video/BV1BW411n7gw/?p=8)|5.02 → 66.15|2026-12-28T15:52:33.316Z|6.21|2026-12-28T15:40:21.449Z|
|[BV1BW411n7gw?p=98](https://www.bilibili.com/video/BV1BW411n7gw/?p=98)|5.03 → 65.39|2026-12-28T15:48:24.602Z|6.29|2026-12-28T15:37:09.170Z|
|[BV1Bdm2B7Eev?p=10](https://www.bilibili.com/video/BV1Bdm2B7Eev/?p=10)|5.02 → 65.96|2026-12-28T15:58:08.783Z|5.93|2026-12-28T15:45:37.574Z|
|[BV1Bdm2B7Eev?p=12](https://www.bilibili.com/video/BV1Bdm2B7Eev/?p=12)|5.03 → 65.63|2026-12-28T15:58:54.316Z|5.94|2026-12-28T15:46:14.504Z|
|[BV1Bdm2B7Eev?p=13](https://www.bilibili.com/video/BV1Bdm2B7Eev/?p=13)|5.02 → 66.81|2026-12-28T15:58:11.444Z|5.93|2026-12-28T15:45:40.045Z|
|[BV1Bdm2B7Eev?p=26](https://www.bilibili.com/video/BV1Bdm2B7Eev/?p=26)|5.01 → 65|2026-12-28T15:58:11.796Z|5.93|2026-12-28T15:45:35.139Z|
|[BV1Bdm2B7Eev?p=50](https://www.bilibili.com/video/BV1Bdm2B7Eev/?p=50)|5.02 → 66.55|2026-12-28T15:58:42.948Z|5.93|2026-12-28T15:46:10.510Z|
|[BV1Bdm2B7Eev?p=62](https://www.bilibili.com/video/BV1Bdm2B7Eev/?p=62)|5.01 → 65.38|2026-12-28T15:58:32.643Z|5.93|2026-12-28T15:45:59.957Z|
|[BV1C8411s7gj?p=1](https://www.bilibili.com/video/BV1C8411s7gj/?p=1)|30.04 → 67.89|2026-12-28T16:12:43.023Z|6.25|2026-12-28T16:12:13.303Z|
|[BV1CCpkzYEAk?p=1](https://www.bilibili.com/video/BV1CCpkzYEAk/?p=1)|5.03 → 67.01|2026-12-28T16:07:15.660Z|5.96|2026-12-28T15:53:51.278Z|
|[BV1CE411S7xf?p=17](https://www.bilibili.com/video/BV1CE411S7xf/?p=17)|5.03 → 66.4|2026-12-28T16:05:09.551Z|5.97|2026-12-28T15:51:38.620Z|
|[BV1CE411S7xf?p=31](https://www.bilibili.com/video/BV1CE411S7xf/?p=31)|5.03 → 65|2026-12-28T16:05:12.098Z|5.96|2026-12-28T15:51:44.478Z|
|[BV1CE411S7xf?p=43](https://www.bilibili.com/video/BV1CE411S7xf/?p=43)|5.02 → 65|2026-12-28T16:05:41.293Z|5.96|2026-12-28T15:52:02.208Z|
|[BV1Cg41127CB?p=1](https://www.bilibili.com/video/BV1Cg41127CB/?p=1)|5.02 → 65|2026-12-28T16:03:23.719Z|5.93|2026-12-28T15:50:34.311Z|
|[BV1DPLU6fE9K?p=1](https://www.bilibili.com/video/BV1DPLU6fE9K/?p=1)|5.02 → 65.76|2026-12-28T15:47:16.039Z|5.93|2026-12-28T15:49:00.227Z|
|[BV1DW411x7GP?p=105](https://www.bilibili.com/video/BV1DW411x7GP/?p=105)|5.03 → 65|2026-12-28T15:46:00.591Z|5.93|2026-12-28T15:35:21.691Z|
|[BV1DW411x7GP?p=166](https://www.bilibili.com/video/BV1DW411x7GP/?p=166)|5.04 → 65|2026-12-28T15:46:21.458Z|6.14|2026-12-28T15:35:25.929Z|
|[BV1DW411x7GP?p=70](https://www.bilibili.com/video/BV1DW411x7GP/?p=70)|30.04 → 67.94|2026-12-28T16:04:11.871Z|5.96|2026-12-28T15:35:12.368Z|
|[BV1DW411x7GP?p=73](https://www.bilibili.com/video/BV1DW411x7GP/?p=73)|5.13 → 65|2026-12-28T15:56:18.251Z|5.96|2026-12-28T15:44:04.791Z|
|[BV1Dv411K7Fd?p=1](https://www.bilibili.com/video/BV1Dv411K7Fd/?p=1)|5.03 → 67.18|2026-12-28T15:46:17.322Z|5.96|2026-12-28T15:35:30.811Z|
|[BV1Dw4m1e737?p=1](https://www.bilibili.com/video/BV1Dw4m1e737/?p=1)|5.03 → 65|2026-12-28T16:10:45.568Z|5.96|2026-12-28T15:57:27.628Z|
|[BV1F4G3zmE7L?p=1](https://www.bilibili.com/video/BV1F4G3zmE7L/?p=1)|30.02 → 67.94|2026-12-28T15:42:24.582Z|5.93|2026-12-28T15:45:48.622Z|
|[BV1Fg411M7ZS?p=1](https://www.bilibili.com/video/BV1Fg411M7ZS/?p=1)|5.03 → 65|2026-12-28T15:54:21.215Z|5.93|2026-12-28T15:42:14.908Z|
|[BV1GK411f7hN?p=1](https://www.bilibili.com/video/BV1GK411f7hN/?p=1)|5.03 → 66.54|2026-12-28T16:09:41.264Z|6.18|2026-12-28T15:56:14.829Z|
|[BV1GP4y1j73y?p=1](https://www.bilibili.com/video/BV1GP4y1j73y/?p=1)|30.02 → 65|2026-12-28T15:29:15.717Z|5.93|2026-12-28T15:34:24.725Z|
|[BV1GZhmetETs?p=1](https://www.bilibili.com/video/BV1GZhmetETs/?p=1)|30.02 → 67.91|2026-12-28T15:32:21.773Z|6.22|2026-12-28T15:35:50.056Z|
|[BV1Gr4y1u7oe?p=1](https://www.bilibili.com/video/BV1Gr4y1u7oe/?p=1)|5.02 → 66.97|2026-12-28T16:08:22.667Z|5.93|2026-12-28T15:55:02.581Z|
|[BV1Gy4y187BM?p=13](https://www.bilibili.com/video/BV1Gy4y187BM/?p=13)|5.43 → 66.61|2026-12-28T16:07:01.805Z|6.2|2026-12-28T15:53:32.469Z|
|[BV1J44y1o7r6?p=1](https://www.bilibili.com/video/BV1J44y1o7r6/?p=1)|5.04 → 65|2026-12-28T16:05:26.123Z|6.48|2026-12-28T15:51:53.937Z|
|[BV1JKxTeVEax?p=1](https://www.bilibili.com/video/BV1JKxTeVEax/?p=1)|5.03 → 65|2026-12-28T16:09:01.969Z|5.93|2026-12-28T15:55:39.228Z|
|[BV1JL39zwEfa?p=1](https://www.bilibili.com/video/BV1JL39zwEfa/?p=1)|30.02 → 67.94|2026-12-28T15:41:34.191Z|5.93|2026-12-28T15:47:57.871Z|
|[BV1JL4y1x7xC?p=25](https://www.bilibili.com/video/BV1JL4y1x7xC/?p=25)|5.03 → 65|2026-12-28T15:51:04.307Z|6.2|2026-12-28T15:39:01.219Z|
|[BV1JL4y1x7xC?p=27](https://www.bilibili.com/video/BV1JL4y1x7xC/?p=27)|5.06 → 65|2026-12-28T15:51:22.000Z|6.57|2026-12-28T15:39:10.739Z|
|[BV1Jb411W7ah?p=1](https://www.bilibili.com/video/BV1Jb411W7ah/?p=1)|30.02 → 67.94|2026-12-28T15:41:31.649Z|6.27|2026-12-28T15:43:27.352Z|
|[BV1Jv41177ka?p=11](https://www.bilibili.com/video/BV1Jv41177ka/?p=11)|5.03 → 66.85|2026-12-28T16:00:14.547Z|5.93|2026-12-28T15:47:56.336Z|
|[BV1Jv41177ka?p=2](https://www.bilibili.com/video/BV1Jv41177ka/?p=2)|5.03 → 66.11|2026-12-28T15:59:35.748Z|5.93|2026-12-28T15:47:16.884Z|
|[BV1Jv41177ka?p=20](https://www.bilibili.com/video/BV1Jv41177ka/?p=20)|5.03 → 65|2026-12-28T15:59:55.965Z|6.12|2026-12-28T15:47:36.242Z|
|[BV1Jv41177ka?p=23](https://www.bilibili.com/video/BV1Jv41177ka/?p=23)|5.01 → 65|2026-12-28T15:59:44.967Z|5.93|2026-12-28T15:47:28.865Z|
|[BV1K34y1B7hR?p=1](https://www.bilibili.com/video/BV1K34y1B7hR/?p=1)|5.03 → 65.54|2026-12-28T16:01:04.218Z|6.25|2026-12-28T15:49:17.233Z|
|[BV1KA411N7Px?p=1](https://www.bilibili.com/video/BV1KA411N7Px/?p=1)|5.03 → 65|2026-12-28T16:02:01.718Z|6.21|2026-12-28T15:50:38.503Z|
|[BV1KY411x7Jp?p=1](https://www.bilibili.com/video/BV1KY411x7Jp/?p=1)|30.02 → 67.94|2026-12-28T15:33:06.852Z|5.97|2026-12-28T15:26:49.168Z|
|[BV1LN411p7K3?p=1](https://www.bilibili.com/video/BV1LN411p7K3/?p=1)|30.02 → 67.87|2026-12-28T15:27:22.515Z|6.18|2026-12-28T15:57:21.911Z|
|[BV1LWioYnEZZ?p=1](https://www.bilibili.com/video/BV1LWioYnEZZ/?p=1)|30.02 → 67.94|2026-12-28T15:29:07.949Z|5.94|2026-12-28T15:25:50.286Z|
|[BV1Ls411W7PB?p=12](https://www.bilibili.com/video/BV1Ls411W7PB/?p=12)|5.01 → 65|2026-12-28T15:44:32.169Z|4.89|2026-12-28T15:34:07.824Z|
|[BV1Ls411W7PB?p=19](https://www.bilibili.com/video/BV1Ls411W7PB/?p=19)|5.01 → 65.22|2026-12-28T15:44:37.767Z|5.92|2026-12-28T15:34:12.607Z|
|[BV1Ls411W7PB?p=3](https://www.bilibili.com/video/BV1Ls411W7PB/?p=3)|5.02 → 66.78|2026-12-28T15:44:18.352Z|5.92|2026-12-28T15:33:59.372Z|
|[BV1Ls411W7PB?p=36](https://www.bilibili.com/video/BV1Ls411W7PB/?p=36)|5.47 → 65|2026-12-28T15:44:52.771Z|5.92|2026-12-28T15:34:33.204Z|
|[BV1Ls411W7PB?p=51](https://www.bilibili.com/video/BV1Ls411W7PB/?p=51)|5.02 → 65.63|2026-12-28T15:44:37.607Z|6.27|2026-12-28T15:47:25.812Z|
|[BV1Ls411W7PB?p=62](https://www.bilibili.com/video/BV1Ls411W7PB/?p=62)|5.03 → 65|2026-12-28T15:44:56.737Z|5.93|2026-12-28T15:34:28.310Z|
|[BV1M24y1x7mM?p=15](https://www.bilibili.com/video/BV1M24y1x7mM/?p=15)|5.03 → 65|2026-12-28T15:48:06.537Z|5.96|2026-12-28T15:36:46.209Z|
|[BV1M24y1x7mM?p=2](https://www.bilibili.com/video/BV1M24y1x7mM/?p=2)|5.01 → 65|2026-12-28T15:43:17.540Z|5.96|2026-12-28T15:33:20.048Z|
|[BV1M24y1x7mM?p=22](https://www.bilibili.com/video/BV1M24y1x7mM/?p=22)|30.16 → 67.94|2026-12-28T16:05:07.511Z|5.96|2026-12-28T15:36:47.468Z|
|[BV1M24y1x7mM?p=30](https://www.bilibili.com/video/BV1M24y1x7mM/?p=30)|5.01 → 65.26|2026-12-28T16:03:21.688Z|5.96|2026-12-28T15:50:48.472Z|
|[BV1M24y1x7mM?p=32](https://www.bilibili.com/video/BV1M24y1x7mM/?p=32)|5.03 → 65|2026-12-28T16:03:50.389Z|5.96|2026-12-28T15:50:55.428Z|
|[BV1M24y1x7mM?p=34](https://www.bilibili.com/video/BV1M24y1x7mM/?p=34)|5.03 → 65|2026-12-28T16:03:35.216Z|5.96|2026-12-28T15:50:50.358Z|
|[BV1M24y1x7mM?p=35](https://www.bilibili.com/video/BV1M24y1x7mM/?p=35)|30.03 → 67.93|2026-12-28T16:11:57.648Z|5.96|2026-12-28T15:51:11.314Z|
|[BV1M24y1x7mM?p=38](https://www.bilibili.com/video/BV1M24y1x7mM/?p=38)|5.03 → 65.83|2026-12-28T16:04:27.739Z|5.96|2026-12-28T15:51:12.437Z|
|[BV1M24y1x7mM?p=39](https://www.bilibili.com/video/BV1M24y1x7mM/?p=39)|5.03 → 65|2026-12-28T16:04:24.386Z|5.96|2026-12-28T15:51:13.012Z|
|[BV1M24y1x7mM?p=51](https://www.bilibili.com/video/BV1M24y1x7mM/?p=51)|5.35 → 65|2026-12-28T15:48:22.576Z|5.96|2026-12-28T15:37:00.215Z|
|[BV1M24y1x7mM?p=8](https://www.bilibili.com/video/BV1M24y1x7mM/?p=8)|5.02 → 65.84|2026-12-28T15:43:37.281Z|5.96|2026-12-28T15:33:31.370Z|
|[BV1MA41127MU?p=1](https://www.bilibili.com/video/BV1MA41127MU/?p=1)|30.03 → 67.93|2026-12-28T15:35:14.694Z|5.93|2026-12-28T15:27:29.611Z|
|[BV1Ma4y1N7Eg?p=1](https://www.bilibili.com/video/BV1Ma4y1N7Eg/?p=1)|5.02 → 65|2026-12-28T15:43:58.253Z|6.18|2026-12-28T15:33:45.435Z|
|[BV1NA411G7aS?p=1](https://www.bilibili.com/video/BV1NA411G7aS/?p=1)|30.02 → 67.94|2026-12-28T15:32:58.601Z|5.93|2026-12-28T15:26:43.407Z|
|[BV1NXqYYTEqX?p=1](https://www.bilibili.com/video/BV1NXqYYTEqX/?p=1)|5.03 → 66.69|2026-12-28T16:07:31.877Z|6.18|2026-12-28T15:54:06.373Z|
|[BV1Nxg4eTEpQ?p=1](https://www.bilibili.com/video/BV1Nxg4eTEpQ/?p=1)|30.02 → 67.92|2026-12-28T15:29:37.886Z|6.26|2026-12-28T15:34:37.397Z|
|[BV1Nz4y1K7qd?p=1](https://www.bilibili.com/video/BV1Nz4y1K7qd/?p=1)|5.03 → 65.84|2026-12-28T16:01:24.555Z|5.96|2026-12-28T15:49:27.227Z|
|[BV1P34y1B72L?p=1](https://www.bilibili.com/video/BV1P34y1B72L/?p=1)|30.02 → 67.94|2026-12-28T15:30:42.338Z|5.96|2026-12-28T15:35:04.152Z|
|[BV1PJzZBPEuC?p=1](https://www.bilibili.com/video/BV1PJzZBPEuC/?p=1)|30.02 → 67.94|2026-12-28T15:33:28.179Z|5.98|2026-12-28T15:36:16.022Z|
|[BV1PT4y1R7kQ?p=1](https://www.bilibili.com/video/BV1PT4y1R7kQ/?p=1)|5.02 → 65.04|2026-12-28T16:10:19.012Z|5.93|2026-12-28T15:57:00.004Z|
|[BV1Pj411Y75b?p=1](https://www.bilibili.com/video/BV1Pj411Y75b/?p=1)|5.38 → 65.16|2026-12-28T15:50:00.715Z|6.17|2026-12-28T15:38:03.735Z|
|[BV1Pv421k7gU?p=1](https://www.bilibili.com/video/BV1Pv421k7gU/?p=1)|30.03 → 67.91|2026-12-28T16:12:03.401Z|5.96|2026-12-28T15:36:15.116Z|
|[BV1Q5NLzdEqK?p=1](https://www.bilibili.com/video/BV1Q5NLzdEqK/?p=1)|5.17 → 66.61|2026-12-28T16:08:24.585Z|5.93|2026-12-28T15:55:02.071Z|
|[BV1QW411L7tw?p=10](https://www.bilibili.com/video/BV1QW411L7tw/?p=10)|5.02 → 65|2026-12-28T15:48:46.144Z|6.16|2026-12-28T15:37:29.059Z|
|[BV1QW411L7tw?p=2](https://www.bilibili.com/video/BV1QW411L7tw/?p=2)|5.02 → 65.31|2026-12-28T15:48:44.835Z|5.93|2026-12-28T15:37:14.572Z|
|[BV1QW411L7tw?p=26](https://www.bilibili.com/video/BV1QW411L7tw/?p=26)|5.25 → 65.9|2026-12-28T15:49:05.161Z|6.16|2026-12-28T15:37:39.917Z|
|[BV1Qopze2EYU?p=1](https://www.bilibili.com/video/BV1Qopze2EYU/?p=1)|30.01 → 67.86|2026-12-28T15:30:45.357Z|6.22|2026-12-28T15:26:21.111Z|
|[BV1Qy411q7Xq?p=1](https://www.bilibili.com/video/BV1Qy411q7Xq/?p=1)|5.24 → 66.45|2026-12-28T15:59:22.402Z|6.18|2026-12-28T15:47:02.220Z|
|[BV1Rb4y1W7CD?p=1](https://www.bilibili.com/video/BV1Rb4y1W7CD/?p=1)|5.04 → 65.66|2026-12-28T16:06:34.425Z|6.2|2026-12-28T15:52:57.681Z|
|[BV1SK4y1X7jp?p=1](https://www.bilibili.com/video/BV1SK4y1X7jp/?p=1)|5.06 → 65|2026-12-28T15:59:59.033Z|5.97|2026-12-28T15:48:37.253Z|
|[BV1SL411B7hj?p=1](https://www.bilibili.com/video/BV1SL411B7hj/?p=1)|30.02 → 67.94|2026-12-28T15:33:41.709Z|5.93|2026-12-28T15:26:57.007Z|
|[BV1SR4y1T7fu?p=7](https://www.bilibili.com/video/BV1SR4y1T7fu/?p=7)|5.02 → 65|2026-12-28T15:45:02.344Z|6.22|2026-12-28T15:34:39.103Z|
|[BV1Ss4y1F79a?p=1](https://www.bilibili.com/video/BV1Ss4y1F79a/?p=1)|5.02 → 65.59|2026-12-28T16:10:55.145Z|5.93|2026-12-28T15:57:32.736Z|
|[BV1T3411q76H?p=2](https://www.bilibili.com/video/BV1T3411q76H/?p=2)|30.03 → 67.89|2026-12-28T16:04:12.912Z|6.29|2026-12-28T15:35:47.804Z|
|[BV1T84y1C7qy?p=1](https://www.bilibili.com/video/BV1T84y1C7qy/?p=1)|5.02 → 67.28|2026-12-28T16:00:47.989Z|5.93|2026-12-28T15:48:57.215Z|
|[BV1U7411N78e?p=14](https://www.bilibili.com/video/BV1U7411N78e/?p=14)|30.02 → 65|2026-12-28T15:41:19.670Z|6.42|2026-12-28T15:41:40.477Z|
|[BV1U7411N78e?p=15](https://www.bilibili.com/video/BV1U7411N78e/?p=15)|30.02 → 67.94|2026-12-28T15:31:59.884Z|6.3|2026-12-28T15:35:33.119Z|
|[BV1U7411N78e?p=24](https://www.bilibili.com/video/BV1U7411N78e/?p=24)|30.02 → 67.93|2026-12-28T15:29:58.585Z|6.29|2026-12-28T15:26:07.735Z|
|[BV1U7411N78e?p=27](https://www.bilibili.com/video/BV1U7411N78e/?p=27)|30.02 → 67.88|2026-12-28T15:29:32.966Z|6.3|2026-12-28T15:25:52.694Z|
|[BV1U7411N78e?p=3](https://www.bilibili.com/video/BV1U7411N78e/?p=3)|30.02 → 65|2026-12-28T15:42:50.416Z|6.29|2026-12-28T15:43:59.872Z|
|[BV1U7411N78e?p=7](https://www.bilibili.com/video/BV1U7411N78e/?p=7)|5.07 → 65.89|2026-12-28T16:00:48.075Z|6.29|2026-12-28T15:48:47.274Z|
|[BV1U7411N78e?p=9](https://www.bilibili.com/video/BV1U7411N78e/?p=9)|5.03 → 65.01|2026-12-28T16:00:47.666Z|6.29|2026-12-28T15:48:38.931Z|
|[BV1U8411f74f?p=1](https://www.bilibili.com/video/BV1U8411f74f/?p=1)|5.51 → 66.07|2026-12-28T16:08:47.116Z|5.93|2026-12-28T15:55:32.429Z|
|[BV1UK4y1M7oT?p=1](https://www.bilibili.com/video/BV1UK4y1M7oT/?p=1)|5.03 → 65.59|2026-12-28T16:06:53.081Z|5.93|2026-12-28T15:53:18.742Z|
|[BV1Ug411B759?p=1](https://www.bilibili.com/video/BV1Ug411B759/?p=1)|5.03 → 27.05|2026-12-28T15:46:37.900Z|6.22|2026-12-28T15:35:44.008Z|
|[BV1Ut4y1579X?p=1](https://www.bilibili.com/video/BV1Ut4y1579X/?p=1)|30.03 → 67.91|2026-12-28T16:15:20.282Z|6.21|2026-12-28T16:13:32.549Z|
|[BV1VEBMY7ETb?p=1](https://www.bilibili.com/video/BV1VEBMY7ETb/?p=1)|5.01 → 66.4|2026-12-28T15:43:46.119Z|5.96|2026-12-28T15:33:29.692Z|
|[BV1Vp6dBjEpE?p=1](https://www.bilibili.com/video/BV1Vp6dBjEpE/?p=1)|5.03 → 65.63|2026-12-28T16:01:57.197Z|5.93|2026-12-28T15:49:42.899Z|
|[BV1W34y1473W?p=1](https://www.bilibili.com/video/BV1W34y1473W/?p=1)|30.02 → 67.91|2026-12-28T15:29:43.736Z|6.22|2026-12-28T15:34:40.236Z|
|[BV1W5411W7j1?p=1](https://www.bilibili.com/video/BV1W5411W7j1/?p=1)|5.03 → 65|2026-12-28T16:08:55.255Z|6.18|2026-12-28T15:55:28.870Z|
|[BV1Wp4y1D7qM?p=1](https://www.bilibili.com/video/BV1Wp4y1D7qM/?p=1)|5.02 → 65|2026-12-28T15:49:05.416Z|6.17|2026-12-28T15:37:30.559Z|
|[BV1X3411T75r?p=1](https://www.bilibili.com/video/BV1X3411T75r/?p=1)|5.02 → 65|2026-12-28T15:59:41.808Z|5.96|2026-12-28T15:47:22.156Z|
|[BV1X7411F744?p=10](https://www.bilibili.com/video/BV1X7411F744/?p=10)|5.04 → 65.68|2026-12-28T16:07:18.862Z|5.96|2026-12-28T15:53:51.892Z|
|[BV1X7411F744?p=11](https://www.bilibili.com/video/BV1X7411F744/?p=11)|5.03 → 66.71|2026-12-28T16:07:50.502Z|5.97|2026-12-28T15:54:17.059Z|
|[BV1X7411F744?p=13](https://www.bilibili.com/video/BV1X7411F744/?p=13)|5.04 → 66.94|2026-12-28T16:07:57.102Z|5.96|2026-12-28T15:54:42.961Z|
|[BV1X7411F744?p=3](https://www.bilibili.com/video/BV1X7411F744/?p=3)|5.03 → 66.11|2026-12-28T16:07:26.109Z|6.21|2026-12-28T15:53:51.448Z|
|[BV1X7411F744?p=4](https://www.bilibili.com/video/BV1X7411F744/?p=4)|5.03 → 66.17|2026-12-28T16:07:30.132Z|6.21|2026-12-28T15:54:03.744Z|
|[BV1X7411F744?p=5](https://www.bilibili.com/video/BV1X7411F744/?p=5)|5.03 → 65.76|2026-12-28T16:07:38.459Z|6.28|2026-12-28T15:54:06.595Z|
|[BV1X7411F744?p=7](https://www.bilibili.com/video/BV1X7411F744/?p=7)|5.01 → 66.44|2026-12-28T16:07:44.023Z|5.97|2026-12-28T15:54:17.638Z|
|[BV1X7411F744?p=8](https://www.bilibili.com/video/BV1X7411F744/?p=8)|5.03 → 66.66|2026-12-28T16:07:43.252Z|5.97|2026-12-28T15:54:15.180Z|
|[BV1XTZZYiETS?p=1](https://www.bilibili.com/video/BV1XTZZYiETS/?p=1)|5.02 → 65|2026-12-28T15:50:21.328Z|6.18|2026-12-28T15:38:34.164Z|
|[BV1YE411D7nH?p=17](https://www.bilibili.com/video/BV1YE411D7nH/?p=17)|5.02 → 65.85|2026-12-28T15:40:48.801Z|5.96|2026-12-28T15:31:10.366Z|
|[BV1YE411D7nH?p=24](https://www.bilibili.com/video/BV1YE411D7nH/?p=24)|30.04 → 67.94|2026-12-28T16:00:51.466Z|5.96|2026-12-28T15:32:43.928Z|
|[BV1YE411D7nH?p=28](https://www.bilibili.com/video/BV1YE411D7nH/?p=28)|5.02 → 65|2026-12-28T15:41:12.696Z|5.96|2026-12-28T15:31:20.059Z|
|[BV1YE411D7nH?p=39](https://www.bilibili.com/video/BV1YE411D7nH/?p=39)|30.02 → 67.94|2026-12-28T16:10:27.126Z|5.96|2026-12-28T15:31:25.644Z|
|[BV1YE411D7nH?p=44](https://www.bilibili.com/video/BV1YE411D7nH/?p=44)|5.02 → 66.09|2026-12-28T15:41:13.920Z|5.96|2026-12-28T15:31:39.968Z|
|[BV1YE411D7nH?p=55](https://www.bilibili.com/video/BV1YE411D7nH/?p=55)|30.04 → 67.94|2026-12-28T16:01:40.043Z|5.96|2026-12-28T15:31:44.454Z|
|[BV1YE411D7nH?p=67](https://www.bilibili.com/video/BV1YE411D7nH/?p=67)|30.1 → 67.94|2026-12-28T16:01:40.907Z|5.97|2026-12-28T15:47:00.322Z|
|[BV1YE411D7nH?p=69](https://www.bilibili.com/video/BV1YE411D7nH/?p=69)|30.03 → 67.91|2026-12-28T16:10:32.975Z|6.19|2026-12-28T15:47:00.575Z|
|[BV1YE411D7nH?p=7](https://www.bilibili.com/video/BV1YE411D7nH/?p=7)|5.02 → 66.24|2026-12-28T15:40:29.868Z|6.21|2026-12-28T15:46:44.375Z|
|[BV1YE411D7nH?p=73](https://www.bilibili.com/video/BV1YE411D7nH/?p=73)|30.03 → 67.94|2026-12-28T16:01:53.998Z|5.96|2026-12-28T15:31:59.500Z|
|[BV1YV41147zp?p=1](https://www.bilibili.com/video/BV1YV41147zp/?p=1)|5.02 → 65|2026-12-28T15:45:17.499Z|5.96|2026-12-28T15:34:55.540Z|
|[BV1YV411W7aN?p=1](https://www.bilibili.com/video/BV1YV411W7aN/?p=1)|5.03 → 66.34|2026-12-28T16:08:12.165Z|6.22|2026-12-28T15:54:36.101Z|
|[BV1ZE411K72Q?p=1](https://www.bilibili.com/video/BV1ZE411K72Q/?p=1)|5.02 → 65|2026-12-28T16:09:54.529Z|6.27|2026-12-28T15:56:31.475Z|
|[BV1ZQU6YgEJp?p=1](https://www.bilibili.com/video/BV1ZQU6YgEJp/?p=1)|30.02 → 67.9|2026-12-28T15:28:48.908Z|6.18|2026-12-28T15:25:42.759Z|
|[BV1Zi4y1B7Ey?p=1](https://www.bilibili.com/video/BV1Zi4y1B7Ey/?p=1)|30.02 → 67.95|2026-12-28T15:40:46.532Z|5.93|2026-12-28T15:43:07.904Z|
|[BV1Zs8A6mEp1?p=1](https://www.bilibili.com/video/BV1Zs8A6mEp1/?p=1)|5.03 → 65.8|2026-12-28T16:08:18.858Z|5.96|2026-12-28T15:55:00.840Z|
|[BV1aJ4m1b7U2?p=1](https://www.bilibili.com/video/BV1aJ4m1b7U2/?p=1)|5.04 → 67.18|2026-12-28T15:45:41.906Z|6.18|2026-12-28T15:35:03.163Z|
|[BV1at42157UR?p=1](https://www.bilibili.com/video/BV1at42157UR/?p=1)|5.02 → 65|2026-12-28T15:58:26.871Z|5.93|2026-12-28T15:45:53.638Z|
|[BV1b64y127aF?p=30](https://www.bilibili.com/video/BV1b64y127aF/?p=30)|5.02 → 66.08|2026-12-28T16:06:47.586Z|6.21|2026-12-28T15:53:11.484Z|
|[BV1b64y127aF?p=31](https://www.bilibili.com/video/BV1b64y127aF/?p=31)|30.02 → 67.89|2026-12-28T16:14:57.086Z|6.21|2026-12-28T16:13:21.785Z|
|[BV1b64y127aF?p=4](https://www.bilibili.com/video/BV1b64y127aF/?p=4)|5.02 → 65.44|2026-12-28T16:06:46.854Z|6.2|2026-12-28T15:53:08.461Z|
|[BV1b7411N798?p=20](https://www.bilibili.com/video/BV1b7411N798/?p=20)|5.02 → 65.85|2026-12-28T15:36:31.177Z|5.96|2026-12-28T15:27:53.061Z|
|[BV1b7411N798?p=23](https://www.bilibili.com/video/BV1b7411N798/?p=23)|5.02 → 66.24|2026-12-28T15:36:40.757Z|5.97|2026-12-28T15:28:05.533Z|
|[BV1b7411N798?p=35](https://www.bilibili.com/video/BV1b7411N798/?p=35)|5.02 → 65.78|2026-12-28T15:36:55.145Z|5.97|2026-12-28T15:45:59.300Z|
|[BV1b7411N798?p=43](https://www.bilibili.com/video/BV1b7411N798/?p=43)|5.02 → 65.69|2026-12-28T15:36:48.532Z|5.96|2026-12-28T15:28:07.195Z|
|[BV1b7411N798?p=6](https://www.bilibili.com/video/BV1b7411N798/?p=6)|30.03 → 67.9|2026-12-28T16:01:01.498Z|6.2|2026-12-28T15:27:52.625Z|
|[BV1b7411N798?p=60](https://www.bilibili.com/video/BV1b7411N798/?p=60)|5.02 → 66.16|2026-12-28T15:37:13.972Z|5.97|2026-12-28T15:28:18.813Z|
|[BV1b7411N798?p=63](https://www.bilibili.com/video/BV1b7411N798/?p=63)|5.01 → 66.33|2026-12-28T15:37:16.428Z|5.97|2026-12-28T15:28:32.061Z|
|[BV1b7411N798?p=66](https://www.bilibili.com/video/BV1b7411N798/?p=66)|5.02 → 66.21|2026-12-28T15:37:22.814Z|6.32|2026-12-28T15:28:32.844Z|
|[BV1b7411N798?p=76](https://www.bilibili.com/video/BV1b7411N798/?p=76)|5.04 → 65.79|2026-12-28T15:36:59.146Z|5.96|2026-12-28T15:45:48.551Z|
|[BV1b7411N798?p=85](https://www.bilibili.com/video/BV1b7411N798/?p=85)|5.02 → 65.09|2026-12-28T15:37:33.328Z|6.21|2026-12-28T15:59:44.034Z|
|[BV1b7411N798?p=9](https://www.bilibili.com/video/BV1b7411N798/?p=9)|5.02 → 65|2026-12-28T15:36:24.063Z|5.96|2026-12-28T15:27:53.814Z|
|[BV1b7411N798?p=91](https://www.bilibili.com/video/BV1b7411N798/?p=91)|5.02 → 65|2026-12-28T15:37:36.723Z|5.97|2026-12-28T15:28:42.659Z|
|[BV1b7411N798?p=96](https://www.bilibili.com/video/BV1b7411N798/?p=96)|5.02 → 65|2026-12-28T15:37:06.484Z|5.96|2026-12-28T15:28:20.607Z|
|[BV1bd6oBkECc?p=1](https://www.bilibili.com/video/BV1bd6oBkECc/?p=1)|5.02 → 66.25|2026-12-28T16:01:45.462Z|5.93|2026-12-28T15:49:34.213Z|
|[BV1buxDzzE9P?p=1](https://www.bilibili.com/video/BV1buxDzzE9P/?p=1)|5.03 → 65|2026-12-28T16:04:53.158Z|5.93|2026-12-28T15:51:25.139Z|
|[BV1c34y1M7NW?p=1](https://www.bilibili.com/video/BV1c34y1M7NW/?p=1)|5.31 → 65|2026-12-28T16:08:51.696Z|6.18|2026-12-28T15:55:26.321Z|
|[BV1cJ411u713?p=16](https://www.bilibili.com/video/BV1cJ411u713/?p=16)|5.03 → 65|2026-12-28T15:54:46.776Z|5.93|2026-12-28T15:42:34.984Z|
|[BV1cJ411u713?p=19](https://www.bilibili.com/video/BV1cJ411u713/?p=19)|5.02 → 65|2026-12-28T15:54:57.854Z|5.93|2026-12-28T15:42:50.883Z|
|[BV1cJ411u713?p=26](https://www.bilibili.com/video/BV1cJ411u713/?p=26)|5.02 → 65|2026-12-28T15:55:14.080Z|5.93|2026-12-28T15:42:51.893Z|
|[BV1cJ411u713?p=35](https://www.bilibili.com/video/BV1cJ411u713/?p=35)|5.03 → 65.71|2026-12-28T15:55:06.330Z|5.93|2026-12-28T15:42:53.235Z|
|[BV1cJ411u713?p=5](https://www.bilibili.com/video/BV1cJ411u713/?p=5)|5.03 → 65|2026-12-28T15:55:42.121Z|5.93|2026-12-28T15:43:05.921Z|
|[BV1cJ411u713?p=6](https://www.bilibili.com/video/BV1cJ411u713/?p=6)|5.02 → 65|2026-12-28T15:55:27.274Z|5.93|2026-12-28T15:43:16.377Z|
|[BV1cJ411u713?p=62](https://www.bilibili.com/video/BV1cJ411u713/?p=62)|5.03 → 66.57|2026-12-28T15:55:32.791Z|5.93|2026-12-28T15:43:13.062Z|
|[BV1cJ411u713?p=8](https://www.bilibili.com/video/BV1cJ411u713/?p=8)|5.02 → 65.71|2026-12-28T15:54:48.582Z|5.93|2026-12-28T15:42:37.648Z|
|[BV1d54y117af?p=1](https://www.bilibili.com/video/BV1d54y117af/?p=1)|30.02 → 67.94|2026-12-28T15:28:25.616Z|5.93|2026-12-28T15:25:40.499Z|
|[BV1dAHMebE3b?p=1](https://www.bilibili.com/video/BV1dAHMebE3b/?p=1)|5.03 → 65.19|2026-12-28T15:57:13.827Z|5.94|2026-12-28T15:44:42.255Z|
|[BV1dV4y1C7Su?p=14](https://www.bilibili.com/video/BV1dV4y1C7Su/?p=14)|5.02 → 65|2026-12-28T15:56:05.864Z|6.22|2026-12-28T15:43:53.878Z|
|[BV1dcg2zeEpv?p=1](https://www.bilibili.com/video/BV1dcg2zeEpv/?p=1)|5.03 → 66.36|2026-12-28T15:52:18.777Z|5.93|2026-12-28T15:40:02.738Z|
|[BV1eG4y1D73A?p=1](https://www.bilibili.com/video/BV1eG4y1D73A/?p=1)|5.02 → 65|2026-12-28T16:09:55.561Z|6.18|2026-12-28T15:56:38.353Z|
|[BV1eK4y1D7ku?p=1](https://www.bilibili.com/video/BV1eK4y1D7ku/?p=1)|5.03 → 65.33|2026-12-28T16:11:03.877Z|5.93|2026-12-28T15:57:37.381Z|
|[BV1eK4y1D7ku?p=12](https://www.bilibili.com/video/BV1eK4y1D7ku/?p=12)|30.03 → 67.93|2026-12-28T16:14:14.443Z|5.93|2026-12-28T16:13:08.562Z|
|[BV1eK4y1D7ku?p=13](https://www.bilibili.com/video/BV1eK4y1D7ku/?p=13)|30.03 → 67.87|2026-12-28T16:13:32.674Z|6.17|2026-12-28T16:12:37.285Z|
|[BV1eK4y1D7ku?p=17](https://www.bilibili.com/video/BV1eK4y1D7ku/?p=17)|30.03 → 67.72|2026-12-28T16:13:26.106Z|6.18|2026-12-28T16:12:35.188Z|
|[BV1eK4y1D7ku?p=2](https://www.bilibili.com/video/BV1eK4y1D7ku/?p=2)|5.3 → 66.3|2026-12-28T16:11:08.851Z|5.93|2026-12-28T15:57:42.725Z|
|[BV1eK4y1D7ku?p=3](https://www.bilibili.com/video/BV1eK4y1D7ku/?p=3)|30.03 → 67.93|2026-12-28T16:14:07.486Z|5.93|2026-12-28T16:12:52.252Z|
|[BV1eK4y1D7ku?p=4](https://www.bilibili.com/video/BV1eK4y1D7ku/?p=4)|30.04 → 67.94|2026-12-28T16:12:59.781Z|6.43|2026-12-28T16:12:15.998Z|
|[BV1et411b73Z?p=106](https://www.bilibili.com/video/BV1et411b73Z/?p=106)|5.02 → 65|2026-12-28T15:53:30.587Z|5.96|2026-12-28T15:41:24.433Z|
|[BV1et411b73Z?p=121](https://www.bilibili.com/video/BV1et411b73Z/?p=121)|5.03 → 66.67|2026-12-28T15:53:42.255Z|5.93|2026-12-28T15:41:34.764Z|
|[BV1et411b73Z?p=127](https://www.bilibili.com/video/BV1et411b73Z/?p=127)|5.03 → 66.92|2026-12-28T15:53:48.991Z|5.97|2026-12-28T15:41:40.132Z|
|[BV1et411b73Z?p=135](https://www.bilibili.com/video/BV1et411b73Z/?p=135)|5.03 → 66.36|2026-12-28T15:53:53.284Z|5.96|2026-12-28T15:42:02.730Z|
|[BV1et411b73Z?p=168](https://www.bilibili.com/video/BV1et411b73Z/?p=168)|5.03 → 66.41|2026-12-28T15:54:03.872Z|5.93|2026-12-28T15:41:50.389Z|
|[BV1et411b73Z?p=186](https://www.bilibili.com/video/BV1et411b73Z/?p=186)|5.02 → 66.31|2026-12-28T15:54:12.361Z|5.93|2026-12-28T15:42:09.678Z|
|[BV1et411b73Z?p=8](https://www.bilibili.com/video/BV1et411b73Z/?p=8)|5.03 → 65|2026-12-28T15:51:18.785Z|6.26|2026-12-28T15:39:14.814Z|
|[BV1et411b73Z?p=89](https://www.bilibili.com/video/BV1et411b73Z/?p=89)|5.03 → 65.81|2026-12-28T15:53:17.291Z|6.26|2026-12-28T15:41:04.071Z|
|[BV1et411b73Z?p=97](https://www.bilibili.com/video/BV1et411b73Z/?p=97)|5.02 → 65.94|2026-12-28T15:53:14.742Z|5.96|2026-12-28T15:41:15.969Z|
|[BV1et411b73Z?p=99](https://www.bilibili.com/video/BV1et411b73Z/?p=99)|5.03 → 66.71|2026-12-28T15:53:34.882Z|5.96|2026-12-28T15:41:19.933Z|
|[BV1f1hg6gEZf?p=1](https://www.bilibili.com/video/BV1f1hg6gEZf/?p=1)|5.02 → 66.32|2026-12-28T15:47:57.966Z|5.93|2026-12-28T15:36:30.863Z|
|[BV1fu4WzmEsU?p=1](https://www.bilibili.com/video/BV1fu4WzmEsU/?p=1)|30.02 → 67.94|2026-12-28T15:28:47.989Z|5.94|2026-12-28T15:25:39.909Z|
|[BV1fuUjBcEmf?p=1](https://www.bilibili.com/video/BV1fuUjBcEmf/?p=1)|30.02 → 67.93|2026-12-28T15:41:57.315Z|6.22|2026-12-28T15:43:44.205Z|
|[BV1hZ4y1H7cx?p=1](https://www.bilibili.com/video/BV1hZ4y1H7cx/?p=1)|5.03 → 65.71|2026-12-28T15:46:57.131Z|6.22|2026-12-28T15:47:44.090Z|
|[BV1iK41187eb?p=1](https://www.bilibili.com/video/BV1iK41187eb/?p=1)|5.02 → 65|2026-12-28T15:59:15.817Z|6.22|2026-12-28T15:46:53.553Z|
|[BV1j44y1r7QM?p=1](https://www.bilibili.com/video/BV1j44y1r7QM/?p=1)|30.02 → 67.93|2026-12-28T15:35:24.170Z|5.93|2026-12-28T15:27:31.453Z|
|[BV1jHpLeWE14?p=1](https://www.bilibili.com/video/BV1jHpLeWE14/?p=1)|5.02 → 67.13|2026-12-28T16:08:33.948Z|5.97|2026-12-28T15:55:12.535Z|
|[BV1jJpJ6rE4o?p=1](https://www.bilibili.com/video/BV1jJpJ6rE4o/?p=1)|5.03 → 66.97|2026-12-28T16:09:48.085Z|5.97|2026-12-28T15:56:24.561Z|
|[BV1jaHfekE2U?p=1](https://www.bilibili.com/video/BV1jaHfekE2U/?p=1)|30.02 → 67.85|2026-12-28T15:42:18.175Z|6.22|2026-12-28T15:43:49.448Z|
|[BV1k7rfBgEQC?p=1](https://www.bilibili.com/video/BV1k7rfBgEQC/?p=1)|30.02 → 67.94|2026-12-28T15:33:13.540Z|5.93|2026-12-28T15:36:00.452Z|
|[BV1kD2LzjET4?p=1](https://www.bilibili.com/video/BV1kD2LzjET4/?p=1)|5.12 → 66.6|2026-12-28T15:59:29.684Z|5.97|2026-12-28T15:47:06.064Z|
|[BV1kT421e7sT?p=3](https://www.bilibili.com/video/BV1kT421e7sT/?p=3)|30.02 → 67.94|2026-12-28T15:41:06.170Z|6.24|2026-12-28T15:41:37.763Z|
|[BV1kfsb6QEvG?p=1](https://www.bilibili.com/video/BV1kfsb6QEvG/?p=1)|30.04 → 67.94|2026-12-28T16:14:30.030Z|5.96|2026-12-28T15:37:18.982Z|
|[BV1mNa76yEN8?p=1](https://www.bilibili.com/video/BV1mNa76yEN8/?p=1)|5.03 → 66.36|2026-12-28T16:05:43.630Z|5.95|2026-12-28T15:52:08.592Z|
|[BV1mXZyYtE9o?p=7](https://www.bilibili.com/video/BV1mXZyYtE9o/?p=7)|5.02 → 66.61|2026-12-28T15:43:39.547Z|6.25|2026-12-28T15:47:16.816Z|
|[BV1mXZyYtE9o?p=8](https://www.bilibili.com/video/BV1mXZyYtE9o/?p=8)|5.02 → 66.16|2026-12-28T15:44:01.892Z|6.25|2026-12-28T15:33:51.593Z|
|[BV1mXZyYtE9o?p=9](https://www.bilibili.com/video/BV1mXZyYtE9o/?p=9)|5.01 → 65.56|2026-12-28T15:44:14.730Z|6.27|2026-12-28T15:33:43.697Z|
|[BV1mt4y1n7Ys?p=1](https://www.bilibili.com/video/BV1mt4y1n7Ys/?p=1)|5.02 → 65.91|2026-12-28T16:00:13.060Z|5.93|2026-12-28T15:47:55.226Z|
|[BV1n64y167kn?p=1](https://www.bilibili.com/video/BV1n64y167kn/?p=1)|5.04 → 66.7|2026-12-28T16:06:11.490Z|6.17|2026-12-28T15:52:42.831Z|
|[BV1nkcizWEpR?p=12](https://www.bilibili.com/video/BV1nkcizWEpR/?p=12)|5.03 → 65|2026-12-28T15:57:03.803Z|5.93|2026-12-28T15:44:55.129Z|
|[BV1nkcizWEpR?p=2](https://www.bilibili.com/video/BV1nkcizWEpR/?p=2)|5.03 → 65|2026-12-28T15:56:41.904Z|5.93|2026-12-28T15:44:29.493Z|
|[BV1nkcizWEpR?p=21](https://www.bilibili.com/video/BV1nkcizWEpR/?p=21)|5.03 → 65|2026-12-28T15:57:12.421Z|5.93|2026-12-28T15:44:47.266Z|
|[BV1nkcizWEpR?p=23](https://www.bilibili.com/video/BV1nkcizWEpR/?p=23)|5.02 → 65.42|2026-12-28T15:39:44.851Z|5.93|2026-12-28T15:30:23.633Z|
|[BV1nkcizWEpR?p=28](https://www.bilibili.com/video/BV1nkcizWEpR/?p=28)|5.03 → 65.3|2026-12-28T15:57:36.878Z|5.93|2026-12-28T15:45:03.141Z|
|[BV1nkcizWEpR?p=35](https://www.bilibili.com/video/BV1nkcizWEpR/?p=35)|5.05 → 66.25|2026-12-28T15:57:30.965Z|5.94|2026-12-28T15:45:08.022Z|
|[BV1nkcizWEpR?p=4](https://www.bilibili.com/video/BV1nkcizWEpR/?p=4)|30.04 → 67.94|2026-12-28T16:06:03.460Z|5.93|2026-12-28T15:45:00.478Z|
|[BV1nkcizWEpR?p=43](https://www.bilibili.com/video/BV1nkcizWEpR/?p=43)|5.03 → 65.63|2026-12-28T15:57:49.849Z|5.93|2026-12-28T15:45:18.645Z|
|[BV1nkcizWEpR?p=45](https://www.bilibili.com/video/BV1nkcizWEpR/?p=45)|5.04 → 66.27|2026-12-28T15:57:49.153Z|5.93|2026-12-28T15:45:22.390Z|
|[BV1nkcizWEpR?p=5](https://www.bilibili.com/video/BV1nkcizWEpR/?p=5)|5.03 → 65.81|2026-12-28T15:56:52.706Z|5.93|2026-12-28T15:44:22.659Z|
|[BV1nz5t6nEyE?p=1](https://www.bilibili.com/video/BV1nz5t6nEyE/?p=1)|5.03 → 65.92|2026-12-28T16:04:51.469Z|5.93|2026-12-28T15:51:30.680Z|
|[BV1oJ411u7hf?p=1](https://www.bilibili.com/video/BV1oJ411u7hf/?p=1)|5.02 → 65|2026-12-28T15:58:47.624Z|6.19|2026-12-28T15:46:19.862Z|
|[BV1oi4y1t7CV?p=1](https://www.bilibili.com/video/BV1oi4y1t7CV/?p=1)|5.04 → 66.06|2026-12-28T16:09:09.801Z|6.16|2026-12-28T15:55:44.960Z|
|[BV1p24y1a79M?p=1](https://www.bilibili.com/video/BV1p24y1a79M/?p=1)|30.02 → 67.88|2026-12-28T15:31:25.111Z|6.21|2026-12-28T15:35:21.296Z|
|[BV1pF41127B3?p=1](https://www.bilibili.com/video/BV1pF41127B3/?p=1)|30.02 → 67.95|2026-12-28T15:40:20.211Z|5.96|2026-12-28T15:43:19.272Z|
|[BV1pW411W7Do?p=1](https://www.bilibili.com/video/BV1pW411W7Do/?p=1)|5.02 → 65|2026-12-28T15:37:41.721Z|5.97|2026-12-28T15:28:43.755Z|
|[BV1pW411W7Do?p=13](https://www.bilibili.com/video/BV1pW411W7Do/?p=13)|5.01 → 65|2026-12-28T15:38:24.155Z|5.96|2026-12-28T15:29:05.501Z|
|[BV1pW411W7Do?p=14](https://www.bilibili.com/video/BV1pW411W7Do/?p=14)|5.05 → 65|2026-12-28T15:38:06.146Z|5.97|2026-12-28T15:29:10.602Z|
|[BV1pW411W7Do?p=21](https://www.bilibili.com/video/BV1pW411W7Do/?p=21)|5.02 → 65|2026-12-28T15:38:17.741Z|5.96|2026-12-28T15:29:25.332Z|
|[BV1pW411W7Do?p=28](https://www.bilibili.com/video/BV1pW411W7Do/?p=28)|5.02 → 65|2026-12-28T15:38:48.710Z|5.96|2026-12-28T15:29:37.285Z|
|[BV1pW411W7Do?p=33](https://www.bilibili.com/video/BV1pW411W7Do/?p=33)|5.01 → 65|2026-12-28T15:38:34.128Z|5.97|2026-12-28T15:46:11.038Z|
|[BV1pW411W7Do?p=34](https://www.bilibili.com/video/BV1pW411W7Do/?p=34)|5.01 → 65|2026-12-28T15:38:43.438Z|5.96|2026-12-28T15:29:37.241Z|
|[BV1pW411W7Do?p=41](https://www.bilibili.com/video/BV1pW411W7Do/?p=41)|5.01 → 65.01|2026-12-28T15:38:55.262Z|5.97|2026-12-28T15:29:46.997Z|
|[BV1pW411W7Do?p=45](https://www.bilibili.com/video/BV1pW411W7Do/?p=45)|5.02 → 65|2026-12-28T15:39:09.763Z|5.97|2026-12-28T15:46:13.056Z|
|[BV1pW411W7Do?p=47](https://www.bilibili.com/video/BV1pW411W7Do/?p=47)|5.01 → 65|2026-12-28T15:39:23.378Z|5.96|2026-12-28T15:29:55.495Z|
|[BV1pW411W7Do?p=6](https://www.bilibili.com/video/BV1pW411W7Do/?p=6)|5.01 → 66.54|2026-12-28T15:37:55.708Z|5.96|2026-12-28T15:28:46.443Z|
|[BV1pW411W7Do?p=9](https://www.bilibili.com/video/BV1pW411W7Do/?p=9)|5.01 → 65|2026-12-28T15:37:57.663Z|5.96|2026-12-28T15:29:02.135Z|
|[BV1q2s6ecE3Z?p=1](https://www.bilibili.com/video/BV1q2s6ecE3Z/?p=1)|30.02 → 67.92|2026-12-28T15:35:18.770Z|6.19|2026-12-28T15:27:25.195Z|
|[BV1qB4y1a7Xm?p=1](https://www.bilibili.com/video/BV1qB4y1a7Xm/?p=1)|30.02 → 67.83|2026-12-28T15:33:17.005Z|6.18|2026-12-28T15:26:58.620Z|
|[BV1qp4y1X7s2?p=22](https://www.bilibili.com/video/BV1qp4y1X7s2/?p=22)|5.02 → 66.79|2026-12-28T15:55:59.706Z|6.29|2026-12-28T15:43:50.752Z|
|[BV1qp4y1X7s2?p=23](https://www.bilibili.com/video/BV1qp4y1X7s2/?p=23)|5.02 → 66.57|2026-12-28T15:45:38.351Z|5.93|2026-12-28T15:35:10.027Z|
|[BV1qp4y1X7s2?p=42](https://www.bilibili.com/video/BV1qp4y1X7s2/?p=42)|5.03 → 66.38|2026-12-28T15:55:58.030Z|5.93|2026-12-28T15:43:31.920Z|
|[BV1qp4y1X7s2?p=7](https://www.bilibili.com/video/BV1qp4y1X7s2/?p=7)|5.02 → 65|2026-12-28T15:55:45.390Z|6.3|2026-12-28T15:43:23.639Z|
|[BV1qp4y1X7s2?p=9](https://www.bilibili.com/video/BV1qp4y1X7s2/?p=9)|5.02 → 66.67|2026-12-28T15:55:51.623Z|5.93|2026-12-28T15:43:29.718Z|
|[BV1r4411B7Cf?p=11](https://www.bilibili.com/video/BV1r4411B7Cf/?p=11)|5.02 → 65|2026-12-28T15:56:21.104Z|5.96|2026-12-28T15:44:05.827Z|
|[BV1r4411B7Cf?p=14](https://www.bilibili.com/video/BV1r4411B7Cf/?p=14)|5.02 → 65.47|2026-12-28T15:56:37.881Z|5.97|2026-12-28T15:44:06.640Z|
|[BV1r4411B7Cf?p=16](https://www.bilibili.com/video/BV1r4411B7Cf/?p=16)|5.02 → 65|2026-12-28T15:56:16.398Z|5.96|2026-12-28T15:43:47.476Z|
|[BV1r4411B7Cf?p=7](https://www.bilibili.com/video/BV1r4411B7Cf/?p=7)|30.03 → 67.91|2026-12-28T16:14:19.670Z|5.96|2026-12-28T16:13:06.492Z|
|[BV1r4411B7Cf?p=8](https://www.bilibili.com/video/BV1r4411B7Cf/?p=8)|30.03 → 67.93|2026-12-28T16:14:44.189Z|5.97|2026-12-28T16:13:16.970Z|
|[BV1r5411R7Kj?p=1](https://www.bilibili.com/video/BV1r5411R7Kj/?p=1)|30.02 → 67.86|2026-12-28T16:13:42.505Z|6.39|2026-12-28T16:12:51.753Z|
|[BV1rS4y1n7PC?p=1](https://www.bilibili.com/video/BV1rS4y1n7PC/?p=1)|5.49 → 67.05|2026-12-28T16:07:00.421Z|6.23|2026-12-28T15:53:23.438Z|
|[BV1rT411Z7wS?p=1](https://www.bilibili.com/video/BV1rT411Z7wS/?p=1)|5.12 → 66.72|2026-12-28T16:00:02.221Z|6.22|2026-12-28T15:47:46.402Z|
|[BV1ry4y137QZ?p=2](https://www.bilibili.com/video/BV1ry4y137QZ/?p=2)|5.02 → 66.52|2026-12-28T16:10:20.964Z|6.19|2026-12-28T15:57:01.107Z|
|[BV1ry4y137QZ?p=3](https://www.bilibili.com/video/BV1ry4y137QZ/?p=3)|5.01 → 66.98|2026-12-28T16:10:27.973Z|5.93|2026-12-28T15:57:04.307Z|
|[BV1ry4y137QZ?p=7](https://www.bilibili.com/video/BV1ry4y137QZ/?p=7)|5.03 → 65.19|2026-12-28T16:10:07.552Z|6.2|2026-12-28T15:56:44.537Z|
|[BV1s44y1i75X?p=1](https://www.bilibili.com/video/BV1s44y1i75X/?p=1)|30.01 → 65|2026-12-28T15:34:37.011Z|5.93|2026-12-28T15:27:14.812Z|
|[BV1sA6LYtE2B?p=1](https://www.bilibili.com/video/BV1sA6LYtE2B/?p=1)|5.02 → 66.25|2026-12-28T16:00:17.636Z|6.21|2026-12-28T15:48:05.310Z|
|[BV1sD4y1e7Gw?p=15](https://www.bilibili.com/video/BV1sD4y1e7Gw/?p=15)|5.02 → 65|2026-12-28T15:49:07.226Z|6.09|2026-12-28T15:37:40.695Z|
|[BV1sN4y1M7fx?p=1](https://www.bilibili.com/video/BV1sN4y1M7fx/?p=1)|5.04 → 66.82|2026-12-28T16:08:05.080Z|5.93|2026-12-28T15:54:42.509Z|
|[BV1se4y127nL?p=1](https://www.bilibili.com/video/BV1se4y127nL/?p=1)|5.03 → 66.65|2026-12-28T16:08:34.557Z|6.23|2026-12-28T15:55:13.369Z|
|[BV1ss4y1K7q1?p=1](https://www.bilibili.com/video/BV1ss4y1K7q1/?p=1)|5.02 → 66.52|2026-12-28T16:00:30.063Z|6.18|2026-12-28T15:48:08.017Z|
|[BV1ss4y1K7q1?p=6](https://www.bilibili.com/video/BV1ss4y1K7q1/?p=6)|5.03 → 65|2026-12-28T16:00:34.034Z|6.18|2026-12-28T15:48:28.367Z|
|[BV1ss4y1K7q1?p=9](https://www.bilibili.com/video/BV1ss4y1K7q1/?p=9)|5.02 → 65.15|2026-12-28T16:00:31.864Z|6.18|2026-12-28T15:48:20.943Z|
|[BV1t34FzFEpg?p=1](https://www.bilibili.com/video/BV1t34FzFEpg/?p=1)|5.03 → 66.85|2026-12-28T16:06:38.486Z|5.95|2026-12-28T15:53:02.672Z|
|[BV1t3WtekE7d?p=1](https://www.bilibili.com/video/BV1t3WtekE7d/?p=1)|30.02 → 67.9|2026-12-28T15:27:15.351Z|6.25|2026-12-28T15:25:15.750Z|
|[BV1tz4y147nU?p=1](https://www.bilibili.com/video/BV1tz4y147nU/?p=1)|30.02 → 67.88|2026-12-28T15:32:16.732Z|6.23|2026-12-28T15:26:37.670Z|
|[BV1ut411L7iq?p=1](https://www.bilibili.com/video/BV1ut411L7iq/?p=1)|5.03 → 66.29|2026-12-28T16:04:59.800Z|5.93|2026-12-28T15:51:31.097Z|
|[BV1vi4y1277v?p=1](https://www.bilibili.com/video/BV1vi4y1277v/?p=1)|30.02 → 67.9|2026-12-28T15:32:08.160Z|5.93|2026-12-28T15:35:40.187Z|
|[BV1vs411n7TH?p=103](https://www.bilibili.com/video/BV1vs411n7TH/?p=103)|5.03 → 65|2026-12-28T15:51:56.810Z|5.96|2026-12-28T15:39:59.886Z|
|[BV1vs411n7TH?p=12](https://www.bilibili.com/video/BV1vs411n7TH/?p=12)|5.02 → 66.35|2026-12-28T15:51:22.307Z|5.93|2026-12-28T15:39:25.051Z|
|[BV1vs411n7TH?p=31](https://www.bilibili.com/video/BV1vs411n7TH/?p=31)|5.03 → 65|2026-12-28T15:51:39.952Z|5.94|2026-12-28T15:39:29.977Z|
|[BV1vs411n7TH?p=35](https://www.bilibili.com/video/BV1vs411n7TH/?p=35)|5.03 → 65.65|2026-12-28T15:51:42.346Z|5.93|2026-12-28T15:39:26.306Z|
|[BV1vs411n7TH?p=4](https://www.bilibili.com/video/BV1vs411n7TH/?p=4)|5.03 → 65.37|2026-12-28T15:51:06.085Z|6.02|2026-12-28T15:39:10.642Z|
|[BV1vs411n7TH?p=41](https://www.bilibili.com/video/BV1vs411n7TH/?p=41)|5.03 → 66.12|2026-12-28T15:51:40.127Z|5.93|2026-12-28T15:39:36.616Z|
|[BV1vs411n7TH?p=57](https://www.bilibili.com/video/BV1vs411n7TH/?p=57)|5.03 → 65|2026-12-28T15:45:33.499Z|5.94|2026-12-28T16:00:02.149Z|
|[BV1vs411n7TH?p=60](https://www.bilibili.com/video/BV1vs411n7TH/?p=60)|5.04 → 65.44|2026-12-28T15:52:00.501Z|5.93|2026-12-28T15:39:46.481Z|
|[BV1vs411n7TH?p=95](https://www.bilibili.com/video/BV1vs411n7TH/?p=95)|5.03 → 66.09|2026-12-28T15:52:11.552Z|5.92|2026-12-28T15:39:59.022Z|
|[BV1wgmKY7ECL?p=1](https://www.bilibili.com/video/BV1wgmKY7ECL/?p=1)|5.03 → 66.54|2026-12-28T15:54:03.082Z|6.46|2026-12-28T15:41:55.732Z|
|[BV1wq4y1L7zv?p=1](https://www.bilibili.com/video/BV1wq4y1L7zv/?p=1)|30.02 → 67.95|2026-12-28T15:32:47.502Z|5.93|2026-12-28T15:35:54.104Z|
|[BV1x34y157WG?p=1](https://www.bilibili.com/video/BV1x34y157WG/?p=1)|5.01 → 66.99|2026-12-28T15:58:59.016Z|5.93|2026-12-28T15:46:38.485Z|
|[BV1y54y1i7ab?p=19](https://www.bilibili.com/video/BV1y54y1i7ab/?p=19)|5.03 → 66.06|2026-12-28T16:08:09.320Z|5.93|2026-12-28T15:54:48.129Z|
|[BV1yh411J7P6?p=24](https://www.bilibili.com/video/BV1yh411J7P6/?p=24)|5.02 → 65|2026-12-28T15:47:15.902Z|6.21|2026-12-28T15:36:00.017Z|
|[BV1yh411J7P6?p=34](https://www.bilibili.com/video/BV1yh411J7P6/?p=34)|5.27 → 40.1|2026-12-28T15:47:31.005Z|6.24|2026-12-28T15:36:13.207Z|
|[BV1yh411J7P6?p=4](https://www.bilibili.com/video/BV1yh411J7P6/?p=4)|5.03 → 65|2026-12-28T15:47:42.249Z|6.2|2026-12-28T15:36:27.065Z|
|[BV1yh411J7P6?p=51](https://www.bilibili.com/video/BV1yh411J7P6/?p=51)|30.03 → 67.89|2026-12-28T16:05:04.336Z|6.2|2026-12-28T15:36:25.056Z|
|[BV1yh411J7P6?p=6](https://www.bilibili.com/video/BV1yh411J7P6/?p=6)|5.03 → 65|2026-12-28T15:46:53.781Z|6.21|2026-12-28T15:35:54.113Z|
|[BV1yz4y167YZ?p=11](https://www.bilibili.com/video/BV1yz4y167YZ/?p=11)|5.02 → 65|2026-12-28T16:01:06.016Z|5.92|2026-12-28T15:48:57.824Z|
|[BV1yz4y167YZ?p=15](https://www.bilibili.com/video/BV1yz4y167YZ/?p=15)|5.04 → 65.25|2026-12-28T15:57:53.648Z|5.93|2026-12-28T15:45:23.491Z|
|[BV1yz4y167YZ?p=23](https://www.bilibili.com/video/BV1yz4y167YZ/?p=23)|5.02 → 65.27|2026-12-28T16:01:30.968Z|5.95|2026-12-28T15:49:21.052Z|
|[BV1yz4y167YZ?p=62](https://www.bilibili.com/video/BV1yz4y167YZ/?p=62)|5.03 → 65|2026-12-28T16:01:09.329Z|5.93|2026-12-28T15:49:05.407Z|
|[BV1yz4y167YZ?p=9](https://www.bilibili.com/video/BV1yz4y167YZ/?p=9)|30.03 → 67.93|2026-12-28T16:06:24.890Z|5.93|2026-12-28T15:49:29.894Z|
|[BV1zb4y1W7Ki?p=1](https://www.bilibili.com/video/BV1zb4y1W7Ki/?p=1)|30.02 → 67.94|2026-12-28T15:30:19.201Z|5.92|2026-12-28T15:43:26.342Z|
|[BV1zmUZzKEEp?p=1](https://www.bilibili.com/video/BV1zmUZzKEEp/?p=1)|5.03 → 66.29|2026-12-28T16:02:30.610Z|5.93|2026-12-28T15:50:00.451Z|
|[BV1zq4y1b71X?p=1](https://www.bilibili.com/video/BV1zq4y1b71X/?p=1)|5.02 → 66.33|2026-12-28T16:10:38.647Z|6.15|2026-12-28T15:57:11.782Z|
