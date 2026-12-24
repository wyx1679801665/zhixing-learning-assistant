import {useEffect,useRef,useState} from 'react';
import {api,ApiError} from './api';
type Obj=Record<string,any>;

export function ChapterManager({courseId,skills,structure,onChanged}:{courseId:string;skills:Obj[];structure:Obj;onChanged:()=>Promise<void>}){
 const [selected,setSelected]=useState(''),[title,setTitle]=useState(''),[newTitle,setNewTitle]=useState(''),[query,setQuery]=useState('');
 const [checked,setChecked]=useState<string[]>([]),[operation,setOperation]=useState('add'),[busy,setBusy]=useState(false),[message,setMessage]=useState(''),[error,setError]=useState('');
 const lock=useRef(false);const chapters:Obj[]=structure?.chapters||[];const current=chapters.find(ch=>ch.id===selected);
 useEffect(()=>{setSelected(old=>chapters.some(ch=>ch.id===old)?old:chapters[0]?.id||'')},[JSON.stringify(chapters.map(ch=>ch.id))]);
 useEffect(()=>{setTitle(current?.title||'');setChecked([])},[selected,current?.title]);
 async function run(work:()=>Promise<any>,notice:string){if(lock.current)return;lock.current=true;setBusy(true);setMessage('');setError('');try{const result=await work();try{await onChanged()}catch(syncError){setError('请求已完成，但页面同步失败，请刷新结构后核对：'+(syncError as Error).message);return}if(result?.created_chapter_id){setSelected(result.created_chapter_id);setNewTitle('')}setChecked([]);setMessage(notice)}catch(e){setError(e instanceof ApiError&&e.status===404?'章节维护接口尚未加载或章节已不存在，请重启服务或刷新后核对。':(e as Error).message)}finally{lock.current=false;setBusy(false)}}
 const base='/admin/learning/courses/'+encodeURIComponent(courseId);
 const revision={expected_revision:structure?.revision};
 async function reorder(index:number,direction:number){const ids=chapters.map(ch=>ch.id);[ids[index],ids[index+direction]]=[ids[index+direction],ids[index]];await run(()=>api(base+'/chapters/reorder','POST',{...revision,chapter_ids:ids}),'章节顺序已保存')}
 return <details className="chapter-manager"><summary>章节与知识点维护（管理员）</summary>
  <p className="footnote">只调整本课程目录归属，不改变先修关系、掌握度或已发布任务。跨课程复用时，请先关联知识点到课程。</p>
  {message&&<p role="status">{message}</p>}{error&&<p role="alert">{error}</p>}
  <button type="button" disabled={busy} onClick={()=>void run(async()=>undefined,'章节结构已刷新')}>刷新章节结构</button>
  <fieldset disabled={busy}><legend>新建章节</legend><form onSubmit={e=>{e.preventDefault();void run(()=>api(base+'/chapters','POST',{...revision,title:newTitle}),'空章节已创建，请关联知识点')}}><label>新章节名称<input required maxLength={200} value={newTitle} onChange={e=>setNewTitle(e.target.value)}/></label><button>新建章节</button></form></fieldset>
  <fieldset disabled={busy}><legend>章节顺序</legend>{chapters.length?<ol>{chapters.map((ch,index)=><li key={ch.id}><span>{ch.title} · {ch.skill_ids.length} 个知识点</span><button type="button" aria-label={'上移'+ch.title} disabled={index===0} onClick={()=>void reorder(index,-1)}>上移</button><button type="button" aria-label={'下移'+ch.title} disabled={index===chapters.length-1} onClick={()=>void reorder(index,1)}>下移</button></li>)}</ol>:<p>暂无章节。</p>}</fieldset>
  <fieldset disabled={busy||!chapters.length}><legend>修改章节及知识点归属</legend>
   <label>维护章节<select value={selected} onChange={e=>setSelected(e.target.value)}>{chapters.map((ch,index)=><option key={ch.id} value={ch.id}>第 {index+1} 章：{ch.title}</option>)}</select></label>
   <form onSubmit={e=>{e.preventDefault();void run(()=>api(base+'/chapters/'+encodeURIComponent(selected),'PATCH',{...revision,title}),'章节名称已保存')}}><label>章节名称<input required maxLength={200} value={title} onChange={e=>setTitle(e.target.value)}/></label><button>保存章节名称</button></form>
   <label>搜索本课程知识点<input value={query} onChange={e=>setQuery(e.target.value)} placeholder="输入名称筛选"/></label>
   <div className="chapter-membership-picker">{skills.filter(s=>s.name.toLocaleLowerCase().includes(query.trim().toLocaleLowerCase())).map(s=><label className="choice" key={s.id}><input type="checkbox" checked={checked.includes(s.id)} onChange={e=>setChecked(e.target.checked?Array.from(new Set([...checked,s.id])):checked.filter(id=>id!==s.id))}/><span>{s.name}<small>{s.chapter_names?.join('、')||'未分章 · 待整理'}{current?.skill_ids.includes(s.id)?' · 本章已有':''}</small></span></label>)}</div>
   <p>已选 {checked.length} 个知识点</p><button type="button" onClick={()=>setChecked(skills.filter(s=>!s.chapter_ids?.length).map(s=>s.id))}>选择全部未分章知识点</button><button type="button" onClick={()=>setChecked([])}>清空选择</button>
   <label>归属操作<select value={operation} onChange={e=>setOperation(e.target.value)}><option value="add">关联到本章（保留其他章节归属）</option><option value="move">移动到本章（解除本课程其他章节归属）</option><option value="remove">解除与本章的关联</option></select></label>
   <button type="button" disabled={!checked.length||!selected} onClick={()=>void run(()=>api(base+'/chapter-links','POST',{...revision,chapter_id:selected,skill_ids:checked,operation}),'知识点章节归属已保存')}>保存知识点归属</button>
   <p className="footnote">移动与解除关联不会删除知识点、资料或题目。存在知识点关联或历史先修引用的章节不能直接删除。</p>
   <button type="button" disabled={!current||!!current.skill_ids.length} onClick={()=>{if(window.confirm('确认删除这个空章节？知识点和学习记录不会删除。'))void run(()=>api(base+'/chapters/'+encodeURIComponent(selected),'DELETE',revision),'空章节已删除')}}>删除空章节</button>
  </fieldset>
 </details>;
}
