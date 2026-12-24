import {useEffect,useState} from 'react';
import {api} from './api';

function DraftEditor({draft,onSave,busy}:{draft:any;onSave:(value:any)=>void;busy:boolean}){
 const [value,setValue]=useState<any>(()=>structuredClone(draft.payload));
 const changeQuestion=(i:number,key:string,v:any)=>setValue({...value,questions:value.questions.map((q:any,j:number)=>j===i?{...q,[key]:v}:q)});
 return <details><summary>编辑先修内容（保存后需重新审核）</summary><form onSubmit={e=>{e.preventDefault();onSave(value)}}>
 <label className="field">教学正文<textarea required value={value.body} onChange={e=>setValue({...value,body:e.target.value})}/></label>
 <label className="field">更早的先修依赖（每行一个；请核对确实无依赖后再留空）<textarea value={value.prerequisites.join('\n')} onChange={e=>setValue({...value,prerequisites:e.target.value.split('\n').map(s=>s.trim()).filter(Boolean)})}/></label>
 {value.questions.map((q:any,i:number)=><fieldset key={i}><legend>{({diagnostic:'初测',practice:'练习',retest:'重测'} as any)[q.phase]}</legend>
 <label className="field">题干<textarea required value={q.prompt} onChange={e=>changeQuestion(i,'prompt',e.target.value)}/></label>
 <label className="field">选项（每行一个）<textarea required value={q.options.join('\n')} onChange={e=>changeQuestion(i,'options',e.target.value.split('\n'))}/></label>
 <label className="field">正确选项序号<input type="number" min={1} max={q.options.length} value={q.answer+1} onChange={e=>changeQuestion(i,'answer',Number(e.target.value)-1)}/></label>
 <label className="field">解析<textarea required value={q.explanation} onChange={e=>changeQuestion(i,'explanation',e.target.value)}/></label>
 </fieldset>)}<button disabled={busy}>保存内容并重新送审</button></form></details>
}

