import {useEffect,useRef,useState} from 'react';
import {api} from './api';
import {SkillPicker} from './SkillPicker';
import {QuestionRubricEditor,RubricDimension} from './QuestionRubricEditor';

export type Question = {id:string;skill:string;prompt:string;kind:string;options:string[];answer:string;explanation:string;bank_version_id?:string;additional_skills?:string[];rubric_dimensions?:RubricDimension[]};
const difficultyLabel:Record<string,string>={easy:'基础',medium:'中等',hard:'进阶'};
const LETTERS='ABCDEF'.split('');

function BankPicker({onPick,onClose,subjectiveOnly=false}:{onPick:(qs:Question[])=>void;onClose:()=>void;subjectiveOnly?:boolean}){
 const [items,setItems]=useState<any[]>([]),[error,setError]=useState('');
 const [skill,setSkill]=useState(''),[difficulty,setDifficulty]=useState('');
 const [checked,setChecked]=useState<Record<string,boolean>>({});
 const [skillNames,setSkillNames]=useState<Record<string,string>>({});
 useEffect(()=>{
  let active=true;
  api<any[]>('/question-bank/pickable'+(skill?'?skill='+encodeURIComponent(skill):'')).then(list=>{
   if(!active)return;
   setItems(subjectiveOnly?list.filter(i=>i.content.kind==='subjective'):list);
   [...new Set(list.map(i=>i.content.skill))].forEach(id=>{
    api<{skills:{id:string;name:string}[]}>('/curriculum/skills/search?q='+encodeURIComponent(id as string))
     .then(r=>{const hit=r.skills.find(s=>s.id===id);if(hit)setSkillNames(m=>({...m,[id as string]:hit.name}))})
     .catch(()=>{});
   });
  }).catch(e=>setError((e as Error).message));
  return ()=>{active=false};
 },[subjectiveOnly,skill]);
 const skillName=(id:string)=>skillNames[id]||id;
 const shown=items.filter(i=>(!skill||i.content.skill===skill)&&(!difficulty||i.content.difficulty===difficulty));
 function pick(){
  const selected=items.filter(i=>checked[i.id]);
  if(subjectiveOnly&&selected.some(i=>i.content.kind!=='subjective')){setError('请选择一道主观题');return}
  if(selected.some(i=>i.content.kind==='subjective')&&selected.length!==1){setError('主观题须一题一任务，请只选择一道主观题');return}
  onPick(items.filter(i=>checked[i.id]).map(i=>({
   id:'q'+Math.random().toString(36).slice(2,8),
   skill:i.content.skill,prompt:i.content.prompt,kind:i.content.kind||'single',
   options:i.content.options,answer:i.content.answer,explanation:i.content.explanation,
   bank_version_id:i.id,additional_skills:i.content.additional_skills||[],rubric_dimensions:i.content.rubric_dimensions||[],
  })));
 }
 return <fieldset><legend>从题库选题（仅显示审核通过的正式题，选入后为快照，可再修改）</legend>
  {error&&<p role="alert">{error}</p>}
  <p>
   <label>知识点 <span className="skillpicker-inline"><SkillPicker value={skill} onChange={value=>{setSkill(value);setChecked({})}} placeholder="全部，输入关键字筛选"/></span></label>
   <label style={{marginLeft:'1em'}}>难度 <select value={difficulty} onChange={e=>setDifficulty(e.target.value)}><option value="">全部</option><option value="easy">基础</option><option value="medium">中等</option><option value="hard">进阶</option></select></label>
  </p>
  {!items.length&&!error&&<p className="muted">题库中暂无已发布的题目。</p>}
  {!!items.length&&!shown.length&&<p className="muted">没有符合筛选条件的题目。</p>}
  {shown.map(i=><p key={i.id}><label><input type="checkbox" checked={!!checked[i.id]} onChange={e=>setChecked({...checked,[i.id]:e.target.checked})}/> {i.content.prompt} <span className="muted">{({single:'单选',multi:'多选',boolean:'判断',fill:'填空',subjective:'主观题'} as Record<string,string>)[i.content.kind]||'单选'} · {skillName(i.content.skill)} · {difficultyLabel[i.content.difficulty]||i.content.difficulty} · 出题：{i.owner_name}</span></label></p>)}
  <div className="actions">
   <button type="button" disabled={!Object.values(checked).some(Boolean)} onClick={pick}>加入所选题目（{Object.values(checked).filter(Boolean).length}）</button>
   <button type="button" onClick={onClose}>取消</button>
  </div>
 </fieldset>;
}

