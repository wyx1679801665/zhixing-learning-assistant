import {useEffect,useState} from 'react';
import {api} from './api';
import {SkillName} from './AdditionalSkillPicker';

type Dim={name:string;max:string;skills?:string[]};

export function OpenRubricDraft({taskId,onChanged}:{taskId:string;onChanged?:()=>Promise<void>}){
 const [versions,setVersions]=useState<any[]>([]),[message,setMessage]=useState(''),[busy,setBusy]=useState(false);
 const [dims,setDims]=useState<Dim[]>([{name:'',max:''}]);
 const [question,setQuestion]=useState<any>(null);
 const base='/teacher/tasks/'+taskId;
 async function perform(fn:()=>Promise<void>){setBusy(true);setMessage('');try{await fn()}catch(e){setMessage((e as Error).message)}finally{setBusy(false)}}
 async function load(){const [versions,task]=await Promise.all([api<any[]>(base+'/open-rubric-drafts'),api<any>(base)]);setVersions(versions);setQuestion(task.questions?.[0]||null)}
 useEffect(()=>{setVersions([]);setMessage('');void perform(load)},[taskId]);
 function mapped(d:Dim):string[]{return d.skills??question?.rubric_dimensions?.find((x:any)=>x.name.trim()===d.name.trim())?.skills??(question?.additional_skills?.length?[]:question?.skill?[question.skill]:[])}
 function build():Record<string,number>{
  const dimensions:Record<string,number>={};
  for(const d of dims){
   const name=d.name.trim();const value=Number(d.max);
   if(!name||name.length>80||Object.prototype.hasOwnProperty.call(dimensions,name)||!Number.isInteger(value)||value<1||value>100)throw Error('请填写不重复的维度名称和1至100整数满分');
   dimensions[name]=value;
  }
  if(!dims.length||dims.length>12)throw Error('须填写1至12个维度');
  return dimensions;
 }
 return <section><p>生成或填写维度后保存草稿，管理员审核通过即可启用并发布。</p>
  <button type="button" disabled={busy} onClick={()=>void perform(async()=>{
    await api(base+'/open-rubric-drafts','POST',{from_question:true});
    await load();await onChanged?.();setMessage('已根据任务题目快照创建评分版本，知识点映射一并送管理员审核');
  })}>使用题目评分维度生成送审版本</button>
  <p className="footnote">从题库选入的主观题，可直接使用题目保存的维度和知识点映射。此操作不会自动批准或发布任务。</p>
  <fieldset><legend>评分维度（1至12个）</legend>
   {dims.map((d,i)=><p key={i}>
    <input placeholder="维度名称" maxLength={80} disabled={busy} value={d.name} onChange={e=>setDims(dims.map((x,j)=>j===i?{...x,name:e.target.value}:x))}/>
    <input placeholder="满分" type="number" min={1} max={100} style={{width:'6em',marginLeft:'.5em'}} disabled={busy} value={d.max} onChange={e=>setDims(dims.map((x,j)=>j===i?{...x,max:e.target.value}:x))}/>
    <button type="button" disabled={busy||dims.length<=1} style={{marginLeft:'.5em'}} onClick={()=>setDims(dims.filter((_,j)=>j!==i))}>删除</button>
    {question&&[question.skill,...(question.additional_skills||[])].filter(Boolean).map((id:string)=><label key={id}><input type="checkbox" disabled={busy} checked={mapped(d).includes(id)} onChange={e=>setDims(dims.map((x,j)=>j===i?{...x,skills:e.target.checked?[...mapped(x),id]:mapped(x).filter(s=>s!==id)}:x))}/><SkillName id={id}/></label>)}
   </p>)}
   <button type="button" disabled={busy||dims.length>=12} onClick={()=>setDims([...dims,{name:'',max:''}])}>添加维度</button>
   <button type="button" disabled={busy} style={{marginLeft:'.5em'}} onClick={()=>{setDims([{name:'内容正确性',max:'10'},{name:'要求覆盖度',max:'10'},{name:'论证依据充分性',max:'10'},{name:'表达规范性',max:'10'}]);setMessage('已填入经典四维（共 40 分），可修改后保存送审，也可用 AI 按题目定制')}}>填入经典四维</button>
   <button type="button" disabled={busy} style={{marginLeft:'.5em'}} onClick={()=>void perform(async()=>{
    const s=await api(base+'/open-rubric-suggest','POST');
    setDims(Object.entries(s.dimensions).map(([name,max])=>({name,max:String(max)})));
    setMessage('AI 建议已生成（通用维度保底 + 按题目定制，共 '+s.total+' 分），请核对修改后保存草稿送审');
   })}>AI 生成建议维度</button>
   <button type="button" disabled={busy} style={{marginLeft:'.5em'}} onClick={()=>void perform(async()=>{
    const dimensions=build();
    await api(base+'/open-rubric-drafts','POST',{dimensions,total:Object.values(dimensions).reduce((a,b)=>a+b,0),dimension_skills:Object.fromEntries(dims.map(d=>[d.name.trim(),mapped(d)]))});
    await load();setMessage('草稿已保存，等待管理员审核');
   })}>保存评分版本草稿</button>
  </fieldset>
  {versions.map(v=>{let summary='';try{const p=JSON.parse(v.payload);summary=Object.entries(p.dimensions||{}).map(([k,m])=>k+' '+m+'分').join(' · ')+'（总分 '+p.total+'）'}catch{/*保留原样*/}
   return <div key={v.id}><p>评分标准 v{v.seq||1} · {v.latest_review?(v.latest_review.approved?'审核通过':'审核未通过'):'待审核'}</p>
   {summary&&<p className="muted">{summary}</p>}
   {(()=>{try{const p=JSON.parse(v.payload);return Object.entries(p.dimension_skills||{}).map(([name,ids])=><p key={name}>{name}：{(ids as string[]).length?(ids as string[]).map((id,j)=><span key={id}>{j?'、':''}<SkillName id={id}/></span>):'通用维度'}</p>)}catch{return null}})()}
   {v.matches_current===false&&<p role="alert">题目或知识点映射已修改，该评分标准已失效，请重新生成或填写维度后保存送审。</p>}
   {v.latest_review&&!v.latest_review.approved&&v.latest_review.evidence&&<p role="alert">审核意见:{v.latest_review.evidence}</p>}
   {v.latest_review?.approved===1&&v.matches_current!==false&&<button type="button" disabled={busy} onClick={()=>void perform(async()=>{await api(base+'/open-rubric-binding','POST',{rubric_id:v.id});setMessage('已启用评分版本，可继续预览接收人并发布');await load();await onChanged?.()})}>启用此版本</button>}
  </div>})}
  {message&&<p role="status">{message}</p>}
 </section>
}
