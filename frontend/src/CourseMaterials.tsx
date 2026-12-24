import {useEffect,useRef,useState} from 'react';
import {api} from './api';
import {ResourcePreview} from './ResourcePreview';
import courseOutlines from './courseOutlineReferences.json';
function FileType({filename,kind}:{filename?:string;kind?:string}){
 const extension=filename?.match(/\.([a-z0-9]+)$/i)?.[1]?.toUpperCase();
 return <small className="tag">{kind==='link'?'外链':extension||'文件'}</small>;
}

type SharedSkill={id:string;name:string;origin_course:string};

function ShareKnowledge({courseId,chapters,onSaved}:{courseId:string;chapters:{id:string;title:string}[];onSaved:()=>Promise<void>}) {
 const [query,setQuery]=useState(''),[skills,setSkills]=useState<SharedSkill[]>([]),[message,setMessage]=useState(''),[busy,setBusy]=useState(false);
 return <details className="listrow">
  <summary>关联已有知识点</summary>
  <form onSubmit={async e=>{
   e.preventDefault();setBusy(true);setMessage('');
   try{setSkills(await api('/admin/curriculum/skills?'+new URLSearchParams({q:query})));setMessage('已完成检索。')}
   catch(e){setMessage((e as Error).message)}finally{setBusy(false)}
  }}>
   <label className="field">知识点名称<input value={query} onChange={e=>setQuery(e.target.value)} required/></label>
   <button disabled={busy}>查找知识点</button>
  </form>
  {!!skills.length&&<form onSubmit={async e=>{
   e.preventDefault();const form=new FormData(e.currentTarget);setBusy(true);setMessage('');
   try{await api('/admin/learning/courses/'+courseId+'/skills','POST',{skill_id:form.get('skill'),chapter_id:form.get('chapter')||null});await onSaved();setMessage('知识点已关联。')}
   catch(e){setMessage((e as Error).message)}finally{setBusy(false)}
  }}>
   <label className="field">选择知识点<select name="skill">{skills.map(skill=><option key={skill.id} value={skill.id}>{skill.name} · {skill.origin_course}</option>)}</select></label>
   <label className="field">放入章节<select name="chapter"><option value="">只关联课程，暂不分章</option>{chapters.map(chapter=><option key={chapter.id} value={chapter.id}>{chapter.title}</option>)}</select></label>
   <button className="primary" disabled={busy}>保存关联</button>
  </form>}
  {message&&<p role="status">{message}</p>}
 </details>;
}

