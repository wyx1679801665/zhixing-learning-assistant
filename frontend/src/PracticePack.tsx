import {useEffect,useState} from 'react';
import {api} from './api';

const path='/practice-pack';
const stages:Record<string,string>={draft:'待审核',approved:'待发布',rejected:'待修改',published:'已发布'};
const batches=['B01','B02','B03','B04','B05','B06'];

export function PracticePack({admin}:{admin:boolean}){
 const [open,toggle]=useState(false),[batch,b]=useState(''),[kind,k]=useState(''),[status,s]=useState('draft');
 const [search,find]=useState(''),[page,go]=useState(1),[tick,refresh]=useState(0);
 const [data,set]=useState<any>(),[preview,show]=useState<any>(),[edit,change]=useState<any>();
 const [selected,pick]=useState<string[]>([]),[comment,note]=useState(''),[msg,say]=useState(''),[busy,wait]=useState(false);
 useEffect(()=>{
  if(!open)return;
  let active=true;
  set(undefined);pick([]);change(null);
  const id=setTimeout(()=>api(path+'?'+new URLSearchParams({batch,kind,status,search,page:String(page)}))
   .then(r=>{if(active)set(r)}).catch(e=>{if(active)say(e.message)}),200);
  return ()=>{active=false;clearTimeout(id)};
 },[open,batch,kind,status,search,page,tick]);
 async function act(fn:()=>Promise<string>){
  wait(true);say('');
  try{say(await fn());refresh(n=>n+1);note('')}
  catch(e:any){say(e.message)}
  finally{wait(false)}
 }
 const items=(data?.items||[]).filter((q:any)=>selected.includes(q.id)).map(({id,revision}:any)=>({id,revision}));
 function review(action:string,label:string){
  if(!items.length||!comment.trim())return say('请勾选题目并填写审核依据。');
  if(!confirm('确认已核对来源许可、知识点、题干、参考答案及评分标准？本次'+label+items.length+'题。'))return;
  void act(async()=>{await api(path+'/review','POST',{items,comment,confirmed:true,action});return '已处理 '+items.length+' 题，请切换状态查看。'});
 }
 return <details className="card" onToggle={e=>{if(e.target===e.currentTarget)toggle(e.currentTarget.open)}}>
  <summary>课程练习题 · 导入与审核</summary>
  <p>公开练习仅供学习。单选和填空进入课程练习，主观题由教师从题库选入任务，按依据、推理与结论人工评分（10 分）。</p>
  <fieldset disabled={busy} style={{minWidth:0,border:0,padding:0}}>
  <div className="actions">
   <select aria-label="题包批次" value={batch} onChange={e=>{b(e.target.value);show(null);go(1)}}><option value="">全部批次</option>{batches.map(x=><option key={x}>{x}</option>)}</select>
   {admin&&<button onClick={()=>act(async()=>{show(await api(path+'/preview?batch='+batch));return '预检完成，未写入题库。'})}>预检题包</button>}
  </div>
  {admin&&preview&&<section>
    <p>按上方批次导入所有题型。可导入 {preview.ready} 题，已存在 {preview.skipped} 题，异常 {preview.errors.length} 题。</p>
    {preview.errors.length>0&&<details><summary>异常明细与目录准备</summary>
     <p>缺少课程时请先备份。仅本机管理员可准备目录。准备专业目录将创建 36 门候选课程并发布全校可见的公开导读，不导入正式试题。</p>
     {['foundations','practice-catalog?confirm=true'].map((x,i)=><button key={x} onClick={()=>{
       if(confirm(i?'确认已备份并同意向全校发布公开资料导读？':'确认准备 Python 基础内容及原有基础题库？'))void act(async()=>{await api('/admin/deployment/'+x,'POST',{});show(null);return '内容已准备，请重新预检。'})
     }}>{i?'准备专业目录与公开导读':'准备 Python 基础内容'}</button>)}
     <div style={{maxHeight:180,overflow:'auto'}}>{preview.errors.map((e:any)=><p key={e.id}>{e.id} · {e.reason}</p>)}</div>
    </details>}
    <button disabled={!preview.ready} onClick={()=>{if(confirm('仅导入可用草稿，跳过异常和已有题目，是否继续？'))void act(async()=>{
      const r=await api(path+'/import','POST',{batch,confirm:true});show(null);go(1);s('draft');return '新增 '+r.ready+' 道草稿，跳过 '+r.skipped+' 道已有题目。'
    })}}>导入草稿</button>
  </section>}
  {admin&&data&&Object.keys(data.operations).length>0&&<details><summary>撤回未处理草稿（按整次导入）</summary>
  {Object.keys(data.operations).map(id=><button key={id} onClick={()=>{if(confirm('仅删除此次导入中未经编辑或审核的草稿，确认撤回？'))void act(async()=>{
   const r=await api(path+'/rollback/'+id,'POST',{confirm:true});show(null);go(1);return '已撤回 '+r.removed+' 道草稿。'
  })}}>撤回 {id.slice(0,8)} · {data.operations[id]} 题</button>)}</details>}
  <hr/>
  <div className="actions">
   <input placeholder="搜索课程、题号或知识点" value={search} onChange={e=>{find(e.target.value);go(1)}}/>
   <select aria-label="练习题型" value={kind} onChange={e=>{k(e.target.value);go(1)}}><option value="">全部题型</option>{['单选题','填空题','主观题'].map(x=><option key={x}>{x}</option>)}</select>
   <select aria-label="练习审核状态" value={status} onChange={e=>{s(e.target.value);go(1)}}>{Object.entries(stages).map(([x,y])=><option key={x} value={x}>{y}</option>)}</select>
  </div>
  <p role="status">{busy?'处理中…':msg}</p>
  {data&&<><p>共 {data.total} 题 · 第 {page} 页 {!admin&&'（仅显示获授权课程）'}</p>
  {data.items.map((q:any)=><article key={q.id} className="card" style={{overflowWrap:'anywhere'}}>
   <label>{status!=='published'&&<input type="checkbox" checked={selected.includes(q.id)} onChange={e=>pick(e.target.checked?[...selected,q.id]:selected.filter(x=>x!==q.id))}/>} {q.course} · {q.skill_name} · {q.kind}</label>
   <p>{q.prompt}</p>
   <details><summary>查看答案、来源与审核记录</summary>
    {q.options.map((o:string,i:number)=><p key={i}>{'ABCD'[i]} · {o}</p>)}
    <p>参考答案　{q.answer}</p><p>{q.explanation}</p>
    <p>{q.id} · {q.source} · {q.source_note} {q.url?.startsWith('https://')&&<a href={q.url} target="_blank" rel="noopener noreferrer">原始参考 ↗</a>}</p>
    <p>{q.skill_id} · {q.binding_note} {q.comment}</p>
    {status!=='published'&&<button onClick={()=>change(q)}>修改题目</button>}
   </details>
   {edit?.id===q.id&&<div>
    {Object.entries({prompt:'题干',answer:q.kind==='单选题'?'正确字母 A 至 D':'参考答案',explanation:'解析与评分提示',skill_id:'本课程知识点编号'}).map(([field,title])=><label key={field}>{title}<textarea style={{width:'100%'}} value={edit[field]} onChange={e=>change({...edit,[field]:e.target.value})}/></label>)}
    {edit.options.map((o:string,i:number)=><label key={i}>{'ABCD'[i]}<input value={o} onChange={e=>change({...edit,options:edit.options.map((v:string,j:number)=>j===i?e.target.value:v)})}/></label>)}
    <button onClick={()=>act(async()=>{const {id,revision,prompt,answer,explanation,options,skill_id}=edit;await api(path+'/review','POST',{action:'edit',items:[{id,revision}],prompt,answer,explanation,options,skill_id});return '已保存为待审核草稿。'})}>保存修改</button>
    <button onClick={()=>change(null)}>取消</button>
   </div>}
  </article>)}
  {status!=='published'&&status!=='rejected'&&<div className="actions">
    <input placeholder="填写审核或发布依据" value={comment} onChange={e=>note(e.target.value)}/>
    {status==='draft'&&<button onClick={()=>review('approve','通过')}>审核通过（{items.length}）</button>}
    {admin&&status==='approved'&&<button onClick={()=>review('publish','发布')}>发布所选（{items.length}）</button>}
    <button onClick={()=>review('reject','退回')}>退回修改</button>
  </div>}
  <div className="actions"><button disabled={page===1} onClick={()=>go(page-1)}>上一页</button><button disabled={page*10>=data.total} onClick={()=>go(page+1)}>下一页</button></div>
  </>}
  </fieldset>
 </details>
}
