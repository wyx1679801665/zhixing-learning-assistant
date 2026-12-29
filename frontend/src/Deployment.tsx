import {SetupGuide} from './SetupGuide'
import {useEffect,useState} from 'react';
import {api} from './api';
import './deployment.css';

const base='/admin/deployment';
const tabs=['内容与课程','模型资源','备份与恢复','运行检查'];
const kinds:Record<string,string>={manual:'手动',daily:'每日',upgrade:'升级前','before-restore':'恢复前',invalid:'清单异常'};
type Snapshot={
  samples:{id:string;title:string;subject:string;lessons:number;videos:number;exists:boolean}[];
  courses:{id:string;title:string;status:string}[];
  models:{id:string;label:string;ready:boolean;size:number}[];
  job:{state:string;percent:number;name?:string};
  backups:{id:string;kind:string;created:string;files:number}[];
  schedule:{enabled:boolean;hour:number;keep:number};
  pending:boolean;space:number;urls:string[];schema:string;data:string;folder:string;
  modelFolder:string;port:number;managed:boolean;bundled:boolean;
};
type Report={checks:Record<string,boolean>;gpu:string;python:string};
const actionUrl=(path:string)=>'/api/v1'+base+path;
const size=(bytes:number)=>bytes>1024**3?(bytes/1024**3).toFixed(1)+' GB':(bytes/1024**2).toFixed(1)+' MB';

