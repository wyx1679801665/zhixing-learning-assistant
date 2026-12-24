export function GoalInspector({goal}:{goal:any}){
 return <section><p>目标版本 {goal.version} · {goal.class_id?'已显式关联班级':'本人私有目标'}</p>
  {goal.requires_diagnosis&&<p role="status">当前目标版本尚无已提交诊断，请先点击“开始/查看诊断”完成检测。</p>}
 </section>
}
