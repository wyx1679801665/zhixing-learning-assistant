import {useEffect,useState} from 'react';
import {api} from './api';
import {activeReading,beginReading,clearReading,finishReading,readingSession} from './readingClock';

export function ResourceStudy({resourceId}:{resourceId:string}){
 const key='resource:'+resourceId;
 const [seconds,setSeconds]=useState(0),[busy,setBusy]=useState(false),[error,setError]=useState('');
 const [linked,setLinked]=useState(false),[saved,setSaved]=useState(false);
 useEffect(()=>{
  const existing=activeReading();
  if(existing&&existing.materialId!==key){
   if(existing.resourceId===resourceId)setLinked(true);
   else setError('另一份资料的阅读尚未保存，请先返回并保存该记录');
   return;
  }
  try{beginReading(key,resourceId)}catch(e){setError((e as Error).message)}
  const timer=window.setInterval(()=>setSeconds(Math.floor(readingSession(key)?.seconds||0)),1000);
  return()=>window.clearInterval(timer);
 },[resourceId]);
 async function save(){setBusy(true);setError('');try{
  const measured=finishReading(key);
  await api('/resources/'+resourceId+'/study-events','POST',{session_id:measured.sessionId,minutes:measured.minutes,completed:true});
  clearReading(key);setSaved(true);
 }catch(e){setError((e as Error).message)}finally{setBusy(false)}}
 if(linked)return <p>这份资料的课程阅读正在计时，请返回课程知识点保存记录。</p>;
 return <div>{!saved&&<><p>本次阅读自动计时 {Math.floor(seconds/60)}分{seconds%60}秒；切换浏览器标签时暂停。</p><button type="button" disabled={busy} onClick={()=>void save()}>完成阅读并保存用时</button></>}{saved&&<p role="status">阅读用时已保存。</p>}{error&&<p role="alert">{error}</p>}</div>;
}
