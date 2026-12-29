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
const intro={dashscope:'日常教学、课程答疑与出题',ollama:'离线体验基础问答，复杂推理请核对',deepseek:'编程练习与逻辑推理',openai:'适合已有 OpenAI 服务的学校'};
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
  const [key,secret]=useState(''),[confirm,agree]=useState(false),[replace,change]=useState(false),[timeout,seconds]=useState(60);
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
  const [id,selectId]=useState(''),[sample,setSample]=useState<any>();
  const candidates:any[]=d?.candidates||[];
  const candidate=candidates.find(c=>c.id===id) || (wizard
    ? candidates.find(c=>c.provider===p&&c.model===model)
    : candidates.find(c=>c.current));
  const offline=candidate?.provider==='ollama';
  const stats=(r:any)=>r?.usage?<small>用时 {(r.total_ms/1000).toFixed(2)} 秒 · {r.usage.requests} 次请求 · {r.usage.complete?r.usage.tokens+' Token':'用量不完整'}</small>:null;
  async function preview(scene:string,label:string){
    if(!offline&&!window.confirm('使用虚构示例进行一次云端试用，可能计费。继续吗？'))return;
    setSample(null);
    await act(async()=>{
      const r=await api(base+'/quick/preview','POST',{id:candidate.id,scene,confirmed:!offline});
      setSample({...r,label,id:candidate.id})
    })
  }
  async function act(fn:()=>Promise<void>){
    wait(true);fail('');tell('');
    try{await fn();await load();refresh()}catch(e){fail(friendly((e as Error).message));await load().catch(()=>{})}finally{window.dispatchEvent(new Event('zhixing-quick-updated'));wait(false)}
  }
  function select(x:Provider){
    pick(x);choose(services[x][1]);secret('');reveal(false);agree(false);change(false);setSample(null);selectId("");show(null);fail('');tell('');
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
    <div className="qrow"><h2>{active?'当前 AI 服务':'选择 AI 服务'}</h2>
      {active&&<button disabled={busy} onClick={()=>{open(!wizard);selectId('');secret('');change(false);agree(false);show(null);setSample(null)}}>{wizard?'收起向导':'更换服务'}</button>}</div>
    {!active&&<p>选择服务　›　测试与试用　›　复核后启用</p>}
    {busy&&<p role="status">正在处理，请稍候。首次启动本地服务需等待模型就绪。</p>}
    {error&&<p role="alert">{error}</p>}
    {msg&&<p role="status">{msg}</p>}
    {!d&&!error&&<p>正在读取本机设置…</p>}
    {d&&<>
      {active&&<p>{services[active.provider as Provider][0]} · {active.model} · {available?'已启用，实际连接请测试':'当前配置需要检查'} · {d.keys[active.provider]||'无需密钥'}</p>}
      {active&&<p>答疑 · 辅助出题 · 学习规划<br/>{available?'主模型已配置，各功能还需符合课程和资料授权条件。':'主模型尚未就绪。'}</p>}
      {active&&<button disabled={busy} onClick={()=>void act(async()=>{
        if(!active.standard)throw Error('自定义配置请在高级配置中执行真实能力试验。');
        if(active.provider!=='ollama'&&!window.confirm('将使用默认服务地址发起一次计费测试。继续吗？'))return;
        const r=await api(base+'/probe','POST',{provider:active.provider,model:active.model});
        tell(r.exercise_ok?'连接与出题正常':'连接成功，出题未通过');
      })}>测试连接</button>}
      {active&&<button disabled={busy} onClick={()=>{if(window.confirm('停用当前主模型？依赖它的教学功能将受影响。'))void act(async()=>{
        await api(base+'/quick/'+active.id+'/disable','POST',{});select(active.provider);open(true);tell('主模型已停用，已保留配置。')
      })}}>停用主模型</button>}
      {wizard&&<fieldset disabled={busy}>
        <div className="qgrid">{(['dashscope','ollama','deepseek','openai'] as Provider[]).map(x=>
          <button key={x} aria-pressed={p===x} onClick={()=>select(x)}>{services[x][0]}{x==='dashscope'?' · 推荐':''}
          <span>{intro[x]}</span>
          <small>{x==='ollama'?'离线 · 无接口费用':'联网 · 按量计费'}</small>
          <strong>{x==='ollama'?(d.models?.includes(services[x][1])?'模型已就绪':d.installed?'已安装 · 待检测':'未检测到内置模型'):
            d.keys[x]==='未设置'?'待配置密钥':'已有密钥 · '+d.keys[x]}</strong></button>)}</div>
        <h3>配置{name}</h3>
        {local?<p>本机服务{d.models?'已连接':'未连接，测试时自动启动'}。首次加载请稍候。模型可能答错，请核对教学内容。</p>:
          d.keys[p]!=='未设置'&&<div className="qrow"><p>密钥来源 · {d.keys[p]}，默认复用。更换后同一服务商的配置共用新密钥。</p>
          <button onClick={()=>{change(!replace);secret('');agree(false);reveal(false)}}>{replace?'取消更换':'更换密钥'}</button></div>}
        {!local&&(replace||d.keys[p]==='未设置')&&<>
          <label>API Key（服务密钥）<input value={key} type={visible?'text':'password'} autoComplete="off" spellCheck={false}
            onChange={e=>secret(e.target.value)} placeholder={d.keys[p]==='未设置'?'粘贴专用密钥':'留空使用已有密钥'}/></label>
          <div className="qrow"><a target="_blank" rel="noreferrer" href={url}>前往官方申请 ↗</a>
            <button onClick={()=>reveal(!visible)}>{visible?'隐藏':'显示'}输入</button></div>
          <details><summary>如何申请密钥？</summary><ol><li>打开官方页面，登录并开通 API 服务。</li><li>{hint}</li>
          <li>创建知行专用密钥，设置供应商预算，复制后粘贴到上方。</li><li>测试通过后使用当前 Windows 账号加密保存。不要发给他人。</li></ol></details>
        </>}
        <details><summary>高级设置</summary>
          <label>模型名称<input value={model} onChange={e=>{choose(e.target.value);selectId("");setSample(null);show(null)}} placeholder={recommended}/></label>
          <label>回答超时秒数（3–60）<input type="number" min={3} max={60} value={timeout} onChange={e=>seconds(+e.target.value)}/></label>
        </details>
        <p>先检查回答与出题。已通过正式复核的配置会自动启用并替换主模型，其余仅供管理员试用。</p>
        {!local&&<label><input type="checkbox" checked={confirm} onChange={e=>agree(e.target.checked)}/>我同意本次云端测试可能计费（通常 1–2 次，格式重试时最多 4 次）。</label>}
        <div className="qrow"><button className="primary" disabled={(!local&&(!confirm||(!key.trim()&&(replace||d.keys[p]==='未设置'))))||!model.trim()||result?.state==='evaluating'}
          onClick={()=>void act(async()=>{
            show(null);setSample(null);reveal(false);secret('');agree(false);
            const r=await api(base+'/quick','POST',{provider:p,model:model.trim(),key:key.trim(),timeout_seconds:timeout,confirmed:confirm,replace_key:replace,full:false});
            show(r);selectId(r.id);change(false);
            if(r.state==='active')open(false);
            tell(r.state==='active'?'检查通过，服务已启用。':'基础测试通过。管理员可试用，尚未向师生开放。');
          })}>{busy?'请稍候…':local?'启动并测试本地 AI':'保存并测试'}</button>
          <button onClick={()=>{secret('');skip()}}>稍后配置</button></div>
      </fieldset>}
      {result&&stats(result)}
      {!!candidates.length&&<div className="trialBox">
        <h3>管理员试用</h3>
        <label>试用服务　<select disabled={busy} value={candidate?.id||''} onChange={e=>{selectId(e.target.value);setSample(null);show(null);tell('');fail('')}}>
          <option value="" disabled>选择已测试的服务</option>
          {candidates.map(c=><option value={c.id} key={c.id}>{services[c.provider as Provider][0]} · {c.model} · {c.current?'当前主模型':c.reviewed?'已复核':'仅试用'}</option>)}
        </select></label>
        {candidate&&<>
          <p>使用固定示例，不写入学生记录。{offline?'仅在本机运行。':'每次试用最多发送一个云端请求。'}</p>
          <div className="qrow">{['队列答疑','生成练习','学习规划'].map((label,i)=>
            <button key={label} disabled={busy} onClick={()=>void preview(['answer','quiz','plan'][i],label)}>{label}</button>)}</div>
          {sample?.id===candidate.id&&<article>
            <strong>{sample.label} · {sample.matched?'参考值一致，仍需核对讲解':'与参考值不符或缺少讲解，请勿直接用于教学'}</strong>
            <p>示例　{sample.prompt}</p><p>{sample.text}</p><p>模型答案　{sample.answer||'未提供'}　参考答案　{sample.expected}</p>{stats(sample)}
          </article>}
          <details key={candidate.id}><summary>教学检查与正式启用 · {candidate.reviewed?'已复核':'待检查或复核'}</summary>
            {candidate.reviewed&&!candidate.current&&<button disabled={busy} onClick={()=>void act(async()=>{
              await api('/admin/model-configs/'+candidate.id+'/activate','POST',{});tell('已启用');open(false)
            })}>确认启用</button>}
            <ModelQuality configId={candidate.id} local={offline} onChanged={()=>{void load();refresh()}} onApproved={async()=>{
              if(window.confirm('已完成复核，现在启用该模型并替换当前服务吗？')){
                await api('/admin/model-configs/'+candidate.id+'/activate','POST',{});
                tell('已复核并启用。');show(null);open(false);await load();refresh()
              }
            }}/>
          </details>
        </>}
      </div>}
      <h3>今日云端用量</h3>
      <div className="qgrid"><span>已请求 <b>{count} 次</b></span><span>全校剩余 <b>{cap?Math.max(0,cap-count)+' 次':'未设上限'}</b></span>
      <span>已记录 Token <b>{usage.reduce((n:number,u:any)=>n+(u.tokens||0),0)}</b></span><span>估算费用 <b>{cost?'¥ '+cost:'以服务商账单为准'}</b></span></div>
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
