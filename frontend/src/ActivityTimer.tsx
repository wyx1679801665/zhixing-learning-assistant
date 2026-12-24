import {useEffect,useState} from 'react';
import {activityState,mountActivity,pauseActivity,startActivity} from './activityClock';

export function ActivityTimer({id,label='本次用时',baseMinutes=0,hint='（系统自动计时，仅统计本页面可见时长）'}:{id:string;label?:string;baseMinutes?:number;hint?:string}){
 const [seconds,setSeconds]=useState(0),[running,setRunning]=useState(false);
 useEffect(()=>{
  const unmount=mountActivity(id);
  const update=()=>{const value=activityState(id);setSeconds(Math.floor(value?.seconds||0));setRunning(!!value?.running)};
  update();const timer=window.setInterval(update,1000);
  return()=>{window.clearInterval(timer);unmount()};
 },[id]);
 return <div className="actions" aria-label={label}>
  <span>{label}{hint}：{Math.floor(seconds/60)}分{seconds%60}秒{baseMinutes>0&&`；此前已记录 ${baseMinutes} 分钟`}</span>
  {running?<button type="button" onClick={()=>{pauseActivity(id);setRunning(false)}}>暂停计时</button>
   :<button type="button" onClick={()=>{startActivity(id);setRunning(true)}}>{seconds?'继续计时':'开始计时'}</button>}
 </div>;
}
