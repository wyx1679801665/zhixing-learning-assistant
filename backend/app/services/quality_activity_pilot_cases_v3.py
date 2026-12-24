"""Offline role-specific material experiment; v1/v2 APIs remain unchanged."""
from app.services.quality_activity_pilot_cases_v2 import domain_case_v2

VERSION = 'authored-pilot-v3-candidate'
PRIOR_GUIDES = {
    'network': '列出题干指定的角色和资源，逐项说明允许操作。对于不在授权表中的请求，解释识别与拒绝的依据，提交允许和拒绝两类验证记录；不要预先填好角色表。',
    'graphics': '先核对各向量是否处于同一坐标空间，再用平方和开方计算长度。非零向量除以长度得到单位向量，零向量不可归一化。提交计算步骤，不把长度核对当作亮度计算。',
    'data': '核对秒与摄氏度单位、时间顺序和缺失位置。选择删除、插值或保留标记等处理方式时，说明理由及适用条件；题干没有唯一指定处理方法。',
    'database': '从题干识别读取、写入和提交操作，按给定先后顺序自行组织步骤与对应值，区分读取值与写入值。',
    'testing': '从题干识别输入类型、闭区间和两个端点，说明各条件含义；只有题干明确给定状态码规则时才据此判断状态码。',
}
TARGET_GUIDES = {
    'network': '按题干比较各方案与角色权限的对应关系，提交选择和判断依据，并设计允许/拒绝请求的验证。不能只由角色授权推出传输保护或完整系统安全结论。',
    'graphics': '按题内约定核对非零单位向量及方向，在同一坐标空间先计算原始点积，再用max(0,N点乘L)计算相对亮度，分别提交中间量、最终量和假设。',
    'data': '前三行训练、第四行仅评估。用训练行拟合y=at+b，提交拟合步骤和系数、评估行预测值及实际值、绝对误差和单位。目标表没有缺失值，不引入缺失处理任务。',
    'database': '依据题中调度，分栏记录事务、读值、写值和提交顺序，计算最终余额；需要串行对照时重新读取上一事务提交的值。只在给定无锁和无冲突检测假设内解释，不推断真实数据库默认行为。',
    'testing': '按题中闭区间和状态码规则逐项判断。要求构造相邻边界时使用a-1、a、b、b+1的关系自行计算，提交输入、构造依据、合法性和预期状态码，不提前填入结果。',
}


def domain_case_v3(name):
    case = domain_case_v2(name)
    old_id = case['id']
    case['id'] = old_id.removesuffix('-v2') + '-v3'
    for source in case['sources']:
        source['id'] = source['id'].replace(old_id, case['id'], 1)
        source['version'] = VERSION
        original = source['text'].split('\n学习说明：', 1)[0]
        guide = (PRIOR_GUIDES if source['role']=='prerequisite' else TARGET_GUIDES)[name]
        source['text'] = original + '\n学习说明：' + guide
    for asset in case['assets']:
        asset['id'] = asset['id'].replace(old_id, case['id'], 1)
        asset['source_id'] = asset['source_id'].replace(old_id, case['id'], 1)
    return case