export function Deployment(){
  const [d,set]=useState<Snapshot>();
  const [report,diagnose]=useState<Report>();
  const [tab,select]=useState(0);
  const [busy,wait]=useState(false);
  const [message,tell]=useState('');
  const [error,fail]=useState('');
  const [page,turn]=useState(0);
  async function load(){
    try{set(await api<Snapshot>(base));}
    catch(e){fail((e as Error).message);}
  }
  useEffect(()=>{void load()},[]);
  useEffect(()=>{
    if(d?.job.state!=='running')return;
    const timer=setInterval(load,2500);
    return ()=>clearInterval(timer);
  },[d?.job.state]);
  async function task(fn:()=>Promise<string>){
    wait(true);tell('');fail('');
    try{tell(await fn());await load();}
    catch(e){fail((e as Error).message);}
    finally{wait(false);}
  }
  function run(path:string,success:string,body?:object,method='POST'){
    void task(async()=>{await api(base+path,method,body);return success;});
  }
  function upload(path:string,label:string,accept:string,success:string){
    return <label className="ops-upload">{label}
      <input aria-label={label} type="file" accept={accept} onChange={e=>{
        const file=e.target.files?.[0];e.target.value='';
        if(!file||!confirm('确认导入 '+file.name+'？请仅使用可信来源。'))return;
        const f=new FormData();f.set('file',file);
        run(path,success,f);
      }}/>
    </label>;
  }
  return <section className="ops"><SetupGuide entry="deployment"/>
    <div className="ops-row"><h2>服务管理</h2>
      <button disabled={busy} onClick={()=>{fail('');void load()}}>刷新状态</button></div>
    {d&&<div className="ops-strip">
      <div><small>访问范围</small><strong>{d.urls.length?'局域网':'本机'} · {d.port}</strong></div>
      <div><small>可用磁盘</small><strong>{size(d.space)}</strong></div>
      <div><small>上次备份</small><strong>{d.backups[0]?.created?new Date(d.backups[0].created).toLocaleDateString():'暂无'}</strong></div>
    </div>}
    <nav>{tabs.map((x,i)=><button key={x} aria-pressed={i===tab} disabled={busy}
      onClick={()=>{select(i);tell('');fail('')}}>{x}</button>)}</nav>
    {error&&<p className="error" role="alert">{error}</p>}
    {(busy||message||(!d&&!error))&&<p role="status">{busy?'正在处理，请保持页面打开…':message||'正在读取服务状态…'}</p>}
    {d&&<fieldset disabled={busy}>
      {tab===0&&<>
        <h3>全校示例课程</h3>
        <p>导入后直接发布，学生可选课，教师可引用。视频由原站提供，观看需要联网。</p>
        <div className="ops-grid">{d.samples.map(x=><article key={x.id}>
          <small>{x.subject}</small><h3>{x.title}</h3><p>{x.lessons} 课时 · {x.videos} 个视频</p>
          <button className="primary" disabled={x.exists} onClick={()=>{
            if(confirm('确认向全校发布《'+x.title+'》并允许引用？'))run('/samples','已完成导入，同名课程保持不变。',{ids:[x.id]});
          }}>{x.exists?'已有同名课程':'导入并发布'}</button>
        </article>)}</div>
        <article><h3>Python 基础知识与题库</h3><p>包含 3 个知识点、3 篇讲义及 36 道题，重复导入不会复制。</p>
          <button onClick={()=>run('/foundations','基础讲义与题库已就绪。')}>准备基础内容</button></article>
        <article><h3>迁移课程大纲</h3>
          <p>保留课程介绍、章节、课时、目录拓展链接及支持的 B 站视频。附件、其他视频、题库映射和学习记录请用整库备份迁移。分享前请审核文本和外链。</p>
          {upload('/courses','导入 JSON 为草稿','.json','草稿已保存，请到全校课程库补齐资料再发布。')}
          {d.courses.map(x=><div key={x.id} className="ops-row"><span>{x.title} · {x.status==='draft'?'草稿':x.status==='published'?'已发布':'已归档'}</span>
            <a href={actionUrl('/courses/'+x.id)} download>导出大纲</a></div>)}</article>
      </>}
      {tab===1&&<>
        <article><h3>本地大语言模型</h3>
          <p>{d.managed?'内置服务运行中':d.bundled?'已安装内置服务':'可使用外部 Ollama'}</p>
          <a href="#settings">打开 AI 服务管理，配置或下载模型 →</a></article>
        <p>从官方仓库下载或从另一台电脑导出的 ZIP 导入。校验后再写入，更新或移除后请重启服务。</p>
        <div className="ops-grid">{d.models.map(m=>{
          const path='/models/'+m.id;
          return <article key={m.id}>
            <h3>{m.label}</h3><p>{m.ready?'文件已就绪':'未安装或缺少文件'} · {size(m.size)}</p>
            {d.job.name===m.id&&d.job.state==='running'&&<progress max="100" value={d.job.percent}/>}
            {d.job.name===m.id&&d.job.state==='failed'&&<p role="alert">下载失败，请检查网络和空间后重试，或离线导入。</p>}
            <fieldset disabled={d.job.state==='running'}>
              <div className="ops-actions">
                <button onClick={()=>{if(confirm('将联网获取约 '+size(m.size)+' 文件，确认继续？'))run(path+'/download','已开始下载。')}}>{d.job.state==='failed'?'重试下载':'联网下载'}</button>
                {m.ready&&<a download href={actionUrl(path+'/export')}>导出 ZIP</a>}
              </div>
              {upload(path+'/import','导入'+m.label+' ZIP','.zip','模型校验通过，请重启服务后使用。')}
              {m.ready&&<button className="danger" onClick={()=>{
                if(confirm('确认移除'+m.label+'模型文件？此功能将不可用，需重新下载或导入。'))
                  run(path,'已移除，请重启服务。',undefined,'DELETE');
              }}>移除模型</button>}
            </fieldset>
          </article>;
        })}</div>
        <small>模型目录　{d.modelFolder}</small>
      </>}
      {tab===2&&<>
        <article><div className="ops-row"><h3>数据备份</h3>
          <button className="primary" onClick={()=>{turn(0);run('/backups','备份已保存。')}}>立即备份</button></div>
          <p>备份包含账户、学习记录和附件，请妥善保管。密钥、模型及调用记录独立存放。</p>
          <small>备份目录　{d.folder}</small>
          <form className="ops-actions" onSubmit={e=>{
            e.preventDefault();const f=new FormData(e.currentTarget);
            run('/schedule','已保存每日备份设置。',{enabled:f.has('enabled'),keep:Number(f.get('keep')),hour:Number(f.get('hour'))},'PUT');
          }}>
            <label><input type="checkbox" defaultChecked={d.schedule.enabled} name="enabled"/> 每日备份</label>
            <label>每天 <input type="number" required name="hour" min={0} max={23} defaultValue={d.schedule.hour}/> 点后</label>
            <label>保留 <input type="number" required name="keep" min={1} max={90} defaultValue={d.schedule.keep}/> 份</label>
            <button>保存设置</button>
          </form>
          <small>服务运行时每天执行一次，仅清理超过保留数量的自动备份。</small>
        </article>
        {d.pending&&<article><h3>恢复已准备好</h3><p>请停止业务写入，退出知行并重新启动，使用备份时的账号登录。</p>
          <button onClick={()=>run('/pending','已取消切换。',undefined,'DELETE')}>取消切换</button></article>}
        <h3>备份记录</h3>
        {!d.backups.length&&<p>还没有备份。建议先创建一份。</p>}
        {d.backups.slice(page*6,page*6+6).map(b=><article className="ops-row" key={b.id}>
          <div><strong>{kinds[b.kind]} · {b.created?new Date(b.created).toLocaleString():b.id}</strong>
            <p>{b.files} 个附件</p></div>
          {b.created&&<div className="ops-actions">
            <button onClick={()=>run('/backups/'+b.id+'/verify','数据库、记录数和附件校验通过。')}>校验</button>
            <button disabled={d.pending} onClick={()=>{
              if(confirm('恢复前将额外备份当前数据，重启后切换至选中的备份。之后的新增记录不会进入恢复库，请先让所有人停止操作。'))
                run('/backups/'+b.id+'/restore','恢复副本已就绪，请重启服务。');
            }}>恢复</button></div>}
        </article>)}
        {d.backups.length>6&&<div className="ops-actions"><button disabled={!page} onClick={()=>turn(page-1)}>上一页</button><button disabled={(page+1)*6>=d.backups.length} onClick={()=>turn(page+1)}>下一页</button></div>}
      </>}
      {tab===3&&<>
        <article><h3>访问与存储</h3><p>本机服务已连接 · 端口 {d.port}</p>
          {d.urls.map(url=><div className="ops-row" key={url}>{url}<button onClick={()=>navigator.clipboard.writeText(url).then(()=>tell('网址已复制。')).catch(()=>fail('请手动复制网址。'))}>复制网址</button></div>)}
          <p>{d.urls.length?'从托盘菜单打开二维码，仅分享给可信局域网用户。':'要共享给同学，请退出后从开始菜单启动局域网服务。'}</p>
          <small>数据目录　{d.data}</small>
        </article>
        <div className="ops-actions">{[false,true].map(net=><button key={String(net)} onClick={()=>void task(async()=>{
          diagnose(await api(base+'/diagnostics?online='+net));return '检查完成。可选组件未就绪不影响基础教学。';
        })}>{net?'包含外网连通性检查':'本机自检'}</button>)}</div>
        {report&&<article><h3>Python {report.python}</h3><p>显卡、总显存及剩余显存　{report.gpu}</p>
          {Object.entries(report.checks).map(([key,ok])=><div key={key} className="ops-row">
            {key}<strong style={{color:ok?'#14634d':'#935311'}}>{ok?'正常':'请检查'}</strong></div>)}
          <small>外网检查仅连接百炼和哔哩哔哩，不发送密钥。实际调用与模型质量请在模型配置中验证。</small>
        </article>}
      </>}
    </fieldset>}
  </section>;
}
