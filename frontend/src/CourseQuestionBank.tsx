import {useEffect,useState} from 'react';
import {api,ApiError} from './api';

type Item={id:string;title:string};
type Course={id:string;name:string};
type Question={
 id:string;skill_name:string;chapter_id:string|null;chapter_ids?:string[];phase:string;kind?:string;
 prompt:string;options:string[];answer:number;explanation:string;source:string;
};
type Bank={chapters:Item[];questions:Question[];assessment_mode:string;references?:{id:string;title:string;url:string;note:string}[]};
const phaseNames:Record<string,string>={diagnostic:'初测',practice:'练习',retest:'重测'};

export function CourseQuestionBank(){
 const [courses,setCourses]=useState<Course[]>([]);
 const [course,setCourse]=useState('');
 const [chapter,setChapter]=useState('');
 const [phase,setPhase]=useState('');
 const [data,setData]=useState<Bank|null>(null);
 const [error,setError]=useState('');
 const [loading,setLoading]=useState(true);
 useEffect(()=>{
  let current=true;
  api<{courses:Course[]}>('/curriculum/catalog').then(({courses})=>{
   if(current){setCourses(courses);setCourse(courses[0]?.id||'');setLoading(!!courses.length)}
  }).catch(e=>{if(current){setError(e.message);setLoading(false)}});
  return ()=>{current=false};
 },[]);
 useEffect(()=>{
  if(!course)return;
  let current=true;
  api<Bank>('/learning/courses/'+encodeURIComponent(course)+'/question-bank').then(bank=>{
   if(!current)return;
   setData(bank);
   setChapter(bank.chapters.find(item=>bank.questions.some(q=>(q.chapter_ids||[q.chapter_id]).includes(item.id)))?.id
    ??(bank.questions.some(q=>q.chapter_id===null)?'unassigned':bank.chapters[0]?.id||''));
  }).catch(e=>{
   if(current)setError(e instanceof ApiError&&e.status===404&&e.message==='Not Found'
    ?'本地服务还未载入课程题库接口，请重启后端后刷新。':e.message);
  }).finally(()=>{if(current)setLoading(false)});
  return ()=>{current=false};
 },[course]);
 const visible=data?.questions.filter(q=>(chapter==='unassigned'?q.chapter_id===null:(q.chapter_ids||[q.chapter_id]).includes(chapter))&&(!phase||q.phase===phase))||[];
 return <section className="card" aria-label="课程章节题库">
  <h2>课程章节题库</h2>
  <div className="course-question-filters">
   <label className="field">课程<select value={course} disabled={!courses.length} onChange={e=>{
    setCourse(e.target.value);setData(null);setChapter('');setPhase('');setError('');setLoading(true);
   }}>
    {!courses.length&&<option value="">暂无可选课程</option>}
    {courses.map(item=><option key={item.id} value={item.id}>{item.name}</option>)}
   </select></label>
   <label className="field">章节<select value={chapter} disabled={!data||!chapter} onChange={e=>{setChapter(e.target.value);setPhase('')}}>
    {!chapter&&<option value="">暂无可选章节</option>}
    {data?.chapters.map(item=><option key={item.id} value={item.id}>{item.title}（{data.questions.filter(q=>(q.chapter_ids||[q.chapter_id]).includes(item.id)).length}题）</option>)}
    {data?.questions.some(q=>q.chapter_id===null)&&<option value="unassigned">未分章知识点</option>}
   </select></label>
   <label className="field">题目用途<select value={phase} disabled={!data} onChange={e=>setPhase(e.target.value)}>
    <option value="">全部用途</option>{Object.entries(phaseNames).map(([id,name])=><option key={id} value={id}>{name}</option>)}
   </select></label>
  </div>
  {loading&&<p role="status">正在读取课程题库…</p>}
  {error&&<p role="alert">{error}</p>}
  {data&&<p>已发布 · {visible.length} 题</p>}
  {data&&!visible.length&&<p className="muted">{data.assessment_mode==='project_rubric'
   ?'本课程以项目成果和评价量规为主。'
   :'当前章节和用途暂无已发布题目，可切换章节或用途。'}</p>}
  {!!data?.references?.length&&<details className="course-bank-question">
   <summary>BIT-AI 试卷与学习文档（{data.references.length}）</summary>
   <ul>{data.references.map(item=><li key={item.id}>
    <a href={item.url} target="_blank" rel="noreferrer">{item.title} ↗</a>
    <p className="muted">{item.note}</p>
   </li>)}</ul>
  </details>}
  {visible.map(q=><details className="course-bank-question" key={q.id}>
   <summary><small className="tag">{phaseNames[q.phase]||q.phase}{q.kind==='fill'?' · 填空':' · 单选'}</small> {q.prompt}</summary>
   <p className="muted">知识点 · {q.skill_name}</p>
   {q.kind!=='fill'&&<ol>{q.options.map((option,index)=><li key={index}>{option}</li>)}</ol>}
   <p><strong>正确答案</strong> {q.kind==='fill'?q.options.join('、'):q.options[q.answer]}</p>
   <p><strong>解析</strong> {q.explanation}</p>
   <p className="muted">{q.source}</p>
  </details>)}
 </section>
}
