import {useEffect,useRef,useState} from 'react';
import {api} from './api';

type Skill={id:string;name:string;course?:string;courses?:{id:string;name:string;chapters:{id:string;name:string}[]}[]};

/** 知识点搜索选择器：边输入边匹配课程目录中的真实知识点，点选后只保存知识点 id。 */
export function SkillPicker({value,onChange,required,placeholder,ariaLabel}:{value:string;onChange:(id:string)=>void;required?:boolean;placeholder?:string;ariaLabel?:string}){
 const [text,setText]=useState('');
 const [options,setOptions]=useState<Skill[]>([]);
 const [open,setOpen]=useState(false);
 const [searched,setSearched]=useState(false);
 const [selected,setSelected]=useState<Skill>();
 const [loading,setLoading]=useState(false),[error,setError]=useState('');
 const display=useRef('');           // 当前已选知识点的显示文本，用于失焦还原
 const timer=useRef<ReturnType<typeof setTimeout>|null>(null);
 const request=useRef(0);
 useEffect(()=>()=>{if(timer.current)clearTimeout(timer.current);request.current++},[]);

 // 外部 value 变化时（编辑已有题目等）反查显示名
 useEffect(()=>{
  let live=true;
  setSelected(undefined);
  if(!value){display.current='';setText('');return}
  api<{skills:Skill[]}>('/curriculum/skills/search?q='+encodeURIComponent(value))
   .then(r=>{if(!live)return;const hit=r.skills.find(s=>s.id===value);setSelected(hit);display.current=hit?hit.name:value;setText(display.current)})
   .catch(()=>{if(live){display.current=value;setText(value)}});
  return()=>{live=false};
 },[value]);

 function search(q:string){
  if(timer.current)clearTimeout(timer.current);
  const id=++request.current;
  setLoading(true);setError('');setOptions([]);setSearched(false);
  timer.current=setTimeout(()=>{
   api<{skills:Skill[]}>('/curriculum/skills/search?q='+encodeURIComponent(q))
    .then(r=>{if(id===request.current){setOptions(r.skills);setSearched(true)}})
    .catch(()=>{if(id===request.current)setError('知识点搜索暂不可用，请重新输入重试')})
    .finally(()=>{if(id===request.current)setLoading(false)});
  },200);
 }

 function select(s:Skill){
  setSelected(s);
  display.current=s.name;
  setText(s.name);
  setOpen(false);
  onChange(s.id);
 }
 function placement(s:Skill){
  return s.courses?.length?s.courses.map(c=><span className="skillpicker-placement" key={c.id}>{c.name} · {c.chapters.length?c.chapters.map(ch=>ch.name).join('、'):'未分章'}</span>):s.course?<span className="skillpicker-placement">{s.course} · 章节归属待完善</span>:null;
 }

 function blur(){
  // 未点选则还原为已选值，保证只关联真实知识点
  setOpen(false);
  setText(display.current);
 }

 return <div className="skillpicker">
  <input value={text} required={required&&!value} placeholder={placeholder||'输入知识点、课程或章节名称'} aria-label={ariaLabel||'知识点'}
   autoComplete="off"
   onFocus={e=>{setOpen(true);search(e.target.value)}}
   onChange={e=>{setText(e.target.value);setOpen(true);search(e.target.value)}}
   onKeyDown={e=>{
    if(e.key==='Enter'){e.preventDefault();if(open&&options.length)select(options[0])}
    if(e.key==='Escape'){setOpen(false);setText(display.current)}
   }}
   onBlur={blur}/>
  {open&&<ul className="skillpicker-list">
   {loading&&<li className="muted">正在匹配知识点…</li>}
   {error&&<li role="alert" className="muted">{error}</li>}
   {options.map(s=><li key={s.id}>
    <button type="button" onMouseDown={e=>e.preventDefault()} onClick={()=>select(s)}><strong>{s.name}</strong>{placement(s)}</button>
   </li>)}
   {searched&&!options.length&&<li className="muted">没有匹配的知识点，请换个关键字</li>}
  </ul>}
  {!open&&selected&&<small className="muted">{placement(selected)}</small>}
 </div>;
}