export function SupplementPackage({unitId,onPublished}:{unitId:string;onPublished:()=>void}){
 const [data,setData]=useState<any>(null),[busy,setBusy]=useState(false),[error,setError]=useState('');
 const base='/admin/goal-supplement-units/'+unitId+'/package';
 async function load(){setData(await api(base,'POST',{}))}
 useEffect(()=>{void load().catch(e=>setError(e.message))},[unitId]);
 async function act(fn:()=>Promise<any>){setBusy(true);setError('');try{await fn();await load()}catch(e){setError((e as Error).message);await load().catch(()=>{})}finally{setBusy(false)}}
 function update(body:any){void act(()=>api(base,'PATCH',{version:data.version,...body}))}
 if(!data)return <p role="status">{error||'正在准备课程结构与自动映射…'}</p>;
 const plan=data.plan;
 return <section className="supplement-package" aria-label="课程包映射与发布">
 <h4>课程结构与自动映射</h4><p>系统自动分配新条目的编号。请核对名称与先修关系；所有新增内容审核通过后统一发布。</p>
 {error&&<p role="alert">{error}</p>}
 <button type="button" disabled={busy} onClick={()=>void act(()=>api(base+'/recommend','POST',{}))}>请模型推荐已有目录关联</button>
 {plan.recommendation&&<div role="status"><p>{plan.recommendation.reason}</p>
 {Object.entries(plan.recommendation.selection).map(([key,value])=><p key={key}>{({course_id:'课程',chapter_id:'章节',skill_id:'目标知识点',prerequisites:'先修'} as any)[key]}：{key==='prerequisites'?(value as any[]).map(v=>data.options.skills.find((x:any)=>x.id===v)?.name||'新建并补齐').join('、'):data.options[key==='course_id'?'courses':key==='chapter_id'?'chapters':'skills'].find((x:any)=>x.id===value)?.name||'新建'}</p>)}
 <button type="button" disabled={busy} onClick={()=>update(plan.recommendation.selection)}>确认采用上述推荐</button></div>}
 <label className="field">课程<select disabled={busy} value={plan.course_ambiguous?'?':plan.course_id||''} onChange={e=>update({course_id:e.target.value||null})}>
 {plan.course_ambiguous&&<option value="?" disabled>存在同名课程，请选择</option>}<option value="">新建：{plan.course_name}</option>{data.options.courses.map((x:any)=><option key={x.id} value={x.id}>{x.name}</option>)}</select></label>
 {(['chapter','skill'] as const).map((kind)=><label className="field" key={kind}>{kind==='chapter'?'章节':'目标知识点'}<select disabled={busy} value={plan[kind+'_ambiguous']?'?':plan[kind+'_id']||''} onChange={e=>update({[kind+'_id']:e.target.value||null})}>
 {plan[kind+'_ambiguous']&&<option value="?" disabled>存在同名项，请选择</option>}<option value="">新建：{plan[kind+'_name']}</option>{data.options[kind==='chapter'?'chapters':'skills'].map((x:any)=><option key={x.id} value={x.id}>{x.name}</option>)}</select></label>)}
 {plan.prerequisites.map((p:any,i:number)=><article className="listrow" key={p.unit_id}><h4>先修：{p.name}</h4>
 <label className="field">关联知识点<select disabled={busy} value={p.ambiguous?'?':p.skill_id||''} onChange={e=>update({prerequisites:plan.prerequisites.map((v:any,j:number)=>j===i?(e.target.value||null):v.skill_id)})}>
 {p.ambiguous&&<option value="?" disabled>存在同名项，请选择</option>}<option value="">新建并补齐：{p.name}</option>{data.options.skills.map((x:any)=><option key={x.id} value={x.id}>{x.name}</option>)}</select></label>
 {p.needs_content&&!p.draft&&<><p>{p.state==='generating'?'正在生成，可稍后刷新查看':p.error||'缺少正式内容，生成后交管理员审核。'}</p><button type="button" disabled={busy} onClick={()=>void act(()=>api(base+'/prerequisites/'+i+'/generate','POST',{}))}>{p.state==='failed'?'重试生成先修草稿':'生成先修草稿'}</button></>}
 {p.needs_content&&p.draft&&<><p>状态：{({pending_review:'待审核',approved:'审核通过',rejected:'已驳回'} as any)[p.draft.status]} {p.draft.review_comment}</p>
 <details><summary>查看完整正文与三类题目</summary><p className="reading">{p.draft.payload.body}</p>{p.draft.payload.questions.map((q:any,j:number)=><div key={j}><p>{q.phase}：{q.prompt}</p><ol>{q.options.map((o:string,k:number)=><li key={k}>{o}</li>)}</ol><p>正确选项：{q.answer+1}；{q.explanation}</p></div>)}</details>
 <DraftEditor key={JSON.stringify(p.draft.payload)} draft={p.draft} busy={busy} onSave={value=>void act(()=>api(base+'/prerequisites/'+i,'PATCH',{version:data.version,payload:value}))}/>
 {p.draft.status==='pending_review'&&<form onSubmit={e=>{e.preventDefault();const f=new FormData(e.currentTarget);void act(()=>api('/admin/goal-supplement-units/'+p.unit_id+'/review','POST',{approved:f.get('decision')==='approve',comment:String(f.get('comment')),expected_payload:p.draft.payload}))}}>
 <label className="field">审核结论<select name="decision"><option value="approve">审核通过</option><option value="reject">驳回</option></select></label><label className="field">审核依据<input name="comment" required maxLength={1000}/></label><button disabled={busy}>提交先修内容审核</button></form>}</>}
 </article>)}
 <details><summary>查看系统编号</summary><pre className="source-excerpt">{JSON.stringify({...data.planned_ids,prerequisites:plan.prerequisites.map((p:any)=>({name:p.name,id:p.skill_id||'supplement-skill-'+p.unit_id}))},null,2)}</pre></details>
 {data.issues.length>0?<><p>发布前还需处理：</p><ul>{data.issues.map((s:string,i:number)=><li key={i}>{s}</li>)}</ul></>:<p>内容与映射已准备，可确认发布。</p>}
 <button type="button" disabled={busy} onClick={()=>void act(load)}>刷新检查</button>
 <button type="button" disabled={busy||data.issues.length>0||data.status==='published'} onClick={()=>void act(async()=>{await api(base+'/publish','POST',{version:data.version,confirmed:true});onPublished()})}>确认并发布课程包</button>
 </section>
}
