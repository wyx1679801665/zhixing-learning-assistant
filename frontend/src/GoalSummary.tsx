export function GoalSummary({goal}:{goal:any}){
 const items=goal.target_skills||goal.target_skill_ids.map(()=>({name:'知识点名称待同步'}));
 const hours=Math.floor(goal.weekly_minutes/60),minutes=goal.weekly_minutes%60;
 const duration=[hours?`${hours}小时`:'',minutes?`${minutes}分钟`:''].filter(Boolean).join(' ')||'0分钟';
 const parts=String(goal.due_date||'').split('-');
 const date=parts.length===3?`${parts[0]}年${Number(parts[1])}月${Number(parts[2])}日`:'尚未设置';
 return <section className="goal-summary"><p><strong>学习内容：</strong>{items.length?`共 ${items.length} 个知识点`:'学习范围待补齐'}</p>
 {items.length>0&&<p>{items.slice(0,3).map((s:any)=>s.name).join('、')}{items.length>3?'等':''}</p>}
 {items.length>3&&<details><summary>查看全部学习内容</summary><ul>{items.map((s:any,i:number)=><li key={i}>{s.name}{s.course_name?`（${s.course_name}）`:''}</li>)}</ul></details>}
 <p><strong>每周投入：</strong>{duration}</p><p><strong>目标截止日期：</strong>{date}</p></section>
}
