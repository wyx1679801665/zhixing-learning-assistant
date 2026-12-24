import {useEffect,useState} from 'react';
import {api} from './api';
import {beginReading,clearReading,finishReading,readingSession} from './readingClock';

export function MaterialStudy({materialId,resourceId,skillName,onOpen,onSaved}:{materialId:string;resourceId:string;skillName:string;onOpen:()=>void;onSaved:()=>Promise<void>}){
 const [active,setActive]=useState(()=>!!readingSession(materialId));
 const [seconds,setSeconds]=useState(0),[note,setNote]=useState(''),[busy,setBusy]=useState(false),[error,setError]=useState('');
 useEffect(()=>{const timer=window.setInterval(()=>setSeconds(Math.floor(readingSession(materialId)?.seconds||0)),1000);return()=>window.clearInterval(timer)},[materialId]);
 function open(){try{beginReading(materialId,resourceId);setActive(true);setError('');onOpen()}catch(e){setError((e as Error).message)}}
 async function save(){
  setBusy(true);setError('');
  try{const measured=finishReading(materialId);await api('/learning/materials/'+materialId+'/study','POST',{session_id:measured.sessionId,minutes:measured.minutes,note});clearReading(materialId);setActive(false);setSeconds(0);setNote('');await onSaved()}
  catch(e){setError((e as Error).message)}finally{setBusy(false)}
 }
 return <div>
  <button type="button" onClick={open}>打开资料并开始计时</button>
  {active&&<><p>{skillName} 阅读已计时 {Math.floor(seconds/60)}分{seconds%60}秒；切换到其他浏览器标签时暂停。</p><label>学习笔记<input value={note} maxLength={1000} onChange={e=>setNote(e.target.value)}/></label><button type="button" disabled={busy} onClick={()=>void save()}>完成阅读并保存用时</button></>}
  {error&&<p role="alert">{error}</p>}
 </div>;
}
