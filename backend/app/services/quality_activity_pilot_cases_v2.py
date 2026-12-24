"""Versioned synthetic material candidate. Not selected by the live pilot API."""
from copy import deepcopy
from app.services.quality_activity_pilot_cases import domain_case

VERSION = 'authored-pilot-v2-candidate'
GUIDES = {
    'network': '先列角色与资源，再建立允许操作表；默认拒绝未授权操作。分别用允许和不允许的角色执行同一请求，记录身份校验、授权判定和拒绝证据。传输保护与权限控制分别验证，不能由角色表推出完整系统安全。',
    'graphics': '在同一坐标空间核对方向定义。非零向量除以其长度得到单位向量；零向量不能归一化。本题L定义为表面指向光源的方向，N为单位表面法线。不考虑环境光、镜面反射、颜色和距离衰减，相对亮度只使用max(0,N点乘L)。先算原始点积，再截断负值，两者分栏记录。',
    'data': '先记录时间和温度单位，按时间核对顺序并标记缺失值。缺失处理可以删除、插值或保留标记，但必须说明选择依据和适用条件，不得无说明地填值。拟合和评估按题中行号分开；只用训练行拟合y=at+b，评估行不参与拟合。对评估时刻计算预测，绝对误差为实际值与预测值之差的绝对值，单位与y相同。',
    'database': '按调度逐行列出事务、操作、读到的值、由该读值计算的写值及提交顺序。题中写值来自事务先前读到的旧值，后写可覆盖前写。串行对照中，后一个事务读取前一个提交后的余额，重新执行自己的减法。结论只适用于给定调度和无额外锁/冲突检测的假设，不代表真实数据库默认行为。',
    'testing': '先列输入类型、闭区间及状态码规则。整数闭区间[a,b]的相邻边界输入按a-1、a、b、b+1构造，再逐项判断是否属于区间并给出证据。范围外任意值与紧邻范围外的值不是同一要求。未给定类型错误状态码时，不应自行假定其返回规则。',
}


def domain_case_v2(name):
    case = deepcopy(domain_case(name))
    old_id = case['id']
    case['id'] += '-v2'
    for source in case['sources']:
        source['id'] = source['id'].replace(old_id, case['id'], 1)
        source['version'] = VERSION
        source['text'] += '\n学习说明：' + GUIDES[name]
    for asset in case['assets']:
        asset['id'] = asset['id'].replace(old_id, case['id'], 1)
        asset['source_id'] = asset['source_id'].replace(old_id, case['id'], 1)
        if name == 'graphics' and asset['role'] == 'target':
            asset['prompt'] += ' 本题方向L均指向光源；不计环境光、镜面反射和衰减，相对亮度定义为max(0,N点乘L)。分别提交原始点积与截断后的亮度，勿混为同一量。'
        if name == 'testing' and asset['role'] == 'target' and asset['kind'] == 'assessment':
            asset['prompt'] += ' 这里的“界外一个”专指与端点相邻的整数。提交每个输入的构造依据、合法性与状态码。'
    return case
