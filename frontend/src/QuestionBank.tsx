import {useEffect, useState} from 'react';
import {api, parse} from './api';
import {SkillPicker} from './SkillPicker';
import {AdditionalSkillPicker,SkillName} from './AdditionalSkillPicker';

type RecordData = Record<string, any>;
const statuses: Record<string, string> = {draft:'草稿',pending:'待审核',approved:'审核通过',published:'已发布',rejected:'已驳回',disabled:'已停用',open:'作答中',submitted:'已提交',invalid:'已失效'};
const kindLabels: Record<string, string> = {single:'单选',multi:'多选',boolean:'判断',fill:'填空',subjective:'主观题'};
const LETTERS = 'ABCDEF'.split('');
const emptyQuestion = {additional_skills:[],rubric_dimensions:[],skill:'',prompt:'',kind:'single',options:['','',''],answer:'0',explanation:'',difficulty:'medium',purpose:'both',group:'',family:'',source:''};

export function QuestionBank({role}:{role:'admin'|'teacher'}) {
    const [records,setRecords] = useState<RecordData[]>([]);
    const [editor,setEditor] = useState<RecordData|null>(null);
    const [editingId,setEditingId] = useState('');
    const [message,setMessage] = useState('');
    const [busy,setBusy] = useState(false);
    const [skill,setSkill] = useState('');
    const [status,setStatus] = useState('');
    const [purpose,setPurpose] = useState('');
    const [comments,setComments] = useState<Record<string,string>>({});

    async function reload() { setRecords(await api('/question-bank')); }
    useEffect(()=>{reload().catch(e=>setMessage(e.message));},[]);
    async function operate(work:()=>Promise<unknown>, success:string) {
        setBusy(true);setMessage('');
        try { await work();await reload();setMessage(success); }
        catch(error) { setMessage((error as Error).message); }
        finally { setBusy(false); }
    }
    function updateScope(primary:string,additional:string[]) {
        if(!editor)return;
        const scope=[primary,...additional];
        setEditor({...editor,skill:primary,additional_skills:additional,
            group:primary!==editor.skill?primary+'-基础':editor.group,
            rubric_dimensions:(editor.rubric_dimensions||[]).map((d:any)=>({...d,skills:d.skills.filter((s:string)=>scope.includes(s))}))});
    }
    const visible = records.filter(r=>(!skill||r.content.skill===skill||(r.content.additional_skills||[]).includes(skill))&&(!status||r.status===status)&&(!purpose||r.content.purpose===purpose));
    return <details className="card" open={role!=='admin'}>
        <summary>{role==='admin'?'教师出题审核':'教师题库'}</summary>
        <p>客观题发布后供学生测验使用；主观题可选入单题任务，任务正式评分须独立审核评分标准。修改发布内容需建立新版本。</p>
        {message&&<p role="status" className="notice">{message}</p>}
        <div className="actions">
            <label>知识点<span className="skillpicker-inline"><SkillPicker value={skill} onChange={setSkill} placeholder="全部，输入关键字筛选"/></span></label>
            <label>状态<select value={status} onChange={e=>setStatus(e.target.value)}><option value="">全部</option>{Object.entries(statuses).filter(([id])=>!['open','submitted','invalid'].includes(id)).map(([id,label])=><option key={id} value={id}>{label}</option>)}</select></label>
            <label>用途<select value={purpose} onChange={e=>setPurpose(e.target.value)}><option value="">全部</option><option value="diagnostic">目标诊断</option><option value="practice">首次测验</option><option value="retest">复测</option><option value="both">首次与复测</option></select></label>
            <button disabled={busy} onClick={()=>{setEditingId('');setEditor({...emptyQuestion});}}>新建题目</button>
            <button disabled={busy} onClick={()=>operate(reload,'列表已刷新')}>刷新题库</button>
        </div>
        {editor&&<form onSubmit={e=>{e.preventDefault();operate(async()=>{await api(editingId?'/question-bank/'+editingId:'/question-bank',editingId?'PUT':'POST',editor);setEditor(null)},'草稿已保存')}}>
            <h3>{editingId?'修改草稿':'新建题目'}</h3>
            <label>主要知识点<SkillPicker ariaLabel="主要知识点" value={editor.skill} onChange={id=>updateScope(id,(editor.additional_skills||[]).filter((s:string)=>s!==id))} required/></label>
            {editor.kind==='subjective'&&<>
                <AdditionalSkillPicker primary={editor.skill} value={editor.additional_skills||[]} onChange={ids=>updateScope(editor.skill,ids)}/>
                <label>教师参考答案（学生作答前不可见）<textarea required minLength={5} maxLength={4000} value={editor.answer} onChange={e=>setEditor({...editor,answer:e.target.value})}/></label>
                <fieldset><legend>评分维度与知识点映射</legend><p className="footnote">每个考查知识点至少映射一个维度；表达等通用维度可不映射。总分不会自动写入知识点掌握度。</p>
                {(editor.rubric_dimensions||[]).map((d:any,i:number)=><fieldset key={i}><legend>维度 {i+1}</legend>
                    <label>维度名称<input required maxLength={80} value={d.name} onChange={e=>setEditor({...editor,rubric_dimensions:editor.rubric_dimensions.map((x:any,j:number)=>j===i?{...x,name:e.target.value}:x)})}/></label>
                    <label>满分<input type="number" required min={1} max={100} value={d.maximum} onChange={e=>setEditor({...editor,rubric_dimensions:editor.rubric_dimensions.map((x:any,j:number)=>j===i?{...x,maximum:Number(e.target.value)}:x)})}/></label>
                    {[editor.skill,...(editor.additional_skills||[])].filter(Boolean).map((id:string,k:number)=><label key={id}><input type="checkbox" checked={d.skills.includes(id)} onChange={e=>setEditor({...editor,rubric_dimensions:editor.rubric_dimensions.map((x:any,j:number)=>j===i?{...x,skills:e.target.checked?[...x.skills,id]:x.skills.filter((s:string)=>s!==id)}:x)})}/>{k===0?'主要知识点':`其他知识点 ${k}`}：<SkillName id={id}/></label>)}
                    <button type="button" onClick={()=>setEditor({...editor,rubric_dimensions:editor.rubric_dimensions.filter((_:any,j:number)=>j!==i)})}>删除维度</button>
                </fieldset>)}
                <button type="button" disabled={(editor.rubric_dimensions||[]).length>=7} onClick={()=>setEditor({...editor,rubric_dimensions:[...(editor.rubric_dimensions||[]),{name:'',maximum:1,skills:[]}]})}>添加评分维度</button>
                <p>总分：{(editor.rubric_dimensions||[]).reduce((sum:number,d:any)=>sum+d.maximum,0)} 分</p></fieldset>
            </>}
            <label>题干<textarea required minLength={5} maxLength={4000} value={editor.prompt} onChange={e=>setEditor({...editor,prompt:e.target.value})}/></label>
            <label>题型<select value={editor.kind||'single'} onChange={e=>{
                const kind=e.target.value;
                const objective={...editor,additional_skills:[],rubric_dimensions:[]};
                if(kind==='boolean')setEditor({...objective,kind,options:['正确','错误'],answer:'0'});
                else if(kind==='subjective')setEditor({...objective,kind,options:[],answer:'',additional_skills:[],rubric_dimensions:[{name:'内容正确性',maximum:10,skills:editor.skill?[editor.skill]:[]}]});
                else if(kind==='fill')setEditor({...objective,kind,options:[],answer:''});
                else setEditor({...objective,kind,options:(editor.kind==='single'||editor.kind==='multi')&&editor.options.length>=2?editor.options:['','',''],answer:kind==='single'?'0':''});
            }}>{Object.entries(kindLabels).map(([id,label])=><option key={id} value={id}>{label}</option>)}</select></label>
            {['single','multi','boolean'].includes(editor.kind||'single')&&<div role="group" aria-label="选项与正确答案">
                <p className="muted" style={{margin:0}}>{editor.kind==='multi'?'填写选项并勾选正确答案（可多选）：':'填写选项并点选正确答案：'}</p>
                {editor.options.map((option:string,oi:number)=><p key={oi} style={{display:'flex',alignItems:'center',gap:'.5em'}}>
                    {editor.kind==='multi'
                        ?<input type="checkbox" aria-label={'选项 '+LETTERS[oi]+' 为正确答案'} checked={(editor.answer||'').split(',').includes(String(oi))} onChange={e=>{const set=new Set((editor.answer||'').split(',').filter(Boolean));if(e.target.checked)set.add(String(oi));else set.delete(String(oi));setEditor({...editor,answer:[...set].sort().join(',')})}}/>
                        :<input type="radio" name="bank-answer" aria-label={'选项 '+LETTERS[oi]+' 为正确答案'} checked={editor.answer===String(oi)} required onChange={()=>setEditor({...editor,answer:String(oi)})}/>}
                    <span aria-hidden>{LETTERS[oi]}.</span>
                    <input style={{flex:1}} placeholder={'选项 '+LETTERS[oi]} aria-label={'选项 '+LETTERS[oi]} value={option} disabled={editor.kind==='boolean'} required onChange={e=>setEditor({...editor,options:editor.options.map((v:string,i:number)=>i===oi?e.target.value:v)})}/>
                </p>)}
                {editor.kind!=='boolean'&&<p className="actions"><button type="button" disabled={editor.options.length>=6} onClick={()=>setEditor({...editor,options:[...editor.options,'']})}>＋添加选项</button><button type="button" disabled={editor.options.length<=2} style={{marginLeft:'.5em'}} onClick={()=>{const options=editor.options.slice(0,-1);const kept=new Set(options.map((_:string,i:number)=>String(i)));setEditor({...editor,options,answer:(editor.answer||'').split(',').filter((a:string)=>kept.has(a)).join(',')||(editor.kind==='multi'?'':'0')});}}>−删除末项</button></p>}
            </div>}
            {editor.kind==='fill'&&<label>参考答案<input required maxLength={500} value={editor.answer} onChange={e=>setEditor({...editor,answer:e.target.value})}/></label>}
            <label>答案解析<textarea required minLength={5} maxLength={4000} value={editor.explanation} onChange={e=>setEditor({...editor,explanation:e.target.value})}/></label>
            <label>难度<select value={editor.difficulty} onChange={e=>setEditor({...editor,difficulty:e.target.value})}><option value="easy">基础</option><option value="medium">中等</option><option value="hard">进阶</option></select></label>
            <label>用途<select value={editor.purpose} onChange={e=>setEditor({...editor,purpose:e.target.value})}><option value="diagnostic">目标诊断</option><option value="practice">首次测验</option><option value="retest">复测</option><option value="both">首次与复测</option></select></label>
            <label>等价题组<input required value={editor.group} onChange={e=>setEditor({...editor,group:e.target.value})}/></label>
            <label>近似题标识（仅换变量或选项顺序的题目填写相同标识）<input value={editor.family||''} onChange={e=>setEditor({...editor,family:e.target.value})}/></label>
            <label>来源说明<input required value={editor.source} onChange={e=>setEditor({...editor,source:e.target.value})}/></label>
            <button disabled={busy}>保存草稿</button><button type="button" onClick={()=>setEditor(null)}>取消编辑</button>
        </form>}
        <p>共 {visible.length} 个版本</p>
        {!busy&&visible.length===0&&<p className="muted">{records.length?'没有符合筛选条件的题目版本。':role==='admin'?'暂无教师出题记录。教师提交草稿后，待审核题目会出现「审核通过」和「驳回」操作。课程知识库的已发布题目可在课程详情中查看。':'暂无题目。可以新建题目并提交审核。'}</p>}
        {visible.map(record=><article className="card" key={record.id}>
            <h3>{record.content.prompt}</h3><p>{kindLabels[record.content.kind]||'单选'} · <SkillName id={record.content.skill}/> · 版本 {record.version} · {statuses[record.status]} · {record.content.group}</p>
            {['fill','subjective'].includes(record.content.kind)
                ?<p>参考答案：{record.content.answer}</p>
                :<ol>{record.content.options.map((option:string,i:number)=><li key={i}>{option}{String(record.content.answer??'').split(',').includes(String(i))?'（正确答案）':''}</li>)}</ol>}
            <p>{record.content.explanation}</p>{record.content.kind==='subjective'&&<p>考查 {(record.content.additional_skills||[]).length+1} 个知识点 · {(record.content.rubric_dimensions||[]).length} 个评分维度 · 总分 {(record.content.rubric_dimensions||[]).reduce((sum:number,d:any)=>sum+d.maximum,0)} 分 · 不自动写入掌握度</p>}<p>来源 {record.content.source}</p>
            {record.content.kind==='subjective'&&<details><summary>查看评分维度及知识点映射</summary>
                {(record.content.rubric_dimensions||[]).map((d:any,i:number)=><p key={i}><strong>{d.name}</strong> · {d.maximum} 分 · {d.skills.length?d.skills.map((id:string,j:number)=><span key={id}>{j?'、':''}<SkillName id={id}/></span>):'通用维度，不绑定知识点'}</p>)}
            </details>}
            {record.previous_content&&<details><summary>与上个版本比较</summary><p>上版题干 {record.previous_content.prompt}</p><p>上版选项 {record.previous_content.options.join(' / ')}</p><p>上版答案 {Number(record.previous_content.answer)+1}</p><p>上版解析 {record.previous_content.explanation}</p></details>}
            <details><summary>审核记录</summary>{record.reviews.map((review:RecordData)=><p key={review.id}>{review.created_at} · {review.actor_id} · {review.action} · {review.comment}</p>)}</details>
            <div className="actions">
                {['draft','rejected'].includes(record.status)&&<button disabled={busy} onClick={()=>{setEditingId(record.id);setEditor({...record.content});}}>编辑草稿</button>}
                {['published','disabled'].includes(record.status)&&<button disabled={busy} onClick={()=>operate(async()=>{const result=await api(`/question-bank/${record.id}/versions`,'POST');const list=await api('/question-bank');const draft=list.find((r:RecordData)=>r.id===result.id);setEditingId(result.id);setEditor({...draft.content});},'新版本草稿已打开')}>创建新版本</button>}
                {record.status==='draft'&&<button disabled={busy} onClick={()=>operate(()=>api(`/question-bank/${record.id}/review`,'POST',{action:'submit'}),'已提交审核')}>提交审核</button>}
            </div>
            {role==='admin'&&['pending','approved','published'].includes(record.status)&&<div>
                <label>审核或停用意见<input value={comments[record.id]||''} onChange={e=>setComments({...comments,[record.id]:e.target.value})}/></label>
                {(record.status==='pending'?['approve','reject']:record.status==='approved'?['publish']:['disable']).map(action=><button disabled={busy} key={action} onClick={()=>operate(()=>api(`/question-bank/${record.id}/review`,'POST',{action,comment:comments[record.id]||''}),'操作已保存')}>{({approve:'审核通过',reject:'驳回',publish:'发布',disable:'停用'} as Record<string,string>)[action]}</button>)}
            </div>}
        </article>)}
    </details>;
}

export function TeacherAssessments({classId}:{classId:string}) {
    const [records,setRecords] = useState<RecordData[]>([]);
    const [error,setError] = useState('');
    useEffect(()=>{let alive=true;api(`/teacher/classes/${classId}/assessment-sessions`).then(r=>{if(alive)setRecords(r)}).catch(e=>{if(alive)setError(e.message)});return()=>{alive=false}},[classId]);
    return <section className="card"><h2>班级路径测验记录</h2>{error&&<p>{error}</p>}{records.map(r=><details key={r.id}><summary>{r.student_name} · {new Date(r.created_at).toLocaleString()} · {statuses[r.status]} {r.result?Math.round(r.result.score*100)+'%':''}</summary>{r.questions.map((q:RecordData)=><p key={q.id}>{q.prompt}</p>)}{r.result&&parse(r.result.feedback).map((f:RecordData)=><p key={f.id}>{f.correct?'正确':'需补强'} · {f.explanation}</p>)}</details>)}</section>;
}
