import {useEffect,useState} from 'react';
import {api} from './api';
import {SkillPicker} from './SkillPicker';

type Skill={id:string;name:string;course?:string};
export function SkillName({id}:{id:string}){
 const [name,setName]=useState('知识点名称待同步');
 useEffect(()=>{let active=true;setName('知识点名称待同步');api<{skills:Skill[]}>('/curriculum/skills/search?q='+encodeURIComponent(id)).then(r=>{if(active)setName(r.skills.find(s=>s.id===id)?.name||({functions:'函数基础',recursion:'递归与结束条件',stack:'调用栈与综合练习'} as Record<string,string>)[id]||'目录外知识点，请重新选择')}).catch(()=>{if(active)setName('名称读取失败，请刷新')});return()=>{active=false}},[id]);
 return <span>{name}</span>;
}
/** Uses the same live catalogue search as objective questions. IDs are never free text. */
export function AdditionalSkillPicker({primary,value,onChange,maxTotal=5,disabled=false}:{primary:string;value:string[];onChange:(ids:string[])=>void;maxTotal?:number;disabled?:boolean}){
 const [names,setNames]=useState<Record<string,Skill>>({}),[message,setMessage]=useState('');
 const ids=value.filter((id,index)=>id!==primary&&value.indexOf(id)===index);
 useEffect(()=>{let active=true;Promise.all(ids.map(id=>api<{skills:Skill[]}>('/curriculum/skills/search?q='+encodeURIComponent(id)).then(r=>r.skills.find(s=>s.id===id)))).then(rows=>{if(active)setNames(Object.fromEntries(rows.filter((s):s is Skill=>!!s).map(s=>[s.id,s]))) }).catch(()=>{if(active)setMessage('部分知识点名称暂时无法读取，请稍后重试')});return()=>{active=false}},[JSON.stringify(ids)]);
 return <fieldset disabled={disabled}><legend>其他考查知识点（可选）</legend><p className="footnote">与主要知识点合计最多 {maxTotal} 个。输入关键字匹配真实目录，点击候选添加；不会将总分自动计入所有知识点。</p>
 <ul className="additional-skill-list">{ids.map(id=><li key={id}><span>{names[id]?.name||'知识点名称待同步'}{names[id]?.course?`（${names[id].course}）`:''}</span><button type="button" onClick={()=>onChange(ids.filter(i=>i!==id))}>移除</button></li>)}</ul>
 {ids.length<maxTotal-1&&<SkillPicker key={ids.join('|')} value="" ariaLabel="添加其他考查知识点" placeholder="输入关键字匹配并添加知识点" onChange={id=>{if(id===primary||ids.includes(id)){setMessage('该知识点已选为主要知识点或已添加');return}setMessage('');onChange([...ids,id])}}/>}
 {message&&<p role="status">{message}</p>}</fieldset>
}
