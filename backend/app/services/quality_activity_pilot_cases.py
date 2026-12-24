"""Small authored synthetic cases for cross-domain contract pilots."""

DOMAINS={
    'network':('企业远程接入需求分析','访问控制基础','需求与风险分析',
               '企业远程接入需求表应列出使用者、可访问资源、身份校验方式和异常处置条件。',
               '场景：员工仅可阅读项目文档，管理员可维护系统配置。分别列出两类角色允许访问的资源，并说明越权请求如何识别。',
               '远程接入方案应记录身份校验、传输保护、最小权限以及连接失败时的处置步骤。',
               '比较方案A（所有登录者均可维护配置）与方案B（员工只读文档、管理员可维护配置，均需身份校验且通道受保护）；指出哪个更符合最小权限，并列出仍需验证的风险。'),
    'graphics':('三维场景光照分析','向量基础','光照计算',
                '计算光照前应核对法线与光线方向，并注明采用的坐标空间和归一化条件。',
                '给定同一坐标空间中的法线N=(0,0,1)、方向L1=(0,0,1)、L2=(1,0,0)，检查长度和坐标空间，并写出归一化步骤。',
                '本练习限定使用漫反射近似；先归一化方向，再计算方向夹角对亮度的影响。',
                '在本练习漫反射近似下，给定N=(0,0,1)、L1=(0,0,1)、L2=(1,0,0)，均在同一坐标空间；比较两组方向的点积与相对亮度，并说明假设。'),
    'data':('传感器数据趋势分析','统计基础','线性回归建模',
            '分析采样数据前应检查时间顺序、缺失值和测量单位，并记录处理规则。',
            '给定采样表：(t=1秒,y=2℃)、(2秒,4℃)、(3秒,缺失)、(4秒,8℃)。指出缺失值、单位与时间顺序，并写出处理依据。',
            '本练习要求区分训练数据与评估数据，并用误差指标检查回归拟合结果。',
            '给定采样表(t秒,y℃)：(1,2)、(2,4)、(3,6)、(4,8)。以前三行拟合线性关系，用第四行评估；给出预测值与绝对误差，并注明划分。'),
}

DOMAINS.update({
    'database':('数据库事务隔离分析','事务基础','并发异常分析',
        '事务分析应记录每一步读写操作、提交顺序与隔离条件。',
        '账户初值100，事务T1读取100后写90并提交。列出读、写、提交三个步骤。',
        '并发分析应区分读到的值、基于旧值计算的写入值及最终提交结果。',
        '余额100，T1与T2均先读100，T1减10写90并提交，T2减20写80并提交；假设无额外锁和冲突检测，写出最终余额并判断更新是否丢失。'),
    'testing':('接口边界测试设计','输入约束识别','边界测试用例',
        '设计测试前应明确输入类型、有效范围和预期拒绝行为。',
        '接口只接受整数年龄，范围18至60含端点。列出类型、范围及两个端点。',
        '边界测试应包含上下边界附近的有效与无效输入，并记录预期结果。',
        '整数年龄范围18至60含端点，越界返回400，合法返回200。为17、18、60、61分别给出预期状态码。'),
})

ASSESSMENTS={
    'network':'员工可读文档，运维可修改配置。比较方案C（员工也能修改配置）与方案D（按这两类角色授权），指出越权风险并说明验证方法。',
    'graphics':'使用单位法线N=(0,1,0)、单位方向L1=(0,1,0)、L2=(0,-1,0)，同一坐标空间；相对漫反射亮度定义为max(0,N点乘L)，计算并说明结果。',
    'data':'采样表(t秒,y℃)：(1,3)、(2,5)、(3,7)、(4,10)。以前三行拟合带截距线性关系，第四行仅用于评估；给出预测与绝对误差。',
    'database':'余额200，T1与T2均先读200，T1减30写170并提交，T2减40写160并提交；假设无锁和冲突检测，比较最终余额与串行执行结果。',
    'testing':'接口接受整数数量1至20含端点，合法返回200，越界返回400。设计四个输入：下界外一个、下界本身、上界本身、上界外一个；必须同时覆盖合法与越界情况，并分别标明预期状态码。',
}


def domain_case(name):
    topic,prior,target,prior_text,prior_prompt,target_text,target_prompt=DOMAINS[name]
    case_id=name+'-pilot'
    case={'id':case_id,'topic':topic,'skill_id':target,'budget_minutes':30,
          'preference':'文本','target_action':'learn',
          'prerequisite':{'skill_id':prior,'state':'unknown','evidence_id':case_id+'-prereq'},
          'sources':[],'assets':[]}
    for role,skill,text,prompt in (('prerequisite',prior,prior_text,prior_prompt),
                                   ('target',target,target_text,target_prompt)):
        source_id=case_id+'-'+role+'-source'
        case['sources'].append({'id':source_id,'skill_id':skill,'role':role,
                                'version':'authored-pilot-v1','text':text,'media_type':'text'})
        for kind in ('example','assessment'):
            case['assets'].append({'id':source_id+'-'+kind,'skill_id':skill,'role':role,
                                   'source_id':source_id,'kind':kind,'prompt':ASSESSMENTS[name] if role=='target' and kind=='assessment' else prompt,
                                   'question_count':1,'min_minutes':2,'max_minutes':8})
    return case
