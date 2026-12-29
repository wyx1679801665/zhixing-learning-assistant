import {SetupGuide} from './SetupGuide'
import {useEffect,useState} from 'react';
import {api} from './api';

const path='/practice-pack';
const stages:Record<string,string>={draft:'待审核',approved:'待发布',rejected:'待修改',published:'已发布'};
const batches=['B01','B02','B03','B04','B05','B06'];

export function PracticePack({admin}:{admin:boolean}){
 const [open,toggle]=useState(false),[batch,b]=useState(''),[kind,k]=useState(''),[status,s]=useState('draft');
 const [search,find]=useState(''),[page,go]=useState(1),[tick,refresh]=useState(0);
 const [data,set]=useState<any>(),[preview,show]=useState<any>(),[edit,change]=useState<any>();
 const [course,locate]=useState('');
 const [progress,report]=useState('');
 const [selected,pick]=useState<Record<string,number>>({}),[comment,note]=useState(''),[msg,say]=useState(''),[busy,wait]=useState(false);
 useEffect(()=>{
  if(!open)return;
  let active=true;
  set(undefined);change(null);
  const id=setTimeout(()=>api(path+'?'+new URLSearchParams({batch,kind,status,search,course,page:String(page)}))
   .then(r=>{if(active)set(r)}).catch(e=>{if(active)say(e.message)}),200);
  return ()=>{active=false;clearTimeout(id)};
 },[open,batch,kind,status,search,course,page,tick]);
 useEffect(()=>{pick({});note('');},[open,batch,kind,status,search,course,tick]);
 async function act(fn:()=>Promise<string>){
  wait(true);say('');
  try{say(await fn());refresh(n=>n+1);note('')}
  catch(e:any){say(e.message)}
  finally{wait(false)}
 }
 const items=Object.entries(selected).map(([id,revision])=>({id,revision}));
 const scope=[batch||'全部批次',course||'全部课程',kind||'全部题型',stages[status],search&&'搜索“'+search+'”'].filter(Boolean).join(' · ');
 async function selectAll(){
  wait(true);say('');
  try{
   const {refs}=await api(path+'?'+new URLSearchParams({batch,kind,status,search,course,selection:'true'}));
   if(!refs || refs.length!==data.total || data.items.some((q:any)=>!refs.some((r:any)=>r.id===q.id&&r.revision===q.revision))){
    refresh(n=>n+1);say('清单已变化或服务版本不匹配，请核对后重新选择。');return;
   }
   pick(Object.fromEntries(refs.map((r:any)=>[r.id,r.revision])));
  }catch(e:any){say(e.message)}finally{wait(false)}
 }
 function review(action:string,label:string){
  if(!items.length||!comment.trim())return say('请勾选题目并填写审核依据。');
  if(!confirm(scope+'\n本次'+label+' '+items.length+' 题，包含已选的其他页。每批最多 20 题，已完成的批次会保留。\n依据：'+comment.trim()+'\n确认已核对来源许可、知识点、题干、参考答案及评分标准？'))return;
  void act(async()=>{
   let done=0;
   try{
    while(done<items.length){
     report('正在'+label+'，已完成 '+done+' / '+items.length+' 题');
     const chunk=items.slice(done,done+20);
     await api(path+'/review','POST',{items:chunk,comment,confirmed:true,action});
     done+=chunk.length;
    }
    go(1);
    return '已'+label+' '+done+' 题。'+(action==='approve'?'请切换到「待发布」核对后再发布。':'');
   }catch(e:any){
    go(1);
    return '已确认完成 '+done+' / '+items.length+' 题，已停止。'+e.message+' 请核对刷新后的列表，再选择剩余题目。';
   }finally{report('')}
  });
 }
 return <details className="card" onToggle={e=>{if(e.target===e.currentTarget)toggle(e.currentTarget.open)}}>
  <summary>课程练习题 · 导入与审核</summary>
  <p>公开练习仅供学习。单选和填空进入课程练习，主观题由教师从题库选入任务，按依据、推理与结论人工评分（10 分）。</p>
  <fieldset disabled={busy} style={{minWidth:0,border:0,padding:0}}>
  <div className="actions">
   <select aria-label="题包批次" value={batch} onChange={e=>{locate('');b(e.target.value);show(null);go(1)}}><option value="">全部批次</option>{batches.map(x=><option key={x}>{x}</option>)}</select>
   {admin&&<button onClick={()=>act(async()=>{show(await api(path+'/preview?batch='+batch));return '预检完成，未写入题库。'})}>预检题包</button>}
  </div>
  {admin&&preview&&<section>
    <p>当前批次 · 可导入 {preview.ready} 题 · 已存在 {preview.skipped} 题 · 等待课程准备 {preview.waiting} 题 · 需修订 {preview.invalid} 题</p>
    {preview.waiting>0&&<><p>部分题目还没有对应课程或知识点。先准备目录，再导入合格草稿。</p>
      <SetupGuide key={batch} entry="questions" batch={batch} after={()=>void act(async()=>{show(await api(path+'/preview?batch='+batch));return '已重新预检，请核对数量。'})}/></>}
    {preview.errors.length>0&&<details><summary>查看待关联与需修订明细</summary>
     <div style={{maxHeight:180,overflow:'auto'}}>{preview.errors.map((e:any)=><p key={e.id}>{e.id} · {e.reason}</p>)}</div>
    </details>}
    <button disabled={!preview.ready} onClick={()=>{if(confirm('仅导入可用草稿，跳过异常和已有题目，是否继续？'))void act(async()=>{
      const r=await api(path+'/import','POST',{batch,confirm:true});show(null);go(1);s('draft');return '新增 '+r.ready+' 道草稿，跳过 '+r.skipped+' 道已有题目。'
    })}}>{preview.waiting?'仅导入已就绪题目':'导入草稿'}</button>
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
  <p role="status">{busy?progress||'处理中…':msg}</p>
  {data&&<><label>按课程定位　<select aria-label="按课程定位" value={course} onChange={e=>{locate(e.target.value);go(1)}}>
  <option value="">全部课程</option>{course&&!data.groups?.[course]&&<option value={course}>{course}（0）</option>}{Object.keys(data.groups||{}).sort().map(x=><option key={x} value={x}>{x}（{data.groups[x]}）</option>)}</select></label><p>共 {data.total} 题 · 第 {page} 页 {!admin&&'（仅显示获授权课程）'}</p>
  {status!=='published'&&status!=='rejected'&&<div style={{background:'#f1f8f5',padding:14,borderRadius:12,marginBottom:12}}>
    <div className="actions">
     <strong>已选 {items.length} / {data.total} 题</strong>
     <button disabled={!data.items.length} onClick={()=>pick({...selected,...Object.fromEntries(data.items.map((q:any)=>[q.id,q.revision]))})}>全选本页</button>
     <button disabled={!data.total} onClick={selectAll}>全选筛选结果（{data.total}）</button>
     <button disabled={!items.length} onClick={()=>pick({})}>清空选择</button>
    </div>
    <p>翻页保留选择，修改筛选条件会清空选择。{status==='draft'?'审核通过后仍需单独发布。':''}</p>
    <div className="actions">
    <input maxLength={500} placeholder="填写审核或发布依据" value={comment} onChange={e=>note(e.target.value)}/>
    {status==='draft'&&<button disabled={!items.length} onClick={()=>review('approve','通过')}>审核通过（{items.length}）</button>}
    {admin&&status==='approved'&&<button disabled={!items.length} onClick={()=>review('publish','发布')}>发布所选（{items.length}）</button>}
    <button disabled={!items.length} onClick={()=>review('reject','退回')}>退回修改</button>
  </div></div>}
  {data.items.map((q:any)=><article key={q.id} className="card" style={{overflowWrap:'anywhere'}}>
   <label>{status!=='published'&&status!=='rejected'&&<input type="checkbox" checked={selected[q.id]!==undefined} onChange={e=>{
    const next={...selected};
    if(e.target.checked)next[q.id]=q.revision;else delete next[q.id];
    pick(next);
   }}/>} {q.course} · {q.skill_name} · {q.kind}</label>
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
  <div className="actions"><button disabled={page===1} onClick={()=>go(page-1)}>上一页</button><button disabled={page*10>=data.total} onClick={()=>go(page+1)}>下一页</button></div>
  </>}
  </fieldset>
 </details>
}
