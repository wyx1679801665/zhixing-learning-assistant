import {SetupGuide} from './SetupGuide'
import {StudentDetailCard} from './StudentDetailCard';
import {GoalSummary} from './GoalSummary';
import {OpenRubricReview} from './OpenRubricReview';
import {OpenRubricReviews} from './OpenRubricReviews';
import {CourseQuestionBank} from './CourseQuestionBank';
import {ContentCandidates} from './ContentCandidates';
import {QuestionCoverage} from './QuestionCoverage';
import {GoalSupplementReview} from './GoalSupplementReview';
import {PersonalPortrait,ClassPortrait} from './LearnerPortrait';
import {StudyTime} from './StudyTime';
import {DiagnosisWorkspace} from './DiagnosisWorkspace';
import {EngineeringGoalDetails,EngineeringDraftReview} from './EngineeringGoal';
import {QuestionCandidates} from './QuestionCandidates';
import {PracticePack} from './PracticePack';
import {CurriculumCatalog} from './CurriculumCatalog';
import {QuestionBank,TeacherAssessments} from './QuestionBank';
import {PhoneSecurity} from './PhoneSecurity';
import {ModelQuality} from './ModelQuality';
import {ModelActivation} from './ModelActivation';
import {Deployment} from './Deployment';
import {QuickAI} from './QuickAI';
import {AiDeployment} from './AiDeployment';
import {SearchSettings} from './SearchSettings';
import {CodeCasesEditor} from './CodeCasesEditor';
import {QuestionEditor} from './QuestionEditor';
import type {Question as TaskQuestion} from './QuestionEditor';
import {KnowledgeSearch} from './KnowledgeSearch';
import {ResourcePreview} from './ResourcePreview';
import {ResourceStudy} from './ResourceStudy';
import {clearAllReading} from './readingClock';
import {clearAllActivities} from './activityClock';
import {GraphManager} from './GraphManager';
import {GoalCreator} from './GoalCreator';
import {ProjectWorkspace,ProjectReviewInbox} from './ProjectWorkspace';
import {TeacherTaskList} from './TeacherTaskList';
import {GoalInspector} from './GoalInspector';
import {LearningReplanning} from './LearningReplanning';
import {ProfileExplorer} from './ProfileExplorer';
import {TaskInbox} from './TaskInbox';
import {PublishTask} from './PublishTask';
import {HistoricalSource} from './HistoricalSource';
import {AuditLog} from './AuditLog';
import {TaskSupplement} from './TaskSupplement';
import {DiagnosisPanel} from './DiagnosisPanel';
import {AccountPreferences} from './AccountPreferences';
import {ResourceVersions} from './ResourceVersions';
import {RecordEditor} from './RecordEditor';
import React, { useState, useEffect, useRef, FormEvent } from 'react';
import { createRoot } from 'react-dom/client';
import { api, parse, User, ApiError } from './api';
import './style.css';
type Obj = Record<string, any>;
const CourseCenter = React.lazy(() => import('./offerings/CourseCenter'));
const navs = { student: [['home', '学习概览', '◫'], ['portrait', '个人画像', '◎'], ['myclasses', '我的班级', '♙'], ['goal', '目标与诊断', '◎'], ['planning', '学习路径与重规划', '↗'], ['offerings','课程学习','▷'], ['resources', '课程知识库', '▤'], ['tasks', '任务与反馈', '✓'], ['records', '学习记录', '◷'], ['search', '资料检索与补充', '⌕']], teacher: [['bank','题库管理','▤'], ['classes', '班级总览', '◫'], ['students', '学生详情', '♙'], ['offerings','课程管理','▷'], ['publish', '课程知识库', '▤'], ['assign', '任务管理', '▦'], ['progress', '班级进度', '↗'], ['search', '知识库检索', '⌕']], admin: [['bank','题库审核','▤'], ['accounts', '账号管理', '♙'], ['offerings','全校课程库','▷'], ['publish', '共享课程知识库', '▤'], ['search', '知识库检索', '⌕'], ['settings', 'AI 服务', '⚙'], ['deployment','部署与备份','▣'], ['audit', '操作审计', '◷'], ['graphs','知识图谱','⌘']] } as const;
const navigationGroups = {
    student: [['学习',['home','portrait','goal','planning','offerings','resources']],['课堂与记录',['myclasses','tasks','records','search']]],
    teacher: [['教学工作',['classes','assign','progress','students']],['课程与资料',['offerings','publish','bank','search']]],
    admin: [['课程与资源',['offerings','publish','search','graphs','bank']],['系统管理',['accounts','settings','deployment','audit']]],
} as const;

function WorkspaceNavigation({role,page}:{role:User['role'];page:string}){
    const [open,setOpen]=useState(false);
    useEffect(()=>setOpen(false),[page]);
    return <aside className="workspace-sidebar">
        <div className="sidebar-header">
            <div className="brand"><span>知</span>知行</div>
            <button className="sidebar-toggle" type="button" aria-expanded={open} aria-controls="workspace-navigation" onClick={()=>setOpen(!open)}>功能导航</button>
        </div>
        <nav id="workspace-navigation" aria-label="功能导航" className={open?'workspace-navigation is-open':'workspace-navigation'}>
            {navigationGroups[role].map(([label,ids])=><section className="nav-group" key={label}>
                <p>{label}</p>
                {(ids as readonly string[]).map(id=>(navs[role] as readonly (readonly string[])[]).find(n=>n[0]===id)).filter((n):n is readonly string[]=>!!n).map(([id,name,icon])=>
                    <a key={id} className={page===id?'active':undefined} aria-current={page===id?'page':undefined} href={'#'+id} onClick={()=>setOpen(false)}>
                        <i aria-hidden="true">{icon}</i>{name}
                    </a>
                )}
            </section>)}
        </nav>
    </aside>;
}

