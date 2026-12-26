import {requestId} from './requestId';
type Reading = {materialId:string; resourceId:string; sessionId:string; seconds:number; lastTick:number};
const key='zhixing-active-reading';
let viewingResource:string|null=null;
function current():Reading|null {try{return JSON.parse(localStorage.getItem(key)||'null')}catch{return null}}
function save(value:Reading){localStorage.setItem(key,JSON.stringify(value))}
function tick(){
 const value=current();if(!value)return;
 const now=Date.now();
 if(document.visibilityState==='visible'&&viewingResource===value.resourceId)value.seconds+=Math.max(0,Math.min(5,(now-value.lastTick)/1000));
 value.lastTick=now;save(value);
}
if(typeof window!=='undefined'){
 window.setInterval(tick,1000);
 document.addEventListener('visibilitychange',()=>{const value=current();if(value){value.lastTick=Date.now();save(value)}});
}
export function readingSession(materialId:string){const value=current();return value?.materialId===materialId?value:null}
export function activeReading(){return current()}
export function setReadingResourceVisible(resourceId:string,visible:boolean){tick();viewingResource=visible?resourceId:null}
export function beginReading(materialId:string,resourceId:string){
 const old=current();if(old&&old.materialId!==materialId)throw new Error('请先保存当前资料的阅读记录');
 if(old)return old;
 const value={materialId,resourceId,sessionId:requestId(),seconds:0,lastTick:Date.now()};save(value);return value;
}
export function finishReading(materialId:string){tick();const value=readingSession(materialId);if(!value)throw new Error('请先打开资料开始计时');return {sessionId:value.sessionId,minutes:Math.min(1440,Math.max(1,Math.ceil(value.seconds/60))),seconds:Math.floor(value.seconds)}}
export function clearReading(materialId:string){if(readingSession(materialId))localStorage.removeItem(key)}
export function clearAllReading(){localStorage.removeItem(key);viewingResource=null}
