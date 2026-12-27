import {useState,useEffect} from 'react';
import {api} from './api';
import {ModelQuality} from './ModelQuality';
import './quick-ai.css';

const services={
  dashscope:['通义千问','qwen-plus','https://help.aliyun.com/zh/model-studio/get-api-key','使用阿里云百炼北京地域密钥，确认已开通模型服务。'],
  deepseek:['DeepSeek','deepseek-flash','https://platform.deepseek.com/api_keys','进入开放平台的 API keys 页面，检查账户余额。'],
  openai:['OpenAI','gpt-4.1-mini','https://platform.openai.com/api-keys','选择有 API 计费权限的项目，确认模型访问权限。'],
  ollama:['本地 AI','qwen3:0.6b','','无需密钥。首次启动可能需要等待，教学质量取决于本地模型。']
};
type Provider=keyof typeof services;
const base='/admin/ai';
function friendly(msg:string){
  if(/认证失败/.test(msg))return '请重新复制完整密钥，检查账号权限和地域。';
  if(/配额不足/.test(msg))return '服务额度不足，请前往官方平台查看余额。';
  if(/限流/.test(msg))return '请求过于频繁或额度用尽，请稍后重试。';
  if(/连接失败|超时|Failed to fetch/.test(msg))return '暂时无法连接，请检查网络或本地服务后重试。';
  if(/模型ID/.test(msg))return '当前模型不可用，请检查名称或选择其他模型。';
  return msg;
}
export function QuickAI({refresh,skip}:{refresh:()=>void;skip:()=>void}){
  const [d,set]=useState<any>(),[p,pick]=useState<Provider>('dashscope'),[model,choose]=useState('qwen-plus');
  const [key,secret]=useState(''),[confirm,agree]=useState(false),[full,all]=useState(false),[timeout,seconds]=useState(60);
  const [error,fail]=useState(''),[msg,tell]=useState(''),[busy,wait]=useState(false),[result,show]=useState<any>();
  const [limits,limit]=useState({student:20,teacher:50,global:1000});
  const [wizard,open]=useState(false),[visible,reveal]=useState(false);
  const [name,recommended,url,hint]=services[p],local=p==='ollama';
  async function load(reset=false){
    const state=await api(base+'/quick');set(state);
    limit(state.limits);if(reset)open(!state.active)
  }
  useEffect(()=>{
    const sync=()=>{void load().catch(e=>fail(e.message))};
    void load(true).catch(e=>fail(e.message));
    window.addEventListener('zhixing-advanced-updated',sync);
    return ()=>window.removeEventListener('zhixing-advanced-updated',sync);
  },[]);
  useEffect(()=>{
    if(!result?.job||result.state!=='evaluating')return;
    const t=setInterval(async()=>{
      try{
        const j=await api('/admin/model-configs/'+result.id+'/quality-runs/'+result.job);
        tell('教学评估已完成 '+j.completed_cases+' / 60');
        if(!['running','queued'].includes(j.status)){
          show({...result,state:'review'});
          tell(j.status==='completed'?'请查看报告并逐项复核。':'评估中断，请检查模型并重新评价。');
        }
      }catch(e){fail((e as Error).message);clearInterval(t)}
    },2500);
    return ()=>clearInterval(t);
  },[result]);
  async function act(fn:()=>Promise<void>){
    wait(true);fail('');tell('');
    try{await fn();await load();refresh()}catch(e){fail(friendly((e as Error).message))}finally{window.dispatchEvent(new Event('zhixing-quick-updated'));wait(false)}
  }
  function select(x:Provider){
    pick(x);choose(services[x][1]);secret('');reveal(false);agree(false);all(false);show(null);fail('');tell('');
  }
  function safety(changes:object){
    void act(async()=>{
      await api(base+'/quick/safety','PUT',{paused:d.paused,resume:d.resume,fallback:d.fallback,...changes});
      tell('保护设置已更新。')
    })
  }
  const active=d?.active,usage=(d?.usage||[]).filter((x:any)=>x.provider!=='ollama');
  const count=usage.reduce((n:number,x:any)=>n+x.requests,0),cap=d?.limits.global||0;
  const cost=count&&usage.every((x:any)=>x.priced===x.requests)?usage.reduce((n:number,x:any)=>n+x.cost,0).toFixed(4):null;
  const available=active?.allowed&&active.ready&&(active.provider==='ollama'?d.models?.includes(active.model):!d.paused&&d.mode!=='local'&&(!cap||count<cap));
  return <section className="quick card">
    <div className="qrow"><h2>{active?active.model:'选择 AI 服务'}</h2>
      {active&&<button onClick={()=>open(!wizard)}>{wizard?'收起向导':'更换服务'}</button>}</div>
    {error&&<p role="alert">{error}</p>}
    {msg&&<p role="status">{msg}</p>}
    {!d&&!error&&<p>正在读取本机设置…</p>}
    {d&&<>
      {active&&<p>{services[active.provider as Provider][0]} · {available?'已启用，实际连接请测试':'当前配置需要检查'} · {d.keys[active.provider]||'无需密钥'}</p>}
      {active&&<p>答疑 · 辅助出题 · 学习规划<br/>{available?'主模型已配置，各功能还需符合课程和资料授权条件。':'主模型尚未就绪。'}</p>}
      {active&&<button disabled={busy} onClick={()=>void act(async()=>{
        if(!active.standard)throw Error('自定义配置请在高级配置中执行真实能力试验。');
        if(active.provider!=='ollama'&&!window.confirm('将使用默认服务地址发起一次计费测试。继续吗？'))return;
        const r=await api(base+'/probe','POST',{provider:active.provider,model:active.model});
        tell(r.exercise_ok?'连接与出题正常':'连接成功，出题未通过');
      })}>测试连接</button>}
      {wizard&&<fieldset disabled={busy}>
        <div className="qgrid">{(Object.keys(services) as Provider[]).map(x=>
          <button key={x} aria-pressed={p===x} onClick={()=>select(x)}>{services[x][0]}
          <small>{x==='ollama'?'离线 · 无需密钥':x==='dashscope'?'云端 · 推荐':'云端 · 按量计费'}</small></button>)}</div>
        <h3>配置{name}</h3><p>{hint}</p>
        {!local&&<>
          <label>API Key（服务密钥）<input value={key} type={visible?'text':'password'} autoComplete="off" spellCheck={false}
            onChange={e=>secret(e.target.value)} placeholder={d.keys[p]==='未设置'?'粘贴专用密钥':'留空使用已有密钥'}/></label>
          <div className="qrow"><a target="_blank" rel="noreferrer" href={url}>前往官方申请 ↗</a>
            <button onClick={()=>reveal(!visible)}>{visible?'隐藏':'显示'}输入</button></div>
          <details><summary>如何申请密钥？</summary><ol><li>打开官方页面，登录并开通 API 服务。</li><li>{hint}</li>
          <li>创建知行专用密钥，设置供应商预算，复制后粘贴到上方。</li><li>测试通过后使用当前 Windows 账号加密保存。不要发给他人。</li></ol></details>
        </>}
        <details><summary>高级设置 · {model}</summary>
          <label>模型名称<input value={model} onChange={e=>choose(e.target.value)} placeholder={recommended}/></label>
          <label>回答超时秒数（3–60）<input type="number" min={3} max={60} value={timeout} onChange={e=>seconds(+e.target.value)}/></label>
        </details>
        <p>先测试出题与回答。已复核合格的配置将自动启用，新模型需要教学评估和人工复核。</p>
        {!local&&<label><input type="checkbox" checked={confirm} onChange={e=>agree(e.target.checked)}/>我同意连接与回答测试可能产生费用，首次配置默认全校每天 1000 次，学生 20 次，教师 50 次。</label>}
        <label><input type="checkbox" checked={full} onChange={e=>all(e.target.checked)}/>未通过复核时，继续运行 60 个场景的教学评估（每例最多两次修复重试，云端额外计费）</label>
        <div className="qrow"><button className="primary" disabled={(!local&&(!confirm||(!key.trim()&&d.keys[p]==='未设置')))||!model.trim()||result?.state==='evaluating'}
          onClick={()=>void act(async()=>{
            show(null);reveal(false);secret('');
            const r=await api(base+'/quick','POST',{provider:p,model:model.trim(),key:key.trim(),timeout_seconds:timeout,confirmed:confirm,full});
            if(r.job)localStorage.setItem('zhixing-quality-job:'+r.id,r.job);show(r);
            tell(r.state==='active'?'已启用，可在课程中体验答疑。':r.state==='evaluating'?'正在进行教学评估…':'回答和出题测试通过，尚未启用。请先完成教学评估和复核。');
          })}>{busy?'正在检查服务与模型能力…':local?'启动并测试本地 AI':'测试并启用 AI'}</button>
          <button onClick={skip}>稍后配置</button></div>
      </fieldset>}
      {result?.state==='review'&&<ModelQuality configId={result.id} onChanged={refresh} onApproved={async()=>{
        await api('/admin/model-configs/'+result.id+'/activate','POST',{});
        tell('已复核并启用。');show(null);await load();refresh();
      }}/>}
      <h3>今日云端用量</h3>
      <div className="qgrid"><span>已请求 <b>{count} 次</b></span><span>全校剩余 <b>{cap?Math.max(0,cap-count)+' 次':'未设上限'}</b></span>
      <span>估算费用 <b>{cost?'¥ '+cost:'暂无完整计价'}</b></span></div>
      {!!d.near.length&&<p role="alert">部分{d.near.map((x:string)=>x==='teacher'?'教师':'学生').join('、')}已使用至少 80% 的个人额度。</p>}
      {!!cap&&count>=cap*.8&&<p role="alert">{count>=cap?'今日云端额度已用尽':'今日全校用量已达到 80%，请检查额度。'}</p>}
      {d.incident&&<p role="alert">答疑曾触发备用策略，{d.held?'当前保持本地答疑。':'后续请求会再尝试主服务。'}</p>}
      <button onClick={()=>safety({paused:!d.paused})}>{d.paused?'恢复云端请求':'紧急暂停云端请求'}</button>
      <details><summary>每日限额与本地备用</summary>
        <div className="qrow"><button onClick={()=>limit({student:5,teacher:10,global:200})}>节约模式</button>
          <button onClick={()=>limit({student:20,teacher:50,global:1000})}>标准模式</button></div>
        <p>自定义次数，0 表示不限。请同时设置供应商预算。</p>
        <div className="qgrid">{(['student','teacher','global'] as const).map((k,i)=><label key={k}>{['每名学生','每名教师','全校'][i]}
          <input type="number" min={0} value={limits[k]} onChange={e=>limit({...limits,[k]:+e.target.value})}/></label>)}</div>
        <button disabled={busy} onClick={()=>void act(async()=>{await api(base+'/policy','PUT',{mode:d.mode,tutor:d.tutor,limits});tell('限额已保存。')})}>保存限额</button>
        <p>只在 AI 答疑发生云端故障或触发限额时使用通过复核的本机模型。其他业务保留原有模型要求。</p>
        <label>备用模型<select disabled={busy} value={d.fallback} onChange={e=>safety({fallback:e.target.value})}>
          <option value="">不开启</option>{d.backups.map((x:any)=><option key={x.id} value={x.id}>{x.model}</option>)}</select></label>
        <label><input type="checkbox" checked={d.resume} disabled={busy} onChange={e=>safety({resume:e.target.checked})}/>下一次答疑重新尝试云端</label>
        {d.held&&<button onClick={()=>safety({})}>重新尝试主服务</button>}
      </details>
    </>}
  </section>
}