export function QuestionEditor({questions,onChange}:{questions:Question[];onChange:(questions:Question[])=>void}){
 const hasSubjective=questions.some(q=>q.kind==='subjective');
 const locked=hasSubjective&&questions.length<=1;
 const [pickerOpen,setPickerOpen]=useState(false);
 const fileRef=useRef<HTMLInputElement>(null);
 const [importing,setImporting]=useState(false);
 const [importNote,setImportNote]=useState('');
 async function importDoc(file:File|undefined){
  if(!file)return;
  setImporting(true);setImportNote('');
  try{
   const form=new FormData();form.append('file',file);
   const r=await api('/tasks/question-import','POST',form);
   const qs=(r.questions||[]).map((q:any)=>({id:'q'+Math.random().toString(36).slice(2,8),skill:q.skill||'',prompt:q.prompt,kind:q.kind,options:q.options||[],answer:q.answer||'',explanation:q.explanation||''}));
   onChange([...questions,...qs]);
   const unmatched=qs.filter((q:any)=>!q.skill).length;
   setImportNote('已从「'+r.filename+'」导入 '+qs.length+' 道题'+(r.skipped?'，'+r.skipped+' 道无法识别已跳过':'')+(unmatched?'，其中 '+unmatched+' 道请手动选择知识点':'')+(r.truncated?'；文档较长，仅解析了前一部分':''));
  }catch(e){setImportNote('导入失败：'+(e as Error).message)}
  finally{setImporting(false)}
 }
 function update(index:number,patch:Partial<Question>){
  onChange(questions.map((q,i)=>i===index?{...q,...patch}:q));
 }
 function changeKind(index:number,q:Question,kind:string){
  const patch:Partial<Question>={kind,additional_skills:[],rubric_dimensions:[]};
  if(kind==='boolean'){patch.options=['正确','错误'];patch.answer=''}
  else if(kind==='single'||kind==='multi'){patch.options=(q.kind==='single'||q.kind==='multi')&&q.options.length>=2?q.options:['','','',''];patch.answer=''}
  else{patch.options=[];patch.answer='';if(kind==='subjective')patch.rubric_dimensions=[{name:'内容正确性',maximum:10,skills:q.skill?[q.skill]:[]}]}
  update(index,patch);
 }
 return <section><h3>任务题目</h3>{questions.map((q,index)=><fieldset key={index} aria-label={'题目 '+(index+1)}>
  <legend>第{index+1}题{q.bank_version_id&&<span className="muted">（来自题库快照）</span>}</legend>
  <label>题目编号<input aria-label="题目编号" value={q.id} onChange={e=>update(index,{id:e.target.value})} required/></label>
  <label>主要知识点<SkillPicker value={q.skill} onChange={id=>{const additional=(q.additional_skills||[]).filter(s=>s!==id);const scope=[id,...additional];update(index,{skill:id,additional_skills:additional,rubric_dimensions:(q.rubric_dimensions||[]).map(d=>({...d,skills:d.skills.filter(s=>scope.includes(s))}))})}} required ariaLabel="知识点"/></label>
  <label style={{display:'block',marginTop:'10px'}}>题干<textarea aria-label="题干" value={q.prompt} onChange={e=>update(index,{prompt:e.target.value})} required/></label>
  <label>题型<select aria-label="题型" value={q.kind||'single'} disabled={locked} onChange={e=>changeKind(index,q,e.target.value)}>
   <option value="single">单选</option><option value="boolean">判断</option><option value="fill">填空</option><option value="multi">多选</option>{q.kind==='subjective'&&<option value="subjective">主观复核</option>}
  </select></label>
  {['single','boolean','multi'].includes(q.kind||'single')&&<div role="group" aria-label="选项与正确答案">
   <p className="muted" style={{margin:0}}>{q.kind==='multi'?'填写选项并勾选正确答案（可多选）：':'填写选项并点选正确答案：'}</p>
   {q.options.map((opt,oi)=><p key={oi} style={{display:'flex',alignItems:'center',gap:'.5em'}}>
    {q.kind==='multi'
     ?<input type="checkbox" aria-label={'选项 '+LETTERS[oi]+' 为正确答案'} checked={(q.answer||'').split(',').includes(String(oi))} onChange={e=>{const set=new Set((q.answer||'').split(',').filter(Boolean));if(e.target.checked)set.add(String(oi));else set.delete(String(oi));update(index,{answer:[...set].sort().join(',')})}}/>
     :<input type="radio" name={'answer-'+index+'-'+q.id} aria-label={'选项 '+LETTERS[oi]+' 为正确答案'} checked={q.answer===String(oi)} required onChange={()=>update(index,{answer:String(oi)})}/>}
    <span aria-hidden>{LETTERS[oi]}.</span>
    <input style={{flex:1}} placeholder={'选项 '+LETTERS[oi]} aria-label={'选项 '+LETTERS[oi]} value={opt} disabled={q.kind==='boolean'} required onChange={e=>update(index,{options:q.options.map((o,j)=>j===oi?e.target.value:o)})}/>
   </p>)}
   {q.kind!=='boolean'&&<p className="actions"><button type="button" disabled={q.options.length>=6} onClick={()=>update(index,{options:[...q.options,'']})}>＋添加选项</button><button type="button" disabled={q.options.length<=2} style={{marginLeft:'.5em'}} onClick={()=>{const options=q.options.slice(0,-1);const kept=new Set(options.map((_,j)=>String(j)));update(index,{options,answer:(q.answer||'').split(',').filter(a=>kept.has(a)).join(',')})}}>−删除末项</button></p>}
  </div>}
  {q.kind==='subjective'&&<><label>教师参考答案<textarea maxLength={4000} value={q.answer||''} onChange={e=>update(index,{answer:e.target.value})}/></label><QuestionRubricEditor primary={q.skill} additional={q.additional_skills||[]} dimensions={q.rubric_dimensions||[]} onChange={(additional,dimensions)=>update(index,{additional_skills:additional,rubric_dimensions:dimensions})}/></>}
  {q.kind==='fill'&&<label>参考答案<input aria-label="参考答案" value={q.answer||''} onChange={e=>update(index,{answer:e.target.value})} required/></label>}
  <label style={{display:'block',marginTop:'10px'}}>解析<textarea aria-label="解析" value={q.explanation||''} onChange={e=>update(index,{explanation:e.target.value})}/></label>
  {!locked&&<button type="button" onClick={()=>onChange(questions.filter((_,i)=>i!==index))}>删除此题</button>}
 </fieldset>)}
 {locked?<><p className="muted">主观复核任务为一题一任务，不可增删题目或更改题型。</p><button type="button" onClick={()=>setPickerOpen(true)}>{questions.some(q=>q.prompt.trim())?'从题库替换此题':'从题库选择主观题'}</button></>
  :hasSubjective?<p role="alert">主观复核任务仅支持一道题目，请删除多余题目后再保存。</p>
  :<p className="actions"><button type="button" onClick={()=>onChange([...questions,{id:'q'+(questions.length+1),skill:'',prompt:'',kind:'single',options:['','','',''],answer:'',explanation:''}])}>添加题目</button>
   <button type="button" style={{marginLeft:'.5em'}} onClick={()=>setPickerOpen(true)}>从题库选题</button>
   <button type="button" style={{marginLeft:'.5em'}} disabled={importing} onClick={()=>fileRef.current?.click()}>{importing?'正在解析文档…':'从文档导入'}</button>
   <input ref={fileRef} type="file" accept=".pdf,.docx,.pptx,.txt,.md" className="hidden" aria-label="选择题目文档" onChange={e=>{importDoc(e.target.files?.[0]);e.target.value=''}}/></p>}
 {!hasSubjective&&!locked&&<p className="muted" style={{marginTop:0,fontSize:'12px'}}>从文档导入支持 PDF、Word、PPT、TXT、MD，单文件不超过 20MB，一次最多解析 20 道题；扫描件（图片型 PDF）暂不支持。</p>}
 {importNote&&<p className="muted">{importNote}</p>}
 {pickerOpen&&<BankPicker subjectiveOnly={hasSubjective} onPick={qs=>{if(qs.some(q=>q.kind==='subjective')){if(!hasSubjective&&questions.some(q=>q.prompt.trim())){setImportNote('主观题须一题一任务。请先删除已填写的题目再选入。');return}onChange(qs)}else onChange([...questions,...qs]);setPickerOpen(false)}} onClose={()=>setPickerOpen(false)}/>}
 </section>
}