const modelPresets: Record<string, {label:string;model:string;endpoint:string;secretEnv:string}> = {
    ollama: {label:'本机 Ollama',model:'qwen3:0.6b',endpoint:'http://127.0.0.1:11434',secretEnv:'ZHIXING_LOCAL_OLLAMA'},
    dashscope: {label:'阿里云千问',model:'qwen-plus',endpoint:'https://dashscope.aliyuncs.com/compatible-mode/v1',secretEnv:'DASHSCOPE_API_KEY'},
    openai: {label:'OpenAI GPT',model:'',endpoint:'https://api.openai.com/v1',secretEnv:'OPENAI_API_KEY'},
    deepseek: {label:'DeepSeek',model:'deepseek-flash',endpoint:'https://api.deepseek.com',secretEnv:'DEEPSEEK_API_KEY'},
};
const labels: Obj = { student: '学生端', teacher: '教师端', admin: '管理员端' };
const states: Obj = { review_required: '识别正文待复核', draft: '草稿', published: '已发布', withdrawn: '已下架', revoked: '已撤回', closed: '已关闭', active: '活动中', archived: '已归档', not_started: '未开始', completed: '已完成', overdue: '逾期', cancelled: '已取消', pending_review: '待复核', scored: '已评分', pending_acceptance: '待接受', superseded: '历史版本', rejected: '已拒绝', ready: '正文就绪', not_applicable: '无可检索正文', failed: '失败', queued: '排队中', running: '执行中', succeeded: '成功', interrupted: '已中断' };
function Tag({ children }: {
    children: React.ReactNode;
}) { return <span className="tag">{children}</span>; }
function Card({ children }: {
    children: React.ReactNode;
}) { return <section className="card">{children}</section>; }
function Field({ label, children }: {
    label: React.ReactNode;
    children: React.ReactNode;
}) { return <label className="field">{label}{children}</label>; }
function Stats({ values }: {
    values: [
        string,
        React.ReactNode,
        string
    ][];
}) { return <div className="grid">{values.map(([k, v, n]) => <Card key={k}><span className="muted">{k}</span><div className="stat">{v}</div><small>{n}</small></Card>)}</div>; }
function SkillTags({ state }: { state: Record<string, { probability: number }> }) {
    const [names, setNames] = useState<Record<string, string>>({});
    const idsKey = Object.keys(state || {}).join(',');
    useEffect(() => {
        const ids = idsKey.split(',').filter(Boolean);
        if (!ids.length) return;
        api('/curriculum/skills').then((r: any) => {
            const map: Record<string, string> = {};
            for (const s of r.skills || []) map[s.id] = s.name || s.id;
            setNames(m => ({ ...m, ...map }));
            ids.filter(id => !map[id]).forEach(id => api('/curriculum/skills/search?q=' + encodeURIComponent(id)).then((r: any) => {
                const hit = (r.skills || []).find((s: any) => s.id === id);
                if (hit) setNames(m => ({ ...m, [id]: hit.name }));
            }).catch(() => { }));
        }).catch(() => { });
    }, [idsKey]);
    return <div className="actions">{Object.entries(state || {}).map(([k, v]: any) => <Tag key={k}>{names[k] || k} {percent(v.probability)}</Tag>)}</div>;
}
const percent = (v: number | null) => v == null ? '暂无数据' : Math.round(v * 100) + '%';
function MasteryStateCard({ state, version, generatedAt }: { state: Obj; version: number; generatedAt: string }) {
    const items = Object.entries(state).sort((a: any, b: any) => a[1].probability - b[1].probability);
    const line = ([s, v]: any) => <div className="listrow row" key={s}><span>{v.name || '未命名知识点'}<span className="muted" style={{ marginLeft: 8, fontSize: 12 }}>{v.probability < .45 ? '待巩固' : v.probability < .75 ? '学习中' : '已掌握'}</span></span><Tag>{percent(v.probability)}</Tag></div>;
    return <Card><h2>我的知识状态</h2>{items.slice(0, 3).map(line)}{items.length > 3 && <details key={generatedAt}><summary>其余 {items.length - 3} 条知识点（共 {items.length} 条）</summary>{items.slice(3).map(line)}</details>}{!items.length && <p className="muted">暂无有效测验证据，不能推断为薄弱。</p>}<p className="footnote">画像版本 {version} · {new Date(generatedAt).toLocaleString()}</p></Card>;
}
const form = (e: FormEvent<HTMLFormElement>) => { e.preventDefault(); return new FormData(e.currentTarget); };
function App() {
 const actionLock=useRef(false);
    const newBlankQuestion=(kind:string='single'):TaskQuestion=>({id:'q1',skill:'',prompt:'',kind,options:kind==='single'?['','','','']:[],answer:'',explanation:''});
    const [createMode,setCreateMode]=useState('quiz');
    const [createQuestions,setCreateQuestions]=useState<TaskQuestion[]>([newBlankQuestion()]);
    const [phoneMode,setPhoneMode]=useState<'bind'|'reset'|null>(null);
 const [changingPassword,setChangingPassword]=useState(false);
    const [registering,setRegistering]=useState(false),[registeredName,setRegisteredName]=useState('');
    const [resourceFilters,setResourceFilters]=useState<Record<string,string>>({});
    const [verifiedModel,setVerifiedModel]=useState('');
    const [modelProvider,setModelProvider]=useState('dashscope');
    const modelPreset=modelPresets[modelProvider]||modelPresets.dashscope;
    const [user, setUser] = useState<User | null>(null), [ready, setReady] = useState(false), [page, setPage] = useState(location.hash.slice(1).split('?')[0] || 'home');
    const [error, setError] = useState(''), [notice, setNotice] = useState(''), [busy, setBusy] = useState(false), [version, setVersion] = useState(0);
    useEffect(() => {
        if (notice !== '登录成功') return;
        const timer = window.setTimeout(() => setNotice(''), 2600);
        return () => window.clearTimeout(timer);
    }, [notice]);
    const [classes, setClasses] = useState<Obj[]>([]), [cid, setCid] = useState(''), [sid, setSid] = useState(''), [data, setData] = useState<any>(null), [detail, setDetail] = useState<any>(null), [selectedGoal, setSelectedGoal] = useState(''), [diagnosis, setDiagnosis] = useState<Obj | null>(null), [query, setQuery] = useState(''), [visiblePassword, setVisiblePassword] = useState(false);
    useEffect(()=>{if(page==='goal'&&data?.goals?.some((g:Obj)=>g.id===selectedGoal&&g.status==='archived')){setSelectedGoal('');setDiagnosis(null)}},[page,data,selectedGoal]);
    const [accountRole,setAccountRole]=useState(''),[accountStatus,setAccountStatus]=useState(''),[accountPage,setAccountPage]=useState(1);
 const [editor,setEditor]=useState<any>(null);
 const goalSetupRef=useRef<HTMLDivElement>(null);
 const [taskResources,setTaskResources]=useState<Obj[]>([]);
 useEffect(()=>{if(user?.role==='teacher')api('/resources').then(setTaskResources).catch(()=>setTaskResources([]))},[user,version]);
 const [members,setMembers]=useState<Obj[]>([]);
 useEffect(()=>{if(user?.role==='teacher'&&cid)api('/classes/'+cid).then(c=>setMembers(c.members.filter((m:Obj)=>m.status==='active'))).catch(()=>setMembers([]));else setMembers([])},[user,cid,version]);
    const go = (p: string) => { setData(null); location.hash = p; setPage(p); setDetail(null); setError(''); setNotice(''); };
    const refresh = () => setVersion(v => v + 1);
    async function action(fn: () => Promise<any>, message = '操作成功，数据已保存') {
        if (actionLock.current)
            return;
        actionLock.current=true;
        setBusy(true);
        setError('');
        setNotice('');
        try {
            const r = await fn();
            if (message)
                setNotice(message);
            refresh();
            return r;
        }
        catch (e) {
            setError((e as Error).message);
        }
        finally {
            actionLock.current=false;
            setBusy(false);
        }
    }
    useEffect(() => {
        api<User>('/auth/me').then(setUser).catch(e => { if (!(e instanceof ApiError) || e.status !== 401)
            setError(e.message); }).finally(() => setReady(true));
        const hash = () => { setPage(location.hash.slice(1).split('?')[0] || 'home'); setData(null); setDetail(null); setError(''); };
        const expired = () => { clearAllReading(); clearAllActivities(); setUser(null); setData(null); setDetail(null);setDiagnosis(null);setEditor(null);setClasses([]); setNotice('会话已失效，请重新登录'); };
        const storage = (e: StorageEvent) => { if (e.key === 'zhixing-logout')
            expired(); };
        addEventListener('hashchange', hash);
        addEventListener('session-expired', expired);
        addEventListener('storage', storage);
        return () => { removeEventListener('hashchange', hash); removeEventListener('session-expired', expired); removeEventListener('storage', storage); };
    }, []);
    useEffect(() => {
        if (!user || user.must_change)
            return;
        let live = true;
        api<Obj[]>('/classes').then(cs => { if (live) {
            setClasses(cs);
            if (!cs.some(c => c.id === cid))
                setCid(cs[0]?.id || '');
        } }).catch(e => setError(e.message));
        return () => { live = false; };
    }, [user, version]);
    useEffect(() => {
        if (!user || user.must_change)
            return;
        const allowed = navs[user.role].some(n => n[0] === page) || ['password', 'read'].includes(page);
        if (!allowed) {
            go(navs[user.role][0][0]);
            return;
        }
        let live = true;
        setData(null);
        async function load() {
            let result: any = null;
            if (page === 'home' || page === 'portrait')
                result = await api('/learners/me/profile');
            if (page === 'goal')
                result = { goals: await api('/goals'), budget: await api('/learners/me/budget') };
            if (page === 'planning')
                result = { goals: await api('/goals') };
            if (page === 'resources' || page === 'publish')
                result = await api('/resources?'+new URLSearchParams({...resourceFilters,q:query}));
            if (page === 'tasks')
                result = await api('/learners/me/tasks');
            if (page === 'assign')
                result = await api('/teacher/tasks');
            if (page === 'records')
                result = await api('/learning-records/time-summary');
            if (page === 'classes')
                result = cid ? await api('/classes/' + cid) : null;
            if (['students', 'progress'].includes(page))
                result = cid ? await api('/teacher/classes/' + cid + '/profile') : null;
            if (page === 'accounts')
                result = await api('/admin/users?q=' + encodeURIComponent(query)+'&account_role='+accountRole+'&status='+accountStatus+'&page='+accountPage);
            if (page === 'settings')
                result = await api('/admin/model-configs');
            if (page === 'audit')
                result = [];
            if (live)
                setData(result);
        }
        load().catch(e => { if (live)
            setError(e.message); });
        return () => { live = false; };
    }, [user, page, cid, version,accountPage,resourceFilters]);
    async function logout() { await api('/auth/logout', 'POST'); clearAllReading(); clearAllActivities(); localStorage.setItem('zhixing-logout', String(Date.now())); setUser(null); setData(null); setDetail(null); }
    async function deleteSavedGoal(id:string){await api('/goals/'+id,'DELETE');if(selectedGoal===id){setSelectedGoal('');setDiagnosis(null)}setNotice('已永久删除归档目标及目标版本、路径和运行记录');refresh()}
    async function openGoalDiagnosis(id:string){
        setSelectedGoal(id);setDiagnosis(null);
        const key=`zhixing-diagnostic-preparation:${user?.id}:${id}`;
        let job:any=null;
        const saved=localStorage.getItem(key);
        if(saved){try{job=await api('/diagnostic-preparations/'+saved)}catch{localStorage.removeItem(key)}}
        if(!job||!['queued','running','ready'].includes(job.status)){
            job=await api(`/goals/${id}/diagnostic-preparations`,'POST');
            localStorage.setItem(key,job.id);
        }
        for(let poll=0;poll<400;poll++){
            if(job.status==='ready'){
                const diagnosis=await api('/diagnoses/'+job.diagnosis_id);
                setDiagnosis(diagnosis);setNotice('诊断已准备好，请开始答题。');return;
            }
            if(!['queued','running'].includes(job.status)){
                localStorage.removeItem(key);
                throw new Error((job.message||'诊断暂未准备完成，可稍后重试')+'（任务编号：'+job.id+'）');
            }
            setNotice((job.status==='queued'?'诊断准备已排队':'正在查找资料、生成并审查诊断题')+'。刷新后可再次点击“开始／继续”查看；任务编号：'+job.id);
            await new Promise(resolve=>window.setTimeout(resolve,1500));
            job=await api('/diagnostic-preparations/'+job.id);
        }
        setNotice('诊断任务仍在准备，稍后点击“开始／继续”查看，无需重复创建目标。');
    }
    function engineeringGoalSaved(id:string){setSelectedGoal(id);setDiagnosis(null);setNotice('学习内容已确认，可以前往「学习路径与重规划」排期。');refresh();}
    async function openResource(id: string) { setDetail(await api('/resources/' + id)); }
    const selectClass = page==='progress'&&!classes.length ? <p className="muted">暂无可选班级。</p> : <Field label="班级"><select value={cid} onChange={e => setCid(e.target.value)}>{page!=='progress'&&<option value="">请选择班级</option>}{classes.map(c => <option key={c.id} value={c.id}>{c.name}{page==='progress'&&typeof c.active_students==='number'?' · '+c.active_students+' 人':''}{c.status === 'archived' ? '（已归档）' : ''}</option>)}</select></Field>;
    const messages = <>{error && <div role="alert" className="error">{error}</div>}{notice && <div role="status" className="notice">{notice}</div>}</>;
    const answerText = (a: any) => { const s = String(a); if (/^\d+(,\d+)*$/.test(s)) { const parts = s.split(','); return parts.length > 1 ? parts.map(x => 'ABCDEF'[Number(x)]).join('、') : '第' + (Number(s) + 1) + '项'; } return s; };
    const feedback = (attempt: Obj) => <div className="result"><h3>{states[attempt.status] || attempt.status} · {attempt.score == null ? '暂无评分' : percent(attempt.score)}</h3>{(parse<Obj[]>(attempt.feedback) || []).map((f, i) => <p key={i}>{f.prompt} {f.correct === true ? '✓' : f.correct === false ? '✕' : ''} {f.answer != null ? '正确答案：' + answerText(f.answer) : ''} {f.explanation || f.comment || f.message || ''}</p>)}</div>;
    const questions = (qs: Obj[]) => <>{qs.map((q, i) => <fieldset className="card" key={q.id}><legend>{i + 1}. {q.prompt}</legend>{q.options?.length ? q.options.map((o: string, j: number) => <label className="choice" key={j}><input type="radio" required name={q.id} value={j}/>{o}</label>) : <textarea required name={q.id} maxLength={2000}/>}</fieldset>)}</>;
    if (!ready)
        return <div className="login">正在连接知行平台…</div>;
    if (!user)
        return <div className="login"><div className="eyebrow">知行 / 学习平台</div><h1>账号入口</h1>{messages}<div className="two"><Card>{phoneMode?<PhoneSecurity mode={phoneMode} onBack={()=>setPhoneMode(null)}/>:changingPassword?<><h2>修改密码</h2><button type="button" onClick={()=>setPhoneMode('reset')}>使用短信验证码修改密码</button><p className="muted">填写账号及当前密码，验证后设置新密码。</p><form onSubmit={e=>{const f=form(e);action(async()=>{if(f.get('new_password')!==f.get('confirm_password'))throw new Error('两次新密码不一致');if(f.get('new_password')===f.get('old_password'))throw new Error('新密码不能与当前密码相同');await api('/auth/login','POST',{username:f.get('username'),password:f.get('old_password')});try{await api('/auth/change-password','POST',{old_password:f.get('old_password'),new_password:f.get('new_password'),confirm_password:f.get('confirm_password')});setRegisteredName(String(f.get('username')));setChangingPassword(false);localStorage.setItem('zhixing-logout',String(Date.now()));}finally{await api('/auth/logout','POST').catch(()=>{});}},'密码已更新，请使用新密码登录')}}><Field label="账号"><input name="username" autoComplete="username" required maxLength={80}/></Field><Field label="当前密码"><input name="old_password" type="password" autoComplete="current-password" required maxLength={128}/></Field><Field label="新密码（10至128位）"><input name="new_password" type="password" autoComplete="new-password" required minLength={10} maxLength={128}/></Field><Field label="确认新密码"><input name="confirm_password" type="password" autoComplete="new-password" required minLength={10} maxLength={128}/></Field><button className="primary" disabled={busy}>确认修改密码</button></form><button disabled={busy} onClick={()=>{setChangingPassword(false);setError('')}}>返回登录</button></>:registering?<><h2>注册账号</h2><form key="register" onSubmit={e=>{const f=form(e);action(async()=>{const result=await api('/auth/register','POST',Object.fromEntries(f));setRegisteredName(result.username);setRegistering(false)},'注册成功，请登录')}}><Field label="账号"><input name="username" required pattern="[A-Za-z0-9_.\-]{2,80}" autoComplete="username"/></Field><Field label="姓名"><input name="name" required maxLength={80}/></Field><Field label="身份"><select name="role"><option value="student">学生</option><option value="teacher">教师</option></select></Field><Field label="设置密码"><input name="password" type="password" autoComplete="new-password" minLength={10} maxLength={128} required/></Field><Field label="确认密码"><input name="confirm_password" type="password" autoComplete="new-password" required/></Field><button disabled={busy}>注册</button></form><button disabled={busy} onClick={()=>setRegistering(false)}>返回登录</button></>:<><h2>欢迎回来</h2><form key="login" onSubmit={e => { const f = form(e); action(async () => { const u = await api<User>('/auth/login', 'POST', { username: f.get('username'), password: f.get('password') }); setUser(u); const first=u.role==='admin'&&sessionStorage.getItem('quickAI'); if(first)sessionStorage.removeItem('quickAI'); go(navs[u.role][0][0]); }, '登录成功'); }}><Field label="账号"><input name="username" defaultValue={registeredName} autoComplete="username" required maxLength={80}/></Field><Field label="密码"><input name="password" type={visiblePassword ? 'text' : 'password'} autoComplete="current-password" required maxLength={128}/></Field><div className="login-password-actions"><label className="password-visibility"><input type="checkbox" checked={visiblePassword} onChange={e => setVisiblePassword(e.target.checked)}/><span>显示密码</span></label><button type="button" className="login-change-password" disabled={busy} onClick={()=>{setError('');setChangingPassword(true)}}>修改密码</button></div><button className="primary" disabled={busy}>{busy ? '正在登录…' : '登录'}</button></form><p className="footnote">忘记密码？请联系管理员重置。使用临时密码的账号首次登录须改密。</p><button onClick={()=>{setError('');setRegistering(true)}}>注册新账号</button><button type="button" onClick={()=>{setError('');setPhoneMode('bind')}}>绑定手机号</button></>}</Card><Card><div className="eyebrow">把每一步学习，变成进步</div><h2 style={{ marginTop: 24 }}>同一个平台，连接教与学。</h2><p>学生设置目标、阅读课程、完成任务并查看反馈。</p><p>教师发布课程资料与练习，查看本班进度。</p><p>管理员维护账号与模型配置。</p><Tag>真实账号 · 服务端保存</Tag></Card></div></div>;
    const passwordForm = <Card><h2>{user.must_change ? '首次登录，请设置自己的密码' : '修改密码'}</h2><form onSubmit={e => { const f = form(e); action(async () => { await api('/auth/change-password', 'POST', Object.fromEntries(f)); localStorage.setItem('zhixing-logout', String(Date.now())); setUser(null); }, '密码已更新，请重新登录'); }}><Field label="当前密码"><input type="password" name="old_password" required autoComplete="current-password"/></Field><Field label="新密码（10至128位）"><input type="password" name="new_password" minLength={10} maxLength={128} required autoComplete="new-password"/></Field><Field label="确认新密码"><input type="password" name="confirm_password" minLength={10} required autoComplete="new-password"/></Field><button className="primary" disabled={busy}>修改并重新登录</button></form></Card>;
    let content: React.ReactNode = null;
    if (user.must_change || page === 'password')
        content = <>{passwordForm}{!user.must_change&&<AccountPreferences user={user} onChange={()=>{api<User>('/auth/me').then(setUser);refresh()}}/>}</>;
    else if (page === 'portrait' && data?.portrait)
        content = <PersonalPortrait portrait={data.portrait} goals={data.learning_context.goals} classes={classes as {id:string;name:string;portrait_shared?:number}[]}
            onShare={(id,enabled)=>void action(()=>api('/learners/me/profile/shares/'+encodeURIComponent(id),'PUT',{enabled}),enabled?'已共享画像分数':'已取消共享')}
            onGrade={grade=>void action(()=>api('/learners/me/profile/details','PUT',{grade}),'年级已保存')}/>;
    else if (page === 'home' && data) {
        const b = data.learning_behavior;
        content = <><Stats values={[["实际学习", b.actual_minutes + ' 分钟', '已保存的真实学习记录'], ['任务完成率', percent(b.completion_rate), `${b.completed} / ${b.assigned} 份任务`], ['掌握证据', String(data.evidence_quality.valid_observations), '阅读完成与知识掌握分开计算']]}/><div className="two"><Card><h2>今天，从这里开始</h2>{[['resources', '阅读课程资料'], ['tasks', '完成课堂练习'], ['goal', '设置目标与诊断']].map(([p, t]) => <div className="listrow row" key={p}><h3>{t}</h3><button onClick={() => go(p)}>打开 →</button></div>)}</Card><MasteryStateCard state={data.mastery_state} version={data.version} generatedAt={data.generated_at}/></div></>;
    }
    else if (page === 'offerings')
        content = <React.Suspense fallback={<p>正在加载课程…</p>}><CourseCenter key={user.id} role={user.role} initialClass={new URLSearchParams(location.hash.split('?')[1]).get('class')||''}/></React.Suspense>;
    else if (page === 'myclasses')
        content = <><Card><h2>加入班级</h2><form className="actions" onSubmit={e=>{const f=form(e);action(async()=>{const r=await api('/class-invites/'+encodeURIComponent(String(f.get('code')).trim())+'/join','POST');setCid(r.class_id)},'已加入班级，可查看已发布资料和分配给你的任务。')}}><Field label="班级邀请码"><input name="code" required placeholder="请输入教师提供的邀请码"/></Field><button className="primary" disabled={busy}>加入班级</button></form><p className="footnote">晚加入班级不会自动收到历史任务，需要教师指定补发。</p></Card><Card><h2>我的班级</h2>{!classes.length&&<p className="empty">尚未加入班级，请向教师获取邀请码。</p>}{classes.map(c=><div className="listrow" key={c.id}><div className="row"><h3>{c.name}</h3><Tag>{states[c.status]||c.status}</Tag></div><p>{c.description||'暂无班级说明'}</p><div className="actions"><button onClick={()=>{setCid(c.id);setResourceFilters({class_id:c.id});setQuery('');go('resources')}}>查看本班资料</button><button onClick={()=>{setCid(c.id);go('tasks')}}>查看我的任务</button></div></div>)}</Card></>;
    else if (page === 'classes')
        content = <div className="two"><Card>{selectClass}{data && <><h2>{data.name}</h2><a href={'#offerings?class='+encodeURIComponent(cid)}>管理班级课程</a><p>{data.description}</p><Tag>{states[data.status]}</Tag><button disabled={data.status!=="active"} onClick={()=>setEditor({kind:"class",record:data})}>编辑班级信息</button><h3 style={{ marginTop: 20 }}>班级成员</h3>{data.members.map((m: Obj) => <div className="listrow row" key={m.id}><span>{m.name} · {m.status}</span>{m.status === 'active' && <button onClick={() => confirm('移除成员并取消其未完成分配？') && action(() => api(`/classes/${cid}/members/${m.id}`, 'DELETE'))}>移除</button>}</div>)}<form onSubmit={e=>{const f=form(e);action(async()=>{const result=await api('/classes/'+cid+'/invites','POST',{expires_in_hours:Number(f.get('hours')),max_uses:Number(f.get('uses'))});setNotice('邀请码：'+result.code);setDetail({inviteCode:result.code});},'')}}><label>有效小时<input type="number" name="hours" min={1} max={720} defaultValue={24} required/></label><label>使用上限<input type="number" name="uses" min={1} max={500} defaultValue={30} required/></label><button disabled={busy||data.status==='archived'}>生成自定义邀请码</button></form>{detail?.inviteCode&&<button onClick={()=>action(async()=>{await navigator.clipboard.writeText(detail.inviteCode)},'邀请码已复制')}>复制邀请码</button>}<div className="actions" style={{ marginTop: 20 }}><button disabled={busy || data.status === 'archived'} onClick={() => action(async () => { const r = await api('/classes/' + cid + '/invites', 'POST', { expires_in_hours: 24, max_uses: 30 }); setNotice('邀请码（仅此次显示）：' + r.code); return r; }, '')}>生成24小时邀请码</button><button onClick={() => action(async () => setDetail(await api('/classes/' + cid + '/invites')), '')}>查看/撤销邀请</button><button disabled={data.status === 'archived'} onClick={() => confirm('归档后停止新增成员、任务与提交，确认？') && action(() => api('/classes/' + cid, 'PATCH', { version: data.version, status: 'archived' }))}>归档班级</button></div>{Array.isArray(detail) && detail.map((i: Obj) => <p key={i.id}>{i.used}/{i.max_uses} · {i.status} <button onClick={() => action(() => api(`/classes/${cid}/invites/${i.id}/revoke`, 'POST'))}>撤销</button></p>)}</>}</Card><Card><h2>新建班级</h2><form onSubmit={e => { const f = form(e); action(() => api('/classes', 'POST', Object.fromEntries(f))); }}><Field label="班级名称"><input name="name" required maxLength={100}/></Field><Field label="班级说明"><textarea name="description" maxLength={1000}/></Field><button className="primary" disabled={busy}>创建班级</button></form></Card></div>;
    else if (['resources', 'publish'].includes(page))
        content = <><KnowledgeSearch embedded classes={classes} role={user.role}/><Card><form onSubmit={e=>{e.preventDefault();setResourceFilters(Object.fromEntries(new FormData(e.currentTarget)) as Record<string,string>);}}><label>资料范围<select name="scope"><option value="all">全部有权查看的资料</option><option value="private">我的个人资料</option><option value="class">班级资料</option><option value="school">学校共享资料</option></select></label><label>班级（仅筛选班级资料）<select name="class_id"><option value="">不限定班级</option>{classes.map(c=><option key={c.id} value={c.id}>{c.name}</option>)}</select></label><label>类型<select name="kind"><option value="">全部类型</option>{['text','video','audio','image','link'].map(k=><option key={k}>{k}</option>)}</select></label><label>发布状态<select name="status"><option value="">全部状态</option>{['draft','published','withdrawn'].map(k=><option key={k}>{k}</option>)}</select></label><label>解析状态<select name="parse_status"><option value="">全部解析状态</option>{['queued','running','ready','failed','not_applicable','review_required','cancelled'].map(k=><option key={k}>{k}</option>)}</select></label><label>标签<input name="tag"/></label><button>应用筛选</button></form></Card>{user.role==='student'&&<Card><p>个人资料仅自己可见，上传不需要班级。教师发布的班级资料单独按权限显示。<a href="#myclasses">管理我的班级</a></p></Card>}<Card><form className="actions" onSubmit={e => { e.preventDefault(); refresh(); }}><input value={query} onChange={e => setQuery(e.target.value)} placeholder="按标题、标签查找资料"/><button>查询</button><button type="button" onClick={() => setDetail({ upload: true })}>上传{user.role === 'student' ? '私有' : ''}资料</button></form></Card>{detail?.upload && <Card><h2>{user.role==='student'?'上传个人资料（仅自己可见）':'上传课程资料'}</h2>{user.role==='student'&&<p>无需选择班级，文件保存在本人资料库，不会提交到班级。</p>}<form onSubmit={e => { const f = form(e); if (user.role === 'teacher')
            f.set('class_id', cid); f.set('cloud_allowed',f.has('cloud_allowed')?'true':'false'); action(async () => { const results = await api<Obj[]>('/resources', 'POST', f); setNotice(results.map(r => r.filename + '：' + (r.error || states[r.parse_status] || '已保存')).join('；')); setDetail(null); }, ''); }}>{user.role === 'teacher' && selectClass}<Field label="标题（留空采用文件名）"><input name="title" maxLength={200}/></Field><Field label="资料说明"><textarea name="description" required maxLength={3000}/></Field><Field label="标签"><input name="tags" required maxLength={500}/></Field><Field label="来源及使用权限"><input name="source_license" required maxLength={1000}/></Field><Field label="选择文件"><input type="file" name="files" multiple required accept=".c,.cpp,.h,.hpp,.py,.glsl,.vert,.frag,.log,.md,.txt,.pdf,.docx,.pptx,.srt,.vtt,.mp4,.webm,.mov,.m4a,.mp3,.wav,.ogg,.png,.jpg,.jpeg,.gif,.webp"/></Field><label><input type="checkbox" name="cloud_allowed" value="true" defaultChecked/> 允许将必要正文发送云端（与班级可见权限独立）</label><p className="footnote">文档及图片20MiB/份，音视频200MiB/份，最多10份、合计500MiB，其中文档及图片合计100MiB。支持Office正文提取，图片和音视频可在详情启动本地识别。</p><div className="upload-submit"><button type="submit" className="primary" disabled={busy}>提交资料并保存草稿</button></div></form></Card>}
 <div className="grid">{(data || []).map((r: Obj) => <Card key={r.id}><Tag>{r.scope==='private'?'个人私有':r.scope==='class'?'班级资料':'学校共享'} · {r.kind} · {states[r.status]}</Tag><h2 style={{ marginTop: 20 }}>{r.title}</h2><p className="muted">{r.description}</p><p className="small">资料ID：{r.id}</p><p className="small">{states[r.parse_status] || r.parse_status} · {r.tags}</p>{r.error && <p className="error">{r.error}</p>}<div className="actions"><button className="primary" disabled={busy} onClick={() => action(() => openResource(r.id), '')}>查看资料</button>{r.owner_id===user.id&&<button onClick={()=>setEditor({kind:'resource',record:r})}>编辑资料信息</button>}{r.owner_id === user.id && user.role!=='student' && <button disabled={busy} onClick={() => confirm(r.status === 'published' ? '确认下架资料？' : '确认发布资料？') && action(() => api('/resources/' + r.id + (r.status === 'published' ? '/withdraw' : '/publish'), 'POST'))}>{r.status === 'published' ? '下架' : '发布'}</button>}</div></Card>)}</div>{Array.isArray(data) && !data.length && <Card><div className="empty">暂无匹配资料；个人上传不需要加入班级。</div></Card>}
 {detail?.id&&detail.owner_id===user.id&&<ResourceVersions resource={detail} onChanged={()=>{api('/resources/'+detail.id).then(updated=>setDetail(updated)).catch(e=>setError(e.message));refresh()}}/>}{detail?.id && <Card><div className="row"><h2>{detail.title}</h2><button onClick={() => setDetail(null)}>关闭详情</button></div><p>{detail.description}</p><ResourcePreview key={detail.current_version} resource={detail}/>{detail.kind === 'link' ? <a href={detail.filename} target="_blank" rel="noopener noreferrer">打开外部网址 ↗（正文未验证）</a> : <a href={`/api/v1/resources/${detail.id}/download`}>下载原文件</a>}{user.role === 'student' && <ResourceStudy key={detail.id} resourceId={detail.id}/>} {detail.owner_id === user.id && ['video', 'audio'].includes(detail.kind) && <form onSubmit={e => { const f = form(e); action(() => api(`/resources/${detail.id}/transcripts`, 'POST', f)); }}><Field label="关联字幕TXT/SRT/VTT"><input name="file" type="file" accept=".txt,.srt,.vtt" required/></Field><button disabled={busy}>保存字幕版本</button></form>}</Card>}
 {user.role === 'teacher' && <Card><h2>登记外部网址</h2><form onSubmit={e => { const f = form(e); action(() => api('/resources/links', 'POST', { ...Object.fromEntries(f), class_id: cid })); }}>{selectClass}<Field label="标题"><input name="title" required/></Field><Field label="HTTP/HTTPS网址"><input name="url" type="url" required/></Field><Field label="推荐理由"><textarea name="description" required/></Field><button disabled={busy}>保存待审核链接</button></form></Card>}</>;
    else if (page === 'tasks')
        content = <TaskInbox tasks={data||[]} onChanged={refresh}/>;
    else if (page === 'assign')
        content = <><Card><h2>创建课堂任务</h2><p className="muted">可选择全班或指定学生；不勾选表示向发布时全班分配。</p><form onSubmit={e => { const direct=['text','link','checkin'].includes(createMode)&&(e.nativeEvent as SubmitEvent).submitter instanceof HTMLButtonElement&&((e.nativeEvent as SubmitEvent).submitter as HTMLButtonElement).value==='publish'; const f = form(e); action(async () => { const created=await api('/teacher/tasks', 'POST', { class_id: cid, title: f.get('title'), description: f.get('description'), due_at: new Date(String(f.get('due'))).toISOString(), minutes: Number(f.get('minutes')), mode: createMode === 'subjective' ? 'quiz' : createMode, code_cases: createMode==='code'?JSON.parse(String(f.get('code_cases')||'[]')):[], questions: (createMode==='quiz'||createMode==='subjective') ? createQuestions : [], resource_id:f.get('resource_id')||null, recipients: f.getAll('recipients') }); if(direct){try{const result=await api('/teacher/tasks/'+created.id+'/publish','POST');setNotice(result.budget_conflicts?.length?'已发布，部分学生学习时间预算冲突，请查看班级进度':'任务已直接发布给学生，无需管理员审核')}catch(error){refresh();throw new Error('草稿已保存，但发布未完成：'+(error as Error).message+'。请在下方任务列表重试发布。')}}else setNotice('任务草稿已保存，可在下方任务列表发布'); setCreateQuestions([newBlankQuestion(createMode==='subjective'?'subjective':'single')]); },'') }}>{selectClass}<div className="formgrid"><Field label="任务标题"><input name="title" required maxLength={100}/></Field><Field label="完成方式"><select name="mode" value={createMode} onChange={e=>{const m=e.target.value;setCreateMode(m);if(m==='quiz'||m==='subjective')setCreateQuestions([newBlankQuestion(m==='subjective'?'subjective':'single')])}}><option value="quiz">客观练习</option><option value="subjective">主观题（人工复核）</option><option value="text">文本提交</option><option value="link">链接提交</option><option value="checkin">打卡任务</option></select></Field></div><Field label="任务说明"><textarea name="description" required/></Field><div className="formgrid"><Field label="截止时间"><input type="datetime-local" name="due" required/></Field><Field label="预计分钟"><input name="minutes" type="number" defaultValue={20} min={1} required/></Field></div>{(createMode==='quiz'||createMode==='subjective')&&<QuestionEditor questions={createQuestions} onChange={setCreateQuestions}/>}{createMode==='code'&&<CodeCasesEditor/>}<Field label={<strong>任务参考资料（可选）</strong>}><p className="muted" id="task-reference-help" style={{fontSize:'12px'}}>选择已发布给本班的资料，学生可在任务中查看。</p><select name="resource_id" aria-describedby="task-reference-help"><option value="">不关联</option>{taskResources.filter(r=>r.class_id===cid&&r.status==='published').map(r=><option value={r.id} key={r.id}>{r.title}</option>)}</select></Field><details><summary>指定接收学生（不选为全班）</summary><div>{members.map(m=><label className="choice" key={m.id}><input type="checkbox" name="recipients" value={m.id}/>{m.name} · {m.username}</label>)}</div></details><p className="footnote">{['text','link','checkin'].includes(createMode)?'文本、链接、打卡任务无需管理员审核，可直接发布给学生；学生提交即完成，不打分，不写入知识掌握度。':'客观练习自动评分；主观题须完成评分标准审核后发布。'}全班接收人以发布时间快照为准。</p><button type="submit" value="draft" disabled={busy}>保存任务草稿</button>{['text','link','checkin'].includes(createMode)&&<button type="submit" value="publish" className="primary" disabled={busy}>直接发布给学生</button>}</form></Card><TeacherTaskList tasks={data || []} busy={busy} states={states} percent={percent} action={action} refresh={refresh} setEditor={setEditor} setMembers={setMembers} setNotice={setNotice} setDetail={setDetail}/>{detail?.attempt_id && <Card><h2>{detail.name} · 提交详情</h2><pre className="reading">{JSON.stringify(parse(detail.answers), null, 2)}</pre>{!detail.open_rubric_feedback&&feedback({ ...detail, status: detail.grade_status })}{detail.has_subjective&&['pending_review','scored'].includes(detail.grade_status) && <OpenRubricReview key={detail.attempt_id} attemptId={detail.attempt_id} onSaved={async()=>{const tasks=await api<Obj[]>('/teacher/tasks');const updated=tasks.flatMap(t=>t.submissions).find(s=>s.attempt_id===detail.attempt_id);if(updated)setDetail({...updated,has_subjective:true});setData(tasks)}}><form onSubmit={e => { const f = form(e); action(async () => { await api(`/teacher/submissions/${detail.attempt_id}/review`, 'POST', { score: Number(f.get('score')), comment: f.get('comment') }); const tasks=await api<Obj[]>('/teacher/tasks'); const updated=tasks.flatMap(t=>t.submissions).find(s=>s.attempt_id===detail.attempt_id); if(updated)setDetail({...updated,has_subjective:true}); }); }}><Field label="rubric-v1：0至1分，0.75为达标线"><input name="score" type="number" min={0} max={1} step={0.01} required/></Field><Field label="评分依据"><textarea name="comment" required/></Field><button disabled={busy}>{detail.grade_status==='scored'?'保存评分更正版本':'提交人工评分'}</button></form></OpenRubricReview>}</Card>}</>;
    else if (page === 'planning' && data) {
        const planningGoals=data.goals.filter((g:Obj)=>g.status==='draft'||g.status==='active');
        const planningGoal=planningGoals.find((g:Obj)=>g.id===selectedGoal)??planningGoals[0];
        content = <section className="card" aria-label="学习路径与重规划">
          {planningGoals.length>0?<label className="field">选择规划目标<select value={planningGoal?.id||''} onChange={e=>{setSelectedGoal(e.target.value);setDiagnosis(null)}}>
            {planningGoals.map((g:Obj)=><option key={g.id} value={g.id}>{g.title}</option>)}
          </select></label>:<p>先在「目标与诊断」确认要学的内容，再来生成学习路径。</p>}
          {planningGoal&&<LearningReplanning key={planningGoal.id} goalId={planningGoal.id} archived={false} diagnosisAttempt={diagnosis?.attempt_id} onDiagnose={()=>{setSelectedGoal(planningGoal.id);setDiagnosis(null);go('goal');setNotice('已选中需要检测先修基础的目标，请在「诊断与作答」中开始或继续诊断；已交卷后可重测，缺题时可选择允许模型补题。')}}/>}
        </section>;
    }
    else if (page === 'goal' && data) {
        content = <><div className="two"><div ref={goalSetupRef}><GoalCreator classes={classes} onCreated={engineeringGoalSaved} savedProjectCount={data.goals.filter((g:Obj)=>g.is_engineering).length}/></div><Card><h2>全局时间预算</h2><form onSubmit={e => { const f = form(e); action(() => api('/learners/me/budget', 'PATCH', { ...data.budget, days:f.getAll('days').map(Number), daily_minutes: Number(f.get('daily')), weekly_minutes: Number(f.get('weekly')) })); }}><Field label="每日分钟"><input name="daily" type="number" min={1} max={1440} defaultValue={data.budget.daily_minutes} required/></Field><Field label="每周分钟"><input name="weekly" type="number" min={1} max={10080} defaultValue={data.budget.weekly_minutes} required/></Field><fieldset><legend>可学习日期</legend>{['周一','周二','周三','周四','周五','周六','周日'].map((name,i)=><label className="choice" key={i}><input type="checkbox" name="days" value={i} defaultChecked={data.budget.days.includes(i)}/>{name}</label>)}</fieldset><p className="muted">时区 {data.budget.timezone}；所有活动目标和教师任务共享。</p><button disabled={busy}>更新预算</button></form></Card></div><DiagnosisWorkspace goals={data.goals} selectedGoal={selectedGoal} onSelect={id=>{setSelectedGoal(id);setDiagnosis(null)}} onStart={()=>{void action(()=>openGoalDiagnosis(selectedGoal),'')}} busy={busy} onCreateGoal={()=>{goalSetupRef.current?.scrollIntoView({behavior:'smooth',block:'start'});goalSetupRef.current?.querySelector('textarea')?.focus({preventScroll:true})}}>{diagnosis&&diagnosis.goal_id===selectedGoal&&<DiagnosisPanel diagnosis={diagnosis} onChanged={d=>{setDiagnosis(d);refresh()}} renderFeedback={feedback}/>}</DiagnosisWorkspace>{data.goals.map((g: Obj) => <Card key={g.id}><div className="row"><h2>{g.title}</h2>{g.goal_type&&<Tag>{({course:'课程目标',knowledge:'知识点目标',project:'工程目标'} as Obj)[g.goal_type]||'学习目标'}</Tag>}<Tag>{g.status==='draft'?'已确认':states[g.status]}</Tag></div><GoalSummary goal={g}/><details className="goal-project-details"><summary>查看学习内容与补充</summary><GoalInspector goal={g}/>{g.scope_warning&&<p role="status">{g.scope_warning}</p>}{g.is_engineering&&<EngineeringGoalDetails goalId={g.id}/>} {g.is_engineering&&g.goal_type==='project'&&<ProjectWorkspace goalId={g.id}/>}</details><div className="actions goal-project-actions">{g.status!=='archived'&&<button onClick={()=>setEditor({kind:'goal',record:g})}>编辑目标</button>}<button className="primary" disabled={busy || g.status === 'archived'} onClick={() => action(async () => { await openGoalDiagnosis(g.id); }, '')}>进入诊断</button><button disabled={g.status === 'archived'} onClick={() => action(() => api('/goals/' + g.id, 'PATCH', { version: g.version, status: 'archived' }))}>归档</button>{g.is_engineering&&g.status!=='archived'&&<button disabled={busy} onClick={()=>{if(window.confirm('删除此项目的目标、诊断内容和学习路径？删除后将释放一个正式项目名额。'))void action(()=>deleteSavedGoal(g.id),'已删除项目')}}>删除项目</button>}{g.status==='archived'&&<button disabled={busy} onClick={()=>action(()=>deleteSavedGoal(g.id),'已删除目标、诊断内容和学习路径')}>删除已归档目标</button>}</div></Card>)}</>;
    }
    else if (['students', 'progress'].includes(page)) {
        const classStudents: any[] = data?.students || [];
        const riskSeverity = (s: any) => (s.risk_summary || []).reduce((n: number, r: any) => n + (r.count || r.skills?.length || 0), 0);
        const riskText = (s: any) => (s.risk_summary || []).map((r: any) => r.reason === '任务逾期未交' ? `逾期 ${r.count} 项` : r.reason === '有效测验证据低于0.45' ? `${r.skills?.length || 0} 个知识点薄弱` : r.reason).join(' · ');
        const ranked = [...classStudents].sort((a, b) => riskSeverity(b) - riskSeverity(a));
        const currentStudent = classStudents.find((s: Obj) => s.student_id === sid);
        content = page === 'progress'
            ? <>{selectClass}{data?.portrait_average
                ? <ClassPortrait key={cid} average={data.portrait_average} students={classStudents} />
                : <Card><h2>班级画像</h2><p>{!cid ? '有可用班级后，可在这里查看画像。' : data ? '当前数据显示的是旧版班级快照，尚未返回雷达图分数。可尝试刷新，仍未更新请检查后端是否已重启。' : '正在读取班级画像…'}</p></Card>} {data && <><Stats values={[["班级任务完成率", percent(data.task_metrics.completion_rate), `${data.task_metrics.completed}/${data.task_metrics.assigned}项分配`], ['班级学习时长', data.learning_time + ' 分钟', '只计算本班授权事件'], ['待关注学生', data.risk_students + ' 人', '每项风险均有事实依据']]} /><Card><h2>全班进度一览</h2>
                {!classStudents.length && <p className="empty">本班暂无学生。</p>}
                {!!classStudents.length && <table><thead><tr><th>学生</th><th>任务完成</th><th>学习时长</th><th>按时率</th><th>状态</th></tr></thead><tbody>
                    {ranked.map((s: Obj) => <tr key={s.student_id} style={{ cursor: 'pointer' }} onClick={() => { setSid(s.student_id); go('students'); }}>
                        <td>{s.name}</td><td>{s.learning_behavior.completed}/{s.learning_behavior.assigned}</td><td>{s.learning_behavior.actual_minutes} 分钟</td><td>{percent(s.learning_behavior.on_time_rate)}</td>
                        <td>{riskText(s) ? <span className="tag orange">{riskText(s)}</span> : <Tag>正常</Tag>}</td></tr>)}
                </tbody></table>}
                <p className="footnote">点击学生行可查看个体详情。画像v{data.version} · 教师只看本班授权投影，不展示班外私人目标。</p></Card></>}</>
            : <>{selectClass}{data && <>
                <Field label="学生"><select value={sid} onChange={e => setSid(e.target.value)}><option value="">请选择学生</option>{classStudents.map((s: Obj) => <option key={s.student_id} value={s.student_id}>{s.name}</option>)}</select></Field>
                {currentStudent
                    ? <StudentDetailCard student={currentStudent} version={data.version} generatedAt={data.generated_at} stale={data.data_quality?.status==='stale'}/>
                    : cid && <p className="muted">请选择要查看的学生。</p>}
            </>}</>;
    }
    else if (page === 'records')
        content = <>{data&&<><Stats values={[[ "今日学习", data.today+' 分钟', ''], ['本周学习', data.week+' 分钟', ''], ['本月学习', data.month+' 分钟', '']]}/>
        <Card><h2>每日记录</h2>{data.months.map((month:Obj)=><details key={month.month}><summary>{month.month} · {month.days.length} 天</summary>
        {month.days.length?<ul className="study-day-list">{month.days.map((day:Obj)=><li key={day.date}><time dateTime={day.date}>{day.date}</time><strong>{day.minutes} 分钟</strong></li>)}</ul>:<p className="muted">这月暂无学习记录。</p>}
        </details>)}</Card></>}
        <StudyTime key={user.id} studentId={user.id} onSaved={refresh}/></>;
    else if (page === 'search')
        content = <KnowledgeSearch key={user.id} classes={classes} role={user.role}/>;
    else if (page === 'accounts')
        content = <><details className="card"><summary>创建教师或学生账号</summary><form onSubmit={e => { const f = form(e); action(() => api('/admin/users', 'POST', Object.fromEntries(f))); }}><div className="formgrid"><Field label="登录账号"><input name="username" required pattern="[a-zA-Z0-9_.\-]+" minLength={2}/></Field><Field label="姓名"><input name="name" required/></Field><Field label="身份"><select name="role"><option value="student">学生</option><option value="teacher">教师</option></select></Field><Field label="临时密码（10位以上）"><input name="password" type="password" autoComplete="new-password" required minLength={10}/></Field></div><button className="primary" disabled={busy}>创建账号</button></form></details><Card><h2>账号列表</h2><form className="actions" onSubmit={e => { e.preventDefault(); refresh(); }}><input placeholder="账号或姓名" value={query} onChange={e => setQuery(e.target.value)}/><select aria-label="筛选身份" value={accountRole} onChange={e=>setAccountRole(e.target.value)}><option value="">全部身份</option><option value="student">学生</option><option value="teacher">教师</option></select><select aria-label="筛选账号状态" value={accountStatus} onChange={e=>setAccountStatus(e.target.value)}><option value="">全部状态</option><option value="active">启用</option><option value="disabled">停用</option></select><button>筛选</button></form><div className="actions"><button disabled={accountPage===1||busy} onClick={()=>setAccountPage(p=>p-1)}>上一页</button><span>第{accountPage}页</span><button disabled={busy||!data||data.length<50} onClick={()=>setAccountPage(p=>p+1)}>下一页</button></div><table><thead><tr><th>账号/姓名</th><th>身份</th><th>状态</th><th>操作</th></tr></thead><tbody>{(data || []).map((u: Obj) => <tr key={u.id}><td>{u.username}<small>{u.name}</small></td><td>{labels[u.role]}</td><td>{u.status === 'active' ? '启用' : '停用'}</td><td>{u.role !== 'admin' && <><button disabled={busy} onClick={() => confirm(`确认${u.status === 'active' ? '停用' : '恢复'} ${u.name}？旧会话将失效。`) && action(() => api(`/admin/users/${u.id}/${u.status === 'active' ? 'disable' : 'enable'}`, 'POST'))}>{u.status === 'active' ? '停用' : '启用'}</button><button disabled={busy} onClick={() => confirm(`重置 ${u.name} 密码并撤销全部会话？`) && action(async () => { const r = await api(`/admin/users/${u.id}/reset-password`, 'POST'); setNotice('临时密码（仅此次显示，请私下交付）：' + r.temporary_password); }, '')}>重置密码</button></>}</td></tr>)}</tbody></table></Card></>;
    else if (page === 'projects'&&user.role!=='student')
        content = <ProjectReviewInbox/>;
    else if (page === 'deployment' && user.role==='admin') content=<Deployment/>;
    else if (page === 'settings')
        content = <><QuickAI refresh={refresh} skip={()=>go('bank')}/><details className="quick-advanced"><summary>高级配置 · 更新密钥、模型评估与调用记录</summary><AiDeployment choose={(p,m)=>{setModelProvider(p);setVerifiedModel(m)}}/><SearchSettings/><Card><h2>登记模型</h2><form key={modelProvider+verifiedModel} onSubmit={e => { const f = form(e); action(() => api('/admin/model-configs', 'POST', {...Object.fromEntries(f),timeout_seconds:Number(f.get('timeout_seconds')),max_tokens:Number(f.get('max_tokens')),temperature:Number(f.get('temperature'))})); }}><Field label="服务商"><select value={modelProvider} onChange={event=>{setVerifiedModel('');setModelProvider(event.target.value)}}>{Object.entries(modelPresets).map(([id,preset])=><option key={id} value={id}>{preset.label}</option>)}</select></Field><Field label="模型名称"><input name="model" defaultValue={verifiedModel||modelPreset.model} placeholder="填写API账号可用的模型ID" required/></Field><Field label="兼容接口Base URL"><input name="endpoint" readOnly={modelProvider==='ollama'} type="url"  defaultValue={modelPreset.endpoint} required/></Field><Field label="服务端密钥环境变量名"><input name="secret_env" readOnly defaultValue={modelPreset.secretEnv} required/></Field><p className="footnote">请在上方配置密钥，本机 Ollama 无需密钥。保存后进行真实能力评估，再激活。</p><Field label="请求超时秒数"><input name="timeout_seconds" type="number" defaultValue={modelProvider==='ollama'?60:45} min={3} max={60} required/></Field><Field label="输出令牌上限"><input name="max_tokens" type="number" defaultValue={2048} min={256} max={8192} required/></Field><Field label="生成温度"><input name="temperature" type="number" disabled={modelProvider==='openai'} defaultValue={modelProvider==='openai'?1:0.2} min={0} max={2} step={0.1} required/></Field>{modelProvider==='openai'&&<p>GPT请求使用模型默认采样参数，请选择支持Chat Completions及JSON输出的模型。</p>}{modelProvider==='deepseek'&&<p>DeepSeek默认使用非思考模式和JSON输出，实际可用性以服务端能力试验为准。</p>}<Field label="提示词版本"><input name="prompt_version" defaultValue="zhixing-v1" required/></Field><button disabled={busy}>登记配置</button></form></Card>{(data || []).map((c: Obj) => <Card key={c.id}><div className="row"><h2>{c.model}</h2><Tag>{c.status}</Tag></div><p>{c.endpoint}</p><button type="button" className="danger" disabled={busy} onClick={()=>{
            const warning=c.status==='active'?'删除当前激活配置会停止新请求使用此模型。确认删除？':'确认删除这份模型配置？';
            if(!window.confirm(warning))return;
            void action(async()=>{
                try {await api('/admin/model-configs/'+encodeURIComponent(c.id),'DELETE')}
                catch(e){if(e instanceof ApiError&&(e.status===405||(e.status===404&&e.message==='Not Found')))throw new Error('当前后端尚未载入删除接口，请重启云端服务后重试。');throw e}
            },'模型配置已删除');
        }}>删除配置</button><p>{c.secret_env==='ZHIXING_LOCAL_OLLAMA'?'本地推理 · 无需密钥':c.key_ready?'密钥已配置':'尚未配置密钥'}</p><p>评估：{c.evaluation}</p>{['approved','active'].includes(c.status)?<ModelQuality local={c.secret_env==='ZHIXING_LOCAL_OLLAMA'} configId={c.id} onChanged={refresh}/>:<p>请先完成基础测试，再进行教学检查。</p>}<button disabled={busy} onClick={() => action(() => api(`/admin/model-configs/${c.id}/evaluate`, 'POST'), '已完成真实JSON连通性评估；搜索能力仍未验证')}>真实能力试验</button><ModelActivation config={c} onChanged={refresh}/></Card>)}</details></>;
    else if (page === 'graphs')
        content = <><GraphManager/><QuestionCandidates/></>;
    else if (page === 'audit')
        content = <AuditLog refreshToken={version}/>;
    if(page==='bank') content=user.role==='teacher'
        ?<><PracticePack admin={false}/><CourseQuestionBank/><details className="card"><summary>我的出题与提交审核</summary><QuestionBank role="teacher"/></details></>
        :<><SetupGuide entry="first"/><PracticePack admin/><OpenRubricReviews/><ContentCandidates/><GoalSupplementReview/><QuestionCoverage/><QuestionBank role="admin"/></>;
    const currentTitle = navs[user.role].find(n => n[0] === page)?.[1] || '个人账号';
    return <div className="layout"><WorkspaceNavigation role={user.role} page={page}/><div className="main"><header className="top"><div><b>{labels[user.role]}</b></div><div className="role"><span className="avatar">{user.name.slice(0, 1)}</span><span>{user.name}</span><a className="account-settings-link" href="#password">修改密码 / 个人设置</a><button disabled={busy} onClick={() => action(logout, '已安全退出')}>退出登录</button></div></header><main className={'workspace-page workspace-'+page}><div className="heading"><div><div className="eyebrow">知行 / {labels[user.role]}</div><h1>{user.must_change ? '完善账号安全' : currentTitle}</h1></div>{!['publish','resources','offerings'].includes(page)&&<button disabled={busy} onClick={refresh}>刷新</button>}</div>{messages}{editor&&<RecordEditor kind={editor.kind} record={editor.record} members={members} classes={classes} onClose={()=>setEditor(null)} onSave={async(path,body)=>{await api(path,"PATCH",body);setEditor(null);refresh();setNotice("修改已保存，原历史保留。");}}/>}<fieldset disabled={busy} style={{ border: 0, padding: 0, margin: 0, minWidth: 0 }}>{['publish','resources'].includes(page)&&<CurriculumCatalog role={user.role} onOpen={id=>action(async()=>setDetail(await api('/resources/'+id)),'')}/>} {['publish','resources'].includes(page)&&content?<details className="card"><summary>全部资料管理与检索</summary>{content}</details>:content}{user.role==='student'&&page==='home'&&<ProfileExplorer key={page}/>} {/* 班级路径测验记录(TeacherAssessments)为预留功能：学生端尚无路径测验入口，暂不渲染，待入口建成后恢复 */} </fieldset></main></div></div>;
}
createRoot(document.getElementById('root')!).render(<App />);
