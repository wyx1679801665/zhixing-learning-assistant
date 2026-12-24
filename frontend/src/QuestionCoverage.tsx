import {useEffect,useState} from 'react';
import {api} from './api';

const phases:Record<string,string>={diagnostic:'初测',practice:'练习',retest:'重测'};
export function QuestionCoverage(){
 const [items,setItems]=useState<any[]>([]),[error,setError]=useState(''),[course,setCourse]=useState('');
 useEffect(()=>{api<{items:any[]}>('/admin/learning/question-coverage').then(r=>setItems(r.items)).catch(e=>setError(e.message))},[]);
 const courses=[...new Map(items.map(i=>[i.course_id,i.course_name])).entries()];
 const shown=items.filter(i=>!course||i.course_id===course);
 return <details className="card"><summary>课程题库覆盖</summary><p>按课程和知识点核对三种用途的正式题、草稿题及停用题。草稿尚未正式发布；已发布题数是目录库存，学生实际可用题还受已见题和权限影响。</p>
  {error&&<p role="alert">{error}</p>}
  <label>课程<select value={course} onChange={e=>setCourse(e.target.value)}><option value="">全部课程</option>{courses.map(([id,name])=><option key={id} value={id}>{name}</option>)}</select></label>
  <p>共 {shown.length} 个课程知识点；三用途齐备 {shown.filter(i=>Object.keys(phases).every(p=>i.counts[p].published>0)).length} 个</p>
  {shown.map(i=><details key={i.course_id+':'+i.skill_id}><summary>{i.course_name} · {i.skill_name} · {Object.keys(phases).filter(p=>!i.counts[p].published).map(p=>phases[p]+'缺题').join('、')||'三用途齐备'}</summary>
   {Object.entries(phases).map(([p,label])=><p key={p}>{label}：已发布 {i.counts[p].published} · 草稿 {i.counts[p].draft} · 已停用 {i.counts[p].disabled}</p>)}
  </details>)}
  </details>;
}
