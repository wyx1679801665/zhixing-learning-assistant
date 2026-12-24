import {useEffect,useRef,useState} from 'react';
import {api,ApiError} from './api';
type Level='course'|'skill'|'chapter';
type Node={id:string;name:string};
type Edge={before_id:string;after_id:string;before_name:string;after_name:string;kind:string;reason:string};
type Draft={level:Level;operation:'add'|'update'|'disable';before_id:string;after_id:string;kind:string;reason:string};
const levels:Record<Level,string>={course:'课程',skill:'知识点',chapter:'章节'};
const kinds:Record<string,string>={required:'必需先修',recommended:'建议先修'};
export function GraphManager(){
 const [courses,setCourses]=useState<Node[]>([]),[courseId,setCourseId]=useState(''),[level,setLevel]=useState<Level>('course');
 const [data,setData]=useState<any>(null),[target,setTarget]=useState(''),[draft,setDraft]=useState<Draft|null>(null),[preview,setPreview]=useState<any>(null);
 const [busy,setBusy]=useState(false),[error,setError]=useState(''),[message,setMessage]=useState(''),[revision,setRevision]=useState(0);const lock=useRef(false);
 useEffect(()=>{let active=true;api('/curriculum/catalog').then(r=>{if(active){setCourses(r.courses);setCourseId(r.courses[0]?.id||'')}}).catch(e=>{if(active)setError(e.message)});return()=>{active=false}},[]);
 useEffect(()=>{if(!courseId)return;let active=true;setData(null);setError('');
  api('/admin/curriculum/prerequisite-maintenance?'+new URLSearchParams({level,course_id:courseId})).then(r=>{if(active)setData(r)}).catch(e=>{if(active)setError(e instanceof ApiError&&e.status===404?'先修维护接口尚未加载或课程不存在，请重启服务或刷新后核对。':e.message)});
  return()=>{active=false};
 },[courseId,level,revision]);
 const nodes:Node[]=data?.nodes||[];const edges:Edge[]=(data?.edges||[]).filter((e:Edge)=>!target||e.after_id===target);
 function resetEditor(){setDraft(null);setPreview(null);setTarget('');setError('');setMessage('')}
 function edit(edge?:Edge,disable=false){setPreview(null);setError('');setMessage('');setDraft({level,operation:edge?(disable?'disable':'update'):'add',before_id:edge?.before_id||'',after_id:edge?.after_id||(level==='course'?courseId:target||nodes[0]?.id||''),kind:edge?.kind||'recommended',reason:disable?'':edge?.reason||''})}
 function patch(value:Partial<Draft>){if(draft){setDraft({...draft,...value});setPreview(null)}}
 async function perform(fn:()=>Promise<void>){if(lock.current)return;lock.current=true;setBusy(true);setError('');setMessage('');try{await fn()}catch(e){setError((e as Error).message)}finally{lock.current=false;setBusy(false)}}
 return <section className="card graph-manager"><h2>知识图谱与先修关系</h2>
  <p className="footnote">必需先修用于基础范围和顺序检查，建议先修用于学习提示。未登记关系不代表无需基础；修改关系不会自动改写已有学习路径。</p>
  <nav className="graph-navigation" aria-label="知识图谱工作区">{(Object.keys(levels) as Level[]).map(key=><button type="button" key={key} disabled={busy} aria-pressed={level===key} onClick={()=>{setLevel(key);resetEditor()}}>{levels[key]}先修</button>)}</nav>
  {error&&<p role="alert">{error}</p>}{message&&<p role="status">{message}</p>}
  <div className="course-graph-controls"><label>所属课程<select disabled={busy} value={courseId} onChange={e=>{setCourseId(e.target.value);resetEditor()}}>{courses.map(c=><option key={c.id} value={c.id}>{c.name}</option>)}</select></label>
   {level!=='course'&&<label>目标{levels[level]}筛选<select disabled={busy} value={target} onChange={e=>setTarget(e.target.value)}><option value="">全部目标</option>{nodes.map(n=><option key={n.id} value={n.id}>{n.name}</option>)}</select></label>}
   <button type="button" disabled={busy||!data||nodes.length<2} onClick={()=>edit()}>新增先修关系</button><button type="button" disabled={busy} onClick={()=>{setDraft(null);setPreview(null);setRevision(v=>v+1)}}>刷新关系</button>
  </div>
  {!data&&!error&&<p role="status">正在读取先修关系…</p>}
  {data&&<><p>当前课程已登记 {data.edges.length} 条{levels[level]}先修关系。</p>{!edges.length&&<p className="muted">当前范围暂无已登记关系，基础要求仍待核对。</p>}
   <ul className="graph-relation-grid">{edges.map(edge=><li className={'graph-relation-card relation-'+edge.kind} key={edge.before_id+'|'+edge.after_id}><small>{kinds[edge.kind]}</small><strong>{edge.before_name} → {edge.after_name}</strong><p>{edge.reason}</p><div className="actions"><button type="button" disabled={busy} onClick={()=>edit(edge)}>修改关系</button><button type="button" disabled={busy} onClick={()=>edit(edge,true)}>停用关系</button></div></li>)}</ul>
  </>}
  {draft&&<section className="prerequisite-editor"><h3>{draft.operation==='add'?'新增':draft.operation==='disable'?'停用':'修改'}{levels[level]}先修</h3><form onSubmit={e=>{e.preventDefault();void perform(async()=>setPreview(await api('/admin/curriculum/prerequisites/preview','POST',draft)))}}><fieldset disabled={busy}>
   <label>先修{levels[level]}<select required value={draft.before_id} disabled={draft.operation!=='add'} onChange={e=>patch({before_id:e.target.value})}><option value="">请选择</option>{nodes.filter(n=>n.id!==draft.after_id).map(n=><option value={n.id} key={n.id}>{n.name}</option>)}</select></label>
   <label>目标{levels[level]}<select required value={draft.after_id} disabled={draft.operation!=='add'||level==='course'} onChange={e=>patch({after_id:e.target.value,before_id:e.target.value===draft.before_id?'':draft.before_id})}>{nodes.map(n=><option key={n.id} value={n.id}>{n.name}</option>)}</select></label>
   <label>关系类型<select value={draft.kind} disabled={draft.operation==='disable'} onChange={e=>patch({kind:e.target.value})}><option value="recommended">建议先修</option><option value="required">必需先修</option></select></label>
   <label>{draft.operation==='disable'?'停用依据':'教学依据及来源'}<textarea required maxLength={1000} value={draft.reason} onChange={e=>patch({reason:e.target.value})}/></label>
   <p className="footnote">修改不更换关系两端。需要改变方向或目标时，请停用旧关系，再新增正确关系。</p><button disabled={!draft.before_id||!draft.after_id||!draft.reason.trim()}>预览变更与影响</button><button type="button" onClick={()=>{setDraft(null);setPreview(null)}}>取消编辑</button>
  </fieldset></form></section>}
  {preview&&draft&&<section className="prerequisite-preview" aria-label="先修变更预览"><h3>变更预览</h3><p><strong>{preview.before_name} → {preview.after_name}</strong></p>
   <p>变更前：{preview.previous?kinds[preview.previous.kind]+'；'+preview.previous.reason:'尚无此关系'}</p><p>变更后：{preview.proposed?kinds[preview.proposed.kind]+'；'+preview.proposed.reason:'从新版本中停用，历史版本保留'}</p>
   <p>可能涉及 {preview.impact.possible_goal_count} 个学习目标、{preview.impact.active_path_count} 条当前路径、{preview.impact.affected_skill_count} 个知识点。</p>
   {!!preview.impact.unresolved_goal_count&&<p role="alert">另有 {preview.impact.unresolved_goal_count} 个目标尚不能完整匹配课程身份，影响范围需人工核对。</p>}
   <p className="footnote">{preview.impact.note}</p>{preview.warnings.map((warning:string)=><p role="alert" key={warning}>{warning}</p>)}
   <button type="button" disabled={busy} onClick={()=>void perform(async()=>{const result=await api('/admin/curriculum/prerequisites/commit','POST',{...draft,expected_version:preview.base_version,preview_token:preview.preview_token});setDraft(null);setPreview(null);setRevision(v=>v+1);setMessage(result.message)})}>确认并保存新版本</button>
  </section>}
  {!!data?.history.length&&<details><summary>最近关系版本与变更记录</summary>{data.history.map((v:any)=><article className="listrow" key={v.id}><p><strong>{v.active?'当前版本':'历史版本'}</strong> · {new Date(v.created_at).toLocaleString('zh-CN',{hour12:false})}</p>{v.change?<><p>{levels[v.change.level as Level]}：{v.change.before_name} → {v.change.after_name} · {v.change.operation==='disable'?'停用':v.change.operation==='update'?'修改':'新增'}</p><p>变更前：{v.change.previous?kinds[v.change.previous.kind]+'；'+v.change.previous.reason:'尚无此关系'}</p><p>变更后：{v.change.proposed?kinds[v.change.proposed.kind]+'；'+v.change.proposed.reason:'已停用'}</p><p>依据：{v.change.reason}</p></>:<p>{v.basis} · 历史记录未保存逐项差异</p>}<details><summary>技术编号</summary><code>{v.id}</code></details></article>)}</details>}
 </section>;
}
