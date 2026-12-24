export function StudentDetailCard({student,version,generatedAt,stale}:{student:any;version:number;generatedAt?:string;stale?:boolean}){
 const behavior=student.learning_behavior||{};
 const skills=Object.entries(student.mastery_state||{}).map(([id,value])=>{
  const item=value as any;const p=item.probability;
  const known=item.evidence_count>0&&typeof p==='number'&&Number.isFinite(p)&&p>=0&&p<=1;
  const level=!known?'unknown':p<.45?'weak':p<.75?'developing':'mastered';
  const rank={weak:0,developing:1,unknown:2,mastered:3}[level];
  const label={weak:'需重点巩固',developing:'建议巩固',unknown:'尚未测评',mastered:'已达掌握参考线'}[level];
  const valueText=known?`${Math.floor(p*1000)/10}%`:'暂无有效证据';
  return {id,item,known,p,level,rank,label,valueText,name:item.name||'知识点名称待同步'};
 }).sort((a,b)=>a.rank-b.rank||(a.known&&b.known?a.p-b.p:0));
 const weak=skills.filter(s=>s.level==='weak');
 const onTime=typeof behavior.on_time_rate==='number'&&Number.isFinite(behavior.on_time_rate)?Math.round(behavior.on_time_rate*100)+'%':'暂无数据';
 return <section className="card student-detail-card"><h2>{student.name}</h2>
 <div className="student-detail-metrics">
 <div><span>任务完成</span><strong>{behavior.assigned>0?`${behavior.completed} / ${behavior.assigned}`:'暂无任务'}</strong></div>
 <div><span>学习用时</span><strong>{behavior.actual_minutes==null?'暂无数据':`${behavior.actual_minutes} 分钟`}</strong></div>
 <div><span>按时提交率</span><strong>{onTime}</strong></div></div>
 <h3>知识掌握情况</h3><p className="footnote">掌握度依据有效测验证据估计；任务完成与知识掌握分开计算。开放题仅成绩模式的得分暂不计入。</p>
 <div className="student-skill-grid">{skills.map(s=><article key={s.id} className={'student-skill student-skill--'+s.level}>
 <h4>{s.name}</h4><div className="student-skill-value"><strong>{s.valueText}</strong><span>{s.label}</span></div>
 {s.known&&<progress max={1} value={s.p} aria-label={s.name+'掌握度估计'}/>}
 <small>{s.known?`有效证据 ${s.item.evidence_count} 条`:'需完成有效测评后判断'}</small></article>)}</div>
 {!skills.length&&<p className="muted">暂无有效测验证据，不能推断为薄弱。</p>}
 <section className="student-detail-attention"><h3>重点关注</h3>
 {weak.map(s=><p key={s.id}><strong>{s.name} · {s.valueText}</strong><br/>建议核对近期作答，安排针对性练习。</p>)}
 {(student.risk_summary||[]).filter((r:any)=>r.reason!=='有效测验证据低于0.45').map((r:any,i:number)=><p key={i}>{r.reason==='任务逾期未交'?`有 ${r.count} 项任务逾期未交，建议核对提交情况。`:r.reason}</p>)}
 {!weak.length&&!(student.risk_summary||[]).some((r:any)=>r.reason!=='有效测验证据低于0.45')&&<p className="muted">暂无已识别的重点关注事项；不代表所有知识点均已掌握。</p>}
 </section>
 {(student.learning_context?.goals||[]).map((g:any)=><p key={g.id}>本班关联目标：{g.title}</p>)}
 <p className="footnote">画像更新：{generatedAt?new Date(generatedAt).toLocaleString():'时间待同步'}{stale?'（当前显示上一有效快照）':''} · 仅显示本班授权数据。</p>
 <details><summary>数据说明</summary><p className="footnote">画像版本 {version}。低于45%需重点巩固；45%至不足75%建议巩固；75%及以上达到掌握参考线。无有效证据不按0%处理。分类按原始数值判断，显示值向下保留至一位小数，避免跨越状态边界。不展示班外私人目标。</p></details>
 </section>
}
