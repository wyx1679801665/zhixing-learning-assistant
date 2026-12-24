import {useEffect,useState} from 'react';
import {api} from './api';

export function DiagnosticMastery({mastery,goalId}:{mastery:Record<string,any>;goalId:string}){
 const [names,setNames]=useState<Record<string,string>>({});
 useEffect(()=>{
  let active=true;
  Promise.allSettled([
   api<{skills:{id:string;name:string;graph_skill_id?:string}[]}>('/engineering-goals/catalog'),
   api<{skills:{id:string;name:string;graph_skill_id?:string}[]}>('/engineering-goals/'+goalId+'/readiness')
  ]).then(results=>{
   if(!active)return;
   const labels:Record<string,string>={};
   for(const result of results)if(result.status==='fulfilled')for(const skill of result.value.skills){
    labels[skill.id]=skill.name;labels['catalog:'+skill.id]=skill.name;
    if(skill.graph_skill_id)labels[skill.graph_skill_id]=skill.name;
   }
   setNames(labels);
  }).catch(()=>{});
  return()=>{active=false};
 },[goalId]);
 const entries=Object.entries(mastery);
 return <section aria-label="本次诊断后的知识点掌握情况">
  <h3>本次诊断后的知识点掌握情况</h3>
  <p className="footnote">掌握度是系统根据有效测验证据估计的结果，不是本次考试分数；证据较少时仍需结合后续练习判断。</p>
  {entries.length?<ul>{entries.map(([skill,value],index)=>{
   const score=Math.round(value.probability*100);
   return <li key={skill} style={{marginBottom:12,overflowWrap:'anywhere'}}>
    <strong>{names[skill]||`知识点 ${index+1}（名称暂不可用）`}</strong>
    <span> · 掌握度 {score}% · {value.evidence_count} 条有效测验证据</span>
   </li>;
  })}</ul>:<p>暂无可展示的掌握度记录。</p>}
  {!!entries.length&&<details><summary>查看知识点技术编号</summary>{entries.map(([skill],index)=><p key={skill}>{names[skill]||`知识点 ${index+1}`}：{skill}</p>)}</details>}
 </section>;
}
