import {useEffect, useState} from 'react';
import {api} from './api';
import './ai-deployment.css';

const defaults:Record<string,string>={dashscope:'qwen-plus',deepseek:'deepseek-flash',openai:'',ollama:'qwen3:0.6b'};
const labels:Record<string,string>={dashscope:'通义千问',deepseek:'DeepSeek',openai:'OpenAI',ollama:'本机 Ollama'};
type Summary={
  search:string;bundled:boolean;running:boolean;keys:Record<string,string>; models:string[]|null; local:{id:string;model:string}[];
  pull:{state:string;percent:number;model:string}; mode:string;tutor:string;limits:Record<string,number>;
  usage:{provider:string;model:string;requests:number;tokens:number;failures:number;cost:number|null;priced:number}[];
};
const root='/admin/ai';

export function AiDeployment({choose}:{choose:(p:string,m:string)=>void}){
  const [data,setData]=useState<Summary>();
  const [provider,setProvider]=useState('dashscope');
  const [model,setModel]=useState(defaults.dashscope);
  const [message,tell]=useState('');
  const [busy,setBusy]=useState(false);
  const local=provider==='ollama';
  async function load(){
    try {setData(await api<Summary>(root));}
    catch(e){tell((e as Error).message);}
  }
  useEffect(()=>{
    const sync=()=>{void load()};
    sync();
    window.addEventListener('zhixing-quick-updated',sync);
    return ()=>window.removeEventListener('zhixing-quick-updated',sync);
  },[]);
  useEffect(()=>{
    if(data?.pull.state!=='running')return;
    const timer=setInterval(load,3000);
    return ()=>clearInterval(timer);
  },[data?.pull.state]);
  async function run(fn:()=>Promise<string>){
    setBusy(true);tell('');
    try {tell(await fn());}
    catch(e){tell((e as Error).message);}
    finally {window.dispatchEvent(new Event('zhixing-advanced-updated'));await load();setBusy(false);}
  }
  return <section className="card ai-deploy">
    <div className="row"><h2>AI 服务管理</h2><button disabled={busy} onClick={load}>刷新状态</button></div>
    {!data && <p role="status">{message||'正在检查本机服务…'}</p>}
    {data && <fieldset disabled={busy}>
      <div className="ai-summary">
        {Object.entries(labels).map(([id,label])=><button key={id} aria-pressed={id===provider}
          onClick={()=>{setProvider(id);setModel(defaults[id]);tell('')}}>
          {label}<small>{id==='ollama'?(data.models?'已连接 · '+data.models.length+' 个模型':'未连接'):data.keys[id]}</small>
        </button>)}
      </div>
      {local && <>
         {data.bundled && (!data.models||data.running) && <button onClick={()=>void run(async()=>{
          const r=await api(root+'/local/'+(data.running?'stop':'start'),'POST');
          return r.running?'内置模型服务已启动':'内置模型服务已停止';
        })}>{data.running?'停止内置服务':'启动内置服务'}</button>}
        {!data.models && !data.bundled && <p>请先<a href="https://ollama.com/download/windows" target="_blank" rel="noreferrer">安装 Ollama</a> 并启动，随后刷新状态。使用本机 11434 端口。</p>}
        <div className="row">
          <button disabled={!data.models||data.pull.state==='running'||data.models.includes(model)}
            onClick={()=>{if(confirm('下载模型需要联网和磁盘空间，是否继续？'))void run(async()=>{
              await api(root+'/pull?model='+encodeURIComponent(model),'POST');return '已提交下载任务';
            })}}>下载所选模型</button>
          {data.pull.state==='running'&&<span>{data.pull.model} 当前分层 {data.pull.percent}%</span>}
          {data.pull.state==='failed'&&<span>下载失败，请检查网络及磁盘后重试</span>}
          {data.pull.state==='done'&&<span>{data.pull.model} 已下载</span>}
        </div>
      </>}
      <form key={provider} onSubmit={e=>{
        e.preventDefault();
        const form=e.currentTarget;
        const f=new FormData(form);
        const key=String(f.get('key')||'').trim();
        const save=f.has('save');
        const price=f.get('price');
        if(!local&&!confirm('将向所选云服务发送一道合成算术题，可能产生费用。继续吗？'))return;
        if(!local)(form.elements.namedItem('key') as HTMLInputElement).value='';
        void run(async()=>{
          const r=await api(root+'/probe','POST',{provider,model,key,save,price:price?Number(price):null});
          choose(provider,model);
          return '连接及 JSON 正常 · '+r.elapsed_ms+' 毫秒 · 练习题'+(r.exercise_ok?'通过':'未通过')+
            (r.saved?' · 密钥已加密保存':'')+'。已填入下方登记表，请登记并按原流程评估。';
        });
      }}>
        <h3>检查{labels[provider]}</h3>
        <label>模型名称{local?<select value={model} onChange={e=>setModel(e.target.value)}>
          {[...new Set(['qwen3:0.6b','qwen3:4b','qwen2.5:7b','qwen3:8b',...(data.models||[])])].map(m=>
            <option key={m} value={m}>{m}{data.models?.includes(m)?' · 已安装':''}</option>)}
        </select>:<input required value={model} onChange={e=>setModel(e.target.value)} placeholder="填写账号可用的模型 ID"/>}</label>
        {!local&&<>
          <label>API Key<input type="password" autoComplete="off" name="key" maxLength={512} placeholder="留空使用已保存的密钥或服务环境变量"/></label>
          <label className="ai-check"><input type="checkbox" name="save"/>验证成功后在本机加密保存或替换密钥</label>
          <label>估算单价（元 / 百万 Token，可选）<input type="number" step="any" min="0" name="price" placeholder="测试通过后用于后续用量估算"/></label>
        </>}
        <div className="row"><button className="primary">测试连接与出题</button>
          {!local&&data.keys[provider]==='本机加密'&&<button type="button" onClick={()=>{
            if(confirm('移除本机保存的密钥？已设置的环境变量仍会生效，服务商侧密钥需单独撤销。'))
              void run(async()=>{await api(root+'/keys/'+provider,'DELETE');return '已移除本机密钥';});
          }}>移除本机密钥</button>}</div>
      </form>
      <p role="status">{busy?'处理中，请稍候…':message}</p>
      <details><summary>联网搜索 · {data.search==='dashscope'?'通义千问':'Tavily'}</summary>
        <form onSubmit={e=>{
          e.preventDefault();
          const f=new FormData(e.currentTarget);
          const key=String(f.get('searchKey')||'').trim();
          if(key&&!confirm('验证 Tavily 密钥将执行一次示例搜索并在成功后保存，可能产生费用。继续吗？'))return;
          (e.currentTarget.elements.namedItem('searchKey') as HTMLInputElement).value='';
          void run(async()=>{
            await api(root+'/search/'+f.get('search'),'PUT',{key});
            return '搜索设置已保存，请在下方刷新搜索状态后执行真实搜索试验。';
          });
        }}>
          <label>搜索服务<select name="search" defaultValue={data.search}>
            <option value="dashscope">通义千问（共用百炼密钥）</option>
            <option value="tavily">Tavily</option>
          </select></label>
          <label>Tavily 密钥 · {data.keys.tavily}<input name="searchKey" type="password" autoComplete="off" placeholder="仅更换 Tavily 密钥时填写"/></label>
          <button>保存搜索设置</button>
          {data.keys.tavily==='本机加密'&&<button type="button" onClick={()=>{
            if(confirm('移除本机 Tavily 密钥？'))void run(async()=>{await api(root+'/keys/tavily','DELETE');return '已移除本机密钥';});
          }}>移除 Tavily 密钥</button>}
        </form>
      </details>
      <details><summary>运行模式与每日云端限额</summary>
        <form onSubmit={e=>{
          e.preventDefault();const f=new FormData(e.currentTarget);
          void run(async()=>{
            await api(root+'/policy','PUT',{mode:f.get('mode'),tutor:f.get('tutor')||'',
              limits:Object.fromEntries(['student','teacher','global'].map(k=>[k,Number(f.get(k))]))});
            return '运行策略已保存';
          });
        }}>
          <label>运行模式<select name="mode" defaultValue={data.mode}>
            <option value="active">使用已激活模型</option>
            <option value="local">仅本地推理，关闭联网搜索</option>
            <option value="mixed">混合 · AI 答疑用本地，其余使用已激活模型</option>
          </select></label>
          <label>混合模式答疑模型<select name="tutor" defaultValue={data.tutor}>
            <option value="">请选择已完成质量审核的本地配置</option>
            {data.local.map(x=><option key={x.id} value={x.id}>{x.model}</option>)}
          </select></label>
          <p>先在下方登记、评估并激活模型。本地失败不会自动把资料发往云端。云端连接自测需单独确认。</p>
          <div className="ai-summary">{Object.entries({student:'每位学生',teacher:'每位教师',global:'全平台'}).map(([k,v])=>
            <label key={k}>{v}<input type="number" min="0" max="1000000" required name={k} defaultValue={data.limits[k]}/></label>)}</div>
          <small>0 表示不限。按实际请求次数计，重试和失败也计入。限额按服务器本地日期重置。</small>
          <button>保存策略</button>
        </form>
      </details>
      <details><summary>今日用量 · {data.usage.reduce((n,x)=>n+x.requests,0)} 次请求</summary>
        {data.usage.map(x=><p key={x.provider+x.model}>{labels[x.provider]||x.provider} · {x.model}　{x.requests} 次，失败 {x.failures} 次，已知 {x.tokens} Token
          {x.cost!=null?'，其中 '+x.priced+' 次估算 ¥'+x.cost.toFixed(5):''}</p>)}
        <small>只统计平台记录的调用。未返回的用量无法估价，最终以服务商账单为准。</small>
      </details>
    </fieldset>}
  </section>;
}
