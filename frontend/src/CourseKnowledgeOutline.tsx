import {useState} from 'react';
import {MaterialStudy} from './MaterialStudy';

type Obj=Record<string,any>;
export function CourseKnowledgeOutline({data,role,selected,onSelect,onOpen,onSaved,readiness}:{data:Obj;role:string;selected:string[];onSelect:(ids:string[])=>void;onOpen:(id:string)=>void;onSaved:()=>Promise<void>;readiness:any}){
 const [view,setView]=useState('chapters'),[query,setQuery]=useState('');
 const needle=query.trim().toLocaleLowerCase();
 const skills:Obj[]=data.skills||[];
 const chapters:Obj[]=data.chapter_structure?.chapters||[];
 const matches=(s:Obj)=>!needle||s.name.toLocaleLowerCase().includes(needle)||(s.chapter_names||[]).some((name:string)=>name.toLocaleLowerCase().includes(needle));
 const visible=skills.filter(matches);
 const unassigned=visible.filter(s=>!s.chapter_ids?.length);
 function table(items:Obj[],all=false){return <div className="scroll"><table><thead><tr><th>知识点</th>{all&&<th>章节归属</th>}<th>学习资料</th><th>初测／练习／重测</th></tr></thead><tbody>{items.map(s=><tr key={s.id}>
  <td>{role==='student'&&<input aria-label={'选择'+s.name} type="checkbox" checked={selected.includes(s.id)} onChange={e=>onSelect(e.target.checked?Array.from(new Set([...selected,s.id])):selected.filter(id=>id!==s.id))}/>} {s.name}{s.chapter_ids?.length>1&&<span className="audit-secondary">跨 {s.chapter_ids.length} 个章节复用，按同一知识点记录</span>}</td>
  {all&&<td>{s.chapter_names?.join('、')||'未分章 · 待整理'}</td>}
  <td>{!s.materials?.length?'待补充学习资料':s.materials.map((m:Obj)=><div key={m.id}>{role==='student'?<><span>{m.title}</span><MaterialStudy materialId={m.id} resourceId={m.resource_id} skillName={s.name} onOpen={()=>onOpen(m.resource_id)} onSaved={onSaved}/></>:<button type="button" onClick={()=>onOpen(m.resource_id)}>{m.title}</button>}<small>{m.locator}</small></div>)}</td>
  <td>{s.question_counts?.diagnostic||0}／{s.question_counts?.practice||0}／{s.question_counts?.retest||0}{role==='student'&&readiness&&<p>当前用途可用：{readiness.skills.find((r:Obj)=>r.id===s.id)?.available_count??0}题</p>}</td>
 </tr>)}</tbody></table></div>}
 return <section className="course-knowledge-outline" aria-label="章节与知识点"><h3>章节与知识点</h3>
  <p>{chapters.length} 章 · {skills.length} 个知识点 · 已分章 {data.chapter_structure?.assigned_skill_count??0} 个 · 待整理 {skills.filter(s=>!s.chapter_ids?.length).length} 个</p>
  <div className="actions"><button type="button" aria-pressed={view==='chapters'} onClick={()=>setView('chapters')}>按章节查看</button><button type="button" aria-pressed={view==='all'} onClick={()=>setView('all')}>全部知识点</button><label>搜索知识点或章节<input value={query} onChange={e=>setQuery(e.target.value)} placeholder="输入知识点或章节名称"/></label></div>
  <p className="footnote">章节用于组织内容，不代表必需先修。初测／练习／重测为当前已发布题目数量；是否可组卷以实际测验检查为准。资料上传与关联见下方“课程资料阅读与导入”。</p>
  {!skills.length&&<p>本课程尚未关联知识点。</p>}
  {view==='all'?(visible.length?table(visible,true):!!skills.length&&<p>没有匹配的知识点。</p>):<>
   {chapters.map((chapter,index)=>{const items=visible.filter(s=>chapter.skill_ids.includes(s.id));if(needle&&!items.length&&!chapter.title.toLocaleLowerCase().includes(needle))return null;
    const resources=new Set(items.flatMap(s=>(s.materials||[]).map((m:Obj)=>m.resource_id||m.id)));
    return <details className="course-chapter" key={chapter.id} open={needle?true:undefined}><summary>第 {index+1} 章：{chapter.title} · {items.length} 个知识点 · {resources.size} 份关联资料</summary>{items.length?table(items):<p className="muted">本章节尚未关联知识点。</p>}</details>})}
   {!!unassigned.length&&<details className="course-chapter unassigned-chapter" open><summary>未分章知识点 · 待整理（{unassigned.length} 个）</summary><p className="footnote">这些知识点仍可学习和测验；管理员确认归属后再归章。</p>{table(unassigned)}</details>}
   {!chapters.length&&!needle&&<p className="muted">本课程尚未建立章节，知识点保留在未分章区域。</p>}
   {!!needle&&!visible.length&&!chapters.some(ch=>ch.title.toLocaleLowerCase().includes(needle))&&<p>没有匹配的章节或知识点。</p>}
  </>}
 </section>;
}
