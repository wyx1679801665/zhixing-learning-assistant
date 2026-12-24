import {useEffect,useState} from 'react';
import {api} from './api';
import {ActivityTimer} from './ActivityTimer';
import {activityMinutes,clearActivity} from './activityClock';

type DailyTime={date:string;timezone:string;minutes:number;version:number};
const endpoint='/learning-records/today-time';

export function StudyTime({studentId,onSaved}:{studentId:string;onSaved:()=>void}){
 const [record,setRecord]=useState<DailyTime|null>(null),[busy,setBusy]=useState(false);
 const [error,setError]=useState(''),[message,setMessage]=useState('');
 useEffect(()=>{let live=true;api<DailyTime>(endpoint).then(value=>{if(live)setRecord(value)}).catch(e=>{if(live)setError((e as Error).message)});return()=>{live=false}},[studentId]);
 const timerId=record?'today:'+studentId+':'+record.date:'';
 async function save(){if(!record||busy)return;setBusy(true);setError('');setMessage('');
  try{const minutes=activityMinutes(timerId,record.minutes);
   const saved=await api<DailyTime>(endpoint,'PUT',{date:record.date,version:record.version,minutes});
   clearActivity(timerId);setRecord(saved);setMessage('今日系统计时已保存。');onSaved();
  }catch(e){setError((e as Error).message)}finally{setBusy(false)}
 }
 return <section className="card" aria-label="今日学习时长">
  <h2>今日学习时长</h2>
  <p className="muted">课程阅读、测验和打卡的时长已自动统计，此处可累计其他学习时间。</p>
  {record&&<><ActivityTimer id={timerId} label="本页面学习用时" hint="（自动计时）" baseMinutes={record.minutes}/><p>{record.date} · 已保存 {record.minutes} 分钟</p><button className="primary" disabled={busy} onClick={()=>void save()}>保存系统计时</button></>}
  {message&&<p role="status">{message}</p>}
  {error&&<div role="alert">{error} <button type="button" disabled={busy} onClick={()=>void api<DailyTime>(endpoint).then(value=>{setRecord(value);setError('')}).catch(e=>setError((e as Error).message))}>重新读取记录</button></div>}
 </section>;
}
