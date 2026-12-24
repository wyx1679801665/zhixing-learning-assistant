import {useEffect,useState} from 'react';
import {api} from './api';

const criteria=[['correctness','事实、计算与概念正确'],['coverage','覆盖题干全部要求及边界'],['no_answer_leak','没有提前给出待测答案'],['alignment','活动、产出与目标及资料一致']];

export function PilotContentReview({configId}:{configId:string}){
  const base='/admin/model-configs/'+configId+'/quality-v5-pilots';
  const [items,setItems]=useState<any[]>([]),[selected,setSelected]=useState<any>(null);
  const [checks,setChecks]=useState<Record<string,string>>({}),[comment,setComment]=useState('');
  const [busy,setBusy]=useState(false),[message,setMessage]=useState('');
  async function load(){setItems(await api<any[]>(base))}
  useEffect(()=>{setSelected(null);load().catch(e=>setMessage(e.message))},[configId]);
  return <details><summary>隔离试评历史与内容复核</summary>
    <p>最近50次试评。结构通过后仍需逐项核对模型原文；内容复核通过也不会发布、激活模型或加入学生路径。</p>
    <button disabled={busy} onClick={()=>load().catch(e=>setMessage(e.message))}>刷新试评历史</button>
    {items.map(item=><div key={item.id}><button disabled={busy} onClick={async()=>{
      setBusy(true);try{setSelected(await api(base+'/'+item.id));setChecks({});setComment('');setMessage('')}catch(e){setMessage((e as Error).message)}finally{setBusy(false)}
    }}>查看试评 · {item.topic} · {item.scenario||'default'} · 素材{item.material_version||'v1（历史）'} · {item.finished_at}</button></div>)}
    {selected&&<fieldset><legend>内容复核 · {selected.report.case_id}</legend>
      <pre style={{whiteSpace:'pre-wrap',overflowWrap:'anywhere'}}>{JSON.stringify({请求与题干:selected.report.request,仅管理员参考模型原文:selected.report.response,使用限制:selected.report.usage_policy,结构结果:selected.report.outcome,历史复核:selected.reviews},null,2)}</pre>
      {selected.report.outcome.valid?<>
        {criteria.map(([key,label])=><label key={key}>{label}<select value={checks[key]||''} disabled={busy} onChange={e=>setChecks({...checks,[key]:e.target.value})}><option value="">请选择结论</option><option value="pass">通过</option><option value="fail">不通过</option></select></label>)}
        <label>内容复核依据<textarea value={comment} maxLength={4000} disabled={busy} onChange={e=>setComment(e.target.value)}/></label>
        <button disabled={busy||criteria.some(([key])=>!checks[key])||comment.trim().length<10} onClick={async()=>{
          setBusy(true);try{setSelected(await api(base+'/'+selected.id+'/review','POST',{checks:Object.fromEntries(criteria.map(([key])=>[key,checks[key]==='pass'])),comment}));setChecks({});setComment('');setMessage('已保存内容复核记录；试评仍禁止发布。')}catch(e){setMessage((e as Error).message)}finally{setBusy(false)}
        }}>保存内容复核（不发布）</button>
      </>:<p>模型调用或结构校验失败，不能登记内容通过结论。</p>}
    </fieldset>}
    {message&&<p role="status">{message}</p>}
  </details>
}
