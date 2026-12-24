export type PrerequisiteStatus = {locked:boolean; items:{skill_id:string; status:string}[]; threshold:number};
export function PrerequisiteNotice({status}:{status?:PrerequisiteStatus}){
 if(!status?.locked)return null;
 const unmeasured=status.items.filter(item=>item.status==='unmeasured').length;
 const weak=status.items.filter(item=>item.status==='not_passed').length;
 return <p role="status">先修要求：{unmeasured>0&&`${unmeasured} 个基础知识点尚未完成有效检测。`}{weak>0&&`${weak} 个基础知识点未达标。`}请先完成基础知识点的学习与测验；达到 {Math.round(status.threshold*100)}% 掌握度后，再继续本项任务。学习时长和完成打卡不直接提高掌握度。</p>;
}