export function CourseMaterials({courseId,role,onOpen,refreshToken='',onCourseChanged}:{courseId:string;role:string;onOpen:(id:string)=>void;refreshToken?:string;onCourseChanged?:()=>Promise<void>}){
 const [course,setCourse]=useState<any>(null),[structure,setStructure]=useState<any>(null),[chapter,setChapter]=useState(''),[target,setTarget]=useState<any>(null),[error,setError]=useState(''),[preview,setPreview]=useState<any>(null);
 const previewRef=useRef<HTMLElement>(null);
 useEffect(()=>{if(preview)previewRef.current?.scrollIntoView({block:'start'})},[preview]);
 const localDocuments=[...new Map<string,any>([
  ...(course?.imported_materials||[]),
  ...(course?.skills||[]).flatMap((skill:any)=>skill.materials||[])
 ].filter((item:any)=>item.kind!=='link').map((item:any)=>[item.resource_id,item])).values()];
 async function load(){const [c,s]=await Promise.all([api('/learning/courses/'+courseId),api('/learning/courses/'+courseId+'/structure')]);setCourse(c);setStructure(s);setChapter(old=>old==='other'||s.chapters.some((ch:any)=>ch.id===old)?old:s.chapters[0]?.id||'other')}
 useEffect(()=>{void load().catch(e=>setError(e.message))},[courseId,refreshToken]);
 const chapters=structure?.chapters||[];
 const selectedChapter=chapters.find((c:any)=>c.id===chapter);
 const ids=new Set(selectedChapter?.skills.map((s:any)=>s.id)||[]);
 const chapterPrerequisites=(structure?.chapter_prerequisites||[]).filter((p:any)=>p.after_id===chapter);
 const fromLectures=chapters.some((ch:any)=>ch.id.includes('-LX-CH'));
 const outline=courseOutlines[courseId as keyof typeof courseOutlines];
 const usesReference=outline&&chapters.length===outline.units.length&&
  outline.units.every(([title],index)=>chapters[index]?.title===title);
 const unitReferences: Record<string,string[]>|undefined=usesReference&&'unit_references' in outline?outline.unit_references:undefined;
 const unitReference=unitReferences?.[selectedChapter?.title];
 const hasCoursePrerequisites=Boolean(structure?.course_prerequisites?.length||structure?.external_requirements?.length);
 const assigned=new Set(chapters.flatMap((c:any)=>c.skills.map((s:any)=>s.id)));
 return <section className="course-materials"><h3>章节、知识点与学习资料</h3>{role==='admin'&&course&&<ShareKnowledge key={courseId} courseId={courseId} chapters={course.all_chapters||chapters} onSaved={async()=>{await load();await onCourseChanged?.()}}/>} {structure&&<p>{chapters.length} 个章节或学习单元 · {course?.skills.length??0} 个知识点 · {usesReference?outline.label:fromLectures?'按乐学课件整理':'项目目录，乐学讲次待核对'}</p>}{usesReference&&'url' in outline&&<p><a href={outline.url} target="_blank" rel="noreferrer">查看章节参考来源 ↗</a></p>}{role==='teacher'&&course&&<section className="listrow" aria-label="本地文档">
 <h4>本地文档（{localDocuments.length} 份）</h4>
 {localDocuments.length?<details><summary>查看本地文档列表</summary>
  {localDocuments.map(item=><div className="material-actions material-entry" key={item.resource_id}>
   <FileType filename={item.filename} kind={item.kind}/>
   <button type="button" onClick={()=>{setError('');void api('/resources/'+encodeURIComponent(item.resource_id))
    .then(r=>{if(r.current_version!==item.resource_version_id)throw new Error('资料版本已更新，请重新打开课程。');setPreview(r)})
    .catch(e=>setError(e.message))}}>{item.title}</button>
   <a href={'/api/v1/resources/'+encodeURIComponent(item.resource_id)+'/download'}>下载</a>
  </div>)}
 </details>:<p className="muted">本课暂无向你开放的本地文档。可查看外部参考，或在知识点下导入班级资料。</p>}
 </section>}{hasCoursePrerequisites&&<details><summary>课程先修</summary><ul>{structure.course_prerequisites.map((p:any)=><li key={p.before_id}>{p.name} · {p.kind==='required'?'基础能力':'建议先修'}。{p.reason}</li>)}{structure.external_requirements.map((p:any)=><li key={p.name}>{p.name}。{p.reason}</li>)}</ul></details>}{error&&<p role="alert">{error}</p>}<div className="course-reader"><div className="course-reader-sidebar">
 <label className="chapter-picker">当前章节<select value={chapter} onChange={e=>setChapter(e.target.value)} disabled={!chapters.length}>
 {chapters.map((ch:any)=><option value={ch.id} key={ch.id}>{ch.position}. {ch.title}</option>)}
 {(!chapters.length||course?.skills.some((skill:any)=>!assigned.has(skill.id)))&&<option value="other">未分章知识点</option>}
 </select></label>
 <nav className="course-chapter-list" aria-label="课程章节">{chapters.map((c:any)=><button key={c.id} aria-pressed={chapter===c.id} onClick={()=>setChapter(c.id)}>{c.position}. {c.title}（{c.skills.length}）</button>)}{course?.skills.some((s:any)=>!assigned.has(s.id))&&<button onClick={()=>setChapter('other')}>未分章知识点</button>}</nav></div><div className="course-reader-content">{structure&&!chapters.length&&<p>暂无已归档章节，请查看下方课程资料。</p>}{selectedChapter&&<h4>{selectedChapter.title}</h4>}{unitReference&&<p><a href={unitReference[1]} target="_blank" rel="noreferrer">{unitReference[0]} ↗</a></p>}{!!chapterPrerequisites.length&&<p>章节先修建议：{chapterPrerequisites.map((p:any)=>p.before_name).join('、')}</p>}{course?.skills.filter((s:any)=>chapter==='other'?!assigned.has(s.id):ids.has(s.id)).map((s:any)=><section className="listrow" key={s.id}><h5>{s.name}</h5>{(structure?.skill_prerequisites||[]).filter((p:any)=>p.after_id===s.id).map((p:any)=><p key={p.before_id}>{p.kind==='required'?'必需基础':'建议先修'}：{p.before_name}</p>)}<button onClick={()=>setTarget(s)}>{role==='student'?'导入个人资料':role==='teacher'?'导入班级资料':'导入全校资料'}</button>{s.outdated_materials?.map((m:any)=><p role="status" key={m.id}>{m.title}：关联版本已更新，请通过“导入资料”重新核对当前版本与位置。旧关联不会自动换版。</p>)}{!s.materials.length&&<p>暂无配套正文；仍可进入规划并分配时间。</p>}{s.materials.map((m:any)=><div className="material-entry" key={m.id}><div className="material-actions"><FileType filename={m.filename} kind={m.kind}/>{m.kind==='link'?<a href={m.filename} target="_blank" rel="noopener noreferrer">{m.title} · 打开原站</a>:<button onClick={()=>{setError('');void api('/resources/'+m.resource_id).then(r=>{if(r.current_version!==m.resource_version_id)throw new Error('资料已更新，请管理员重新确认关联');setPreview(r)}).catch(e=>setError(e.message))}}>{m.title}</button>}{m.kind!=='link'&&<a href={'/api/v1/resources/'+m.resource_id+'/download'}>下载</a>}</div><details><summary>资料详情</summary><p>{({school:'学校资料',class:'班级资料',private:'个人资料'} as Record<string,string>)[m.scope]}</p>{m.locator&&<p>阅读位置：{m.locator}</p>}{m.source_license&&<p>来源与许可：{m.source_license}</p>}</details></div>)}</section>)}</div></div>{!!course?.imported_materials?.length&&<details><summary>乐学原始课件与文档（{course.imported_materials.length}份）</summary><p>校级课件供学生和教师查看及下载。已匹配的课件也会显示在对应知识点下。</p>{course.imported_materials.map((m:any)=><div className="material-actions material-entry" key={m.resource_id}><FileType filename={m.filename} kind={m.kind}/><b>{m.title}</b>{m.parse_status!=='ready'&&<small>仅供下载</small>}<button onClick={()=>{void api('/resources/'+m.resource_id).then(setPreview).catch(e=>setError(e.message))}}>查看文件</button><a href={'/api/v1/resources/'+m.resource_id+'/download'}>下载原文件</a></div>)}</details>}{preview&&<section ref={previewRef} className="card" aria-label="课程资料预览"><h3>{preview.title}</h3><button onClick={()=>setPreview(null)}>关闭预览</button><ResourcePreview key={preview.current_version} resource={preview}/><a href={'/api/v1/resources/'+preview.id+'/download'}>下载原文件</a></section>}{target&&<MaterialImport role={role} key={target.id} courseId={courseId} skill={target} onDone={()=>void (async()=>{await load();await onCourseChanged?.()})().catch(e=>setError(e.message))} onClose={()=>setTarget(null)}/>}</section>
}
function MaterialImport({courseId,skill,onDone,onClose,role}:{role:string;courseId:string;skill:any;onDone:()=>void;onClose:()=>void}){
 const [q,setQ]=useState(''),[kind,setKind]=useState(''),[tag,setTag]=useState(''),[page,setPage]=useState(1),[items,setItems]=useState<any[]>([]),[jobs,setJobs]=useState<any[]>([]),[error,setError]=useState(''),[busy,setBusy]=useState(false),[locator,setLocator]=useState('');
 const [classes,setClasses]=useState<any[]>([]);
 useEffect(()=>{if(role==='teacher')api('/classes').then(setClasses).catch(e=>setError(e.message))},[role]);
 async function search(p=page){try{setItems(await api('/resources?scope='+(role==='student'?'private':role==='teacher'?'class':'school')+'&parse_status=ready&page='+p+'&q='+encodeURIComponent(q)+'&kind='+encodeURIComponent(kind)+'&tag='+encodeURIComponent(tag)));setPage(p);setError('')}catch(e){setError((e as Error).message)}}
 async function link(id:string,version?:string){await api('/learning/courses/'+courseId+'/materials','POST',{skill_id:skill.id,resource_id:id,resource_version_id:version,locator});onDone()}
 async function action(fn:()=>Promise<void>){setBusy(true);setError('');try{await fn()}catch(e){setError((e as Error).message)}finally{setBusy(false)}}
 async function refresh(){const results=await Promise.all(jobs.map(async j=>{if(!j.id)return j;try{return {...j,...await api('/resources/'+j.id)}}catch(e){return {...j,error:(e as Error).message}}}));setJobs(results)}
 return <section className="card" aria-label="知识点资料导入"><h3>导入资料：{skill.name}</h3><button onClick={onClose}>关闭导入</button>{error&&<p role="alert">{error}</p>}<label>关联位置<input value={locator} onChange={e=>setLocator(e.target.value)} placeholder="第3页／矩阵乘法一节" maxLength={1000}/></label><form onSubmit={e=>{e.preventDefault();const f=new FormData(e.currentTarget);void action(async()=>{const result=await api<any[]>('/resources','POST',f);setJobs(old=>[...old,...result.map((r,i)=>{const retryForm=new FormData();for(const [k,v] of f.entries())if(k!=='files')retryForm.append(k,v);const file=f.getAll('files')[i];if(file)retryForm.append('files',file);return {...r,retryForm}})]);})}}><h4>{role==='admin'?'上传全校资料':role==='teacher'?'上传班级资料':'上传个人资料'}</h4><p>{role==='admin'?'发布后全校账号可查看。':role==='teacher'?'发布后仅所选班级成员可查看。':'仅本人可查看。'}</p>{role==='teacher'&&<label>所属班级<select name="class_id" required><option value="">请选择班级</option>{classes.map(c=><option key={c.id} value={c.id}>{c.name}</option>)}</select></label>}<input aria-label="选择多个资料文件" name="files" type="file" multiple required/><label>共用简介<input name="description" required/></label><label>标签<input name="tags" defaultValue={skill.name} required/></label><label>来源和使用许可<input name="source_license" required/></label><p>每批最多10份；上传后刷新状态，正文就绪后逐份发布并关联。</p><button disabled={busy}>上传所选文件</button></form>{jobs.some(j=>j.id)&&<button disabled={busy} onClick={()=>void action(refresh)}>刷新解析与索引状态</button>}{jobs.map((j,i)=><div key={i}><p>{j.deduplicated?'已复用已有文件 · ':''}{j.filename} · {j.error||'已保存'} · 正文：{j.parse_status||'请刷新'} · 索引：{j.index_status||'请刷新'} · {j.linked?'已关联':''}</p>{!j.id&&j.retryForm&&<button disabled={busy} onClick={()=>void action(async()=>{const result=await api<any[]>('/resources','POST',j.retryForm);setJobs(old=>old.map((x,n)=>n===i?{...result[0],retryForm:j.retryForm}:x))})}>重试本份上传</button>}{j.id&&j.parse_status==='failed'&&<button disabled={busy} onClick={()=>void action(async()=>{await api('/resources/'+j.id+'/retry-parse','POST');await refresh()})}>重试本份解析</button>}{j.id&&<button disabled={busy||j.linked||j.parse_status!=='ready'} onClick={()=>void action(async()=>{if(role!=='student'&&j.status!=='published')await api('/resources/'+j.id+'/publish','POST');await link(j.id);setJobs(old=>old.map((x,n)=>n===i?{...x,linked:true}:x))})}>{role==='student'?'保存个人资料关联':'发布并关联'}</button>}</div>)}<h4>关联已有资料</h4><label>标题<input value={q} onChange={e=>setQ(e.target.value)}/></label><label>类型<input value={kind} onChange={e=>setKind(e.target.value)}/></label><label>标签<input value={tag} onChange={e=>setTag(e.target.value)}/></label><button disabled={busy} onClick={()=>void action(()=>search(1))}>搜索资料库</button>{items.map(r=><p key={r.id}>{r.title} · {r.kind} · 正文{r.parse_status}／索引{r.index_status}<button disabled={busy} onClick={()=>void action(()=>link(r.id,r.current_version))}>关联当前版本</button></p>)}<button disabled={busy||page<=1} onClick={()=>void action(()=>search(page-1))}>上一页</button><span>第{page}页</span><button disabled={busy||items.length<50} onClick={()=>void action(()=>search(page+1))}>下一页</button></section>
}
