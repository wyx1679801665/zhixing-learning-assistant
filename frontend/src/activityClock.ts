type Session={seconds:number;running:boolean;lastTick:number};
const prefix='zhixing-activity-clock:';
const mounted=new Set<string>();
function read(id:string):Session|null {try{return JSON.parse(localStorage.getItem(prefix+id)||'null')}catch{return null}}
function write(id:string,value:Session){localStorage.setItem(prefix+id,JSON.stringify(value))}
function tick(id:string){const value=read(id);if(!value||!value.running)return;
 const now=Date.now();if(document.visibilityState==='visible'&&mounted.has(id))value.seconds+=Math.max(0,Math.min(5,(now-value.lastTick)/1000));
 value.lastTick=now;write(id,value);
}
if(typeof window!=='undefined'){
 window.setInterval(()=>{for(const id of mounted)tick(id)},1000);
 document.addEventListener('visibilitychange',()=>{for(const id of mounted){const value=read(id);if(value){value.lastTick=Date.now();write(id,value)}}});
}
export function mountActivity(id:string){const value=read(id);if(value){value.lastTick=Date.now();if(id.startsWith('task:'))value.running=false;write(id,value)}mounted.add(id);return()=>{tick(id);mounted.delete(id)}}
export function activityState(id:string){tick(id);return read(id)}
export function startActivity(id:string){if(id.startsWith('task:'))for(const other of mounted)if(other!==id&&other.startsWith('task:'))pauseActivity(other);const old=read(id)||{seconds:0,running:false,lastTick:Date.now()};old.running=true;old.lastTick=Date.now();write(id,old)}
export function pauseActivity(id:string){tick(id);const value=read(id);if(value){value.running=false;write(id,value)}}
export function activityMinutes(id:string,base=0,max=1440){tick(id);const value=read(id);if(!value||value.seconds<1){if(base>0)return base;throw new Error('请先开始计时并完成本次学习')}return Math.min(max,base+Math.max(1,Math.ceil(value.seconds/60)))}
export function clearActivity(id:string){localStorage.removeItem(prefix+id)}
export function clearAllActivities(){for(const key of Object.keys(localStorage))if(key.startsWith(prefix))localStorage.removeItem(key);mounted.clear()}
