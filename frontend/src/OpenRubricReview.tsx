import {useEffect,useState,ReactNode} from 'react';
import {api,parse} from './api';
export function OpenRubricReview({attemptId,children,onSaved}:{attemptId:string;children:ReactNode;onSaved?:()=>Promise<void>}){
 const [data,setData]=useState<any>(null),[marks,setMarks]=useState<Record<string,{score:string;evidence:string}>>({}),[message,setMessage]=useState(''),[busy,setBusy]=useState(false);
 async function load(){setData(await api('/teacher/submissions/'+attemptId+'/open-rubric-review'))}
 useEffect(()=>{setData(null);setMarks({});setMessage('');void load().catch(e=>setMessage(e.message))},[attemptId]);
 if(data?.mode==='legacy')return <>{children}</>;
 return <section><h3>分维度复核</h3>{data?.mode==='disabled'&&<p>功能未启用，不能退回旧总分入口。</p>}
 {data?.mode==='dimensions'&&<form onSubmit={async e=>{e.preventDefault();setBusy(true);setMessage('');try{await api('/teacher/submissions/'+attemptId+'/open-rubric-review','POST',{expected_version:data.latest?.version||0,marks:Object.fromEntries(Object.entries(marks).map(([k,v])=>[k,{score:v.score,evidence:v.evidence}]))});setMarks({});setMessage('评分记录已保存，尚未进入掌握度');try{await load();await onSaved?.()}catch(syncError){setMessage('评分已保存，但页面同步失败，请刷新后核对最新版本：'+(syncError as Error).message)}}catch(e){setMessage((e as Error).message)}finally{setBusy(false)}}}>
 <p>评分版本 {data.rubric.version} · 当前复核版本 {data.latest?.version||0} · 不自动更新掌握度</p>
 {data.latest&&(()=>{const result=parse(data.latest.result);return <section><h4>最近复核结果</h4><p>得分 {result.earned} / {result.maximum} · 尚未更新掌握度</p>{Object.entries(result.marks).map(([key,value])=>{const mark=value as {score:string|number;evidence:string};return <p key={key}><strong>{key}：{mark.score}</strong><br/>{mark.evidence}</p>})}</section>})()}
 {Object.entries(data.rubric.dimensions).map(([key,max])=><fieldset key={key}><legend>{key} / {String(max)}</legend><label>分值<input required type="number" min={0} max={Number(max)} step="any" disabled={busy} value={marks[key]?.score||''} onChange={e=>setMarks({...marks,[key]:{score:e.target.value,evidence:marks[key]?.evidence||''}})}/></label><label>本维度依据<textarea required disabled={busy} value={marks[key]?.evidence||''} onChange={e=>setMarks({...marks,[key]:{score:marks[key]?.score||'',evidence:e.target.value}})}/></label></fieldset>)}
 <button disabled={busy||Object.keys(marks).length!==Object.keys(data.rubric.dimensions).length}>保存复核版本（不更新掌握度）</button></form>}{message&&<p role="status">{message}</p>}</section>
}
