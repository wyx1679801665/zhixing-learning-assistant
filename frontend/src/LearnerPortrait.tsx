import {useState} from 'react';

const dimensions=[
 ['mastery','知识理解'],['coverage','知识覆盖'],['goals','目标跟进'],
 ['tasks','任务完成'],['activity','学习活跃'],['punctuality','按时提交'],
] as const;
type Key=typeof dimensions[number][0];
type Portrait={grade?:number|null; scores:Record<Key,number|null>; evidence:Record<Key,string>; studied_courses?:string[]};
type Goal={id:string;title:string};
type Member={student_id:string;name:string;portrait?:Portrait;shared_portrait?:Portrait;learning_context?:{goals:Goal[]}};

function Radar({portrait}:{portrait:Portrait}){
 const point=(index:number,scale:number)=>{
  const angle=index*Math.PI/3-Math.PI/2;
  return [180+Math.cos(angle)*110*scale,145+Math.sin(angle)*110*scale];
 };
 const coords=(scale:number)=>dimensions.map((_,index)=>point(index,scale).join(',')).join(' ');
 const hasMissing=dimensions.some(([key])=>portrait.scores[key]===null);
 return <div className="portrait-layout">
  <div className="portrait-chart"><svg className="portrait-radar" viewBox="0 0 360 292" role="img" aria-label="六维学习雷达图，每项满分100，具体评分见旁边列表">
   {[.25,.5,.75,1].map(scale=><polygon key={scale} points={coords(scale)} className="portrait-grid"/>)}
   {dimensions.map(([key,label],index)=>{
    const [x,y]=point(index,1),[lx,ly]=point(index,1.17);
    return <g key={key}><line x1={180} y1={145} x2={x} y2={y} className="portrait-axis"/>
     <text x={lx} y={ly} textAnchor="middle" dominantBaseline="central">{label}</text>
    </g>
   })}
   <polygon className="portrait-fill" points={dimensions.map(([key],index)=>point(index,(portrait.scores[key]??0)/100).join(',')).join(' ')}/>
   {dimensions.map(([key],index)=>{
    const score=portrait.scores[key];
    if(score===null)return null;
    const [x,y]=point(index,score/100);
    return <circle key={key} className="portrait-point" cx={x} cy={y} r={4}><title>{score} / 100</title></circle>;
   })}
  </svg>{hasMissing&&<p className="muted portrait-chart-note">暂无数据的维度在图上收至中心，分数见列表。</p>}</div>
  <ul className="portrait-score-list">{dimensions.map(([key,label])=><li key={key}>
   <div><b>{label}</b><span>{portrait.scores[key]===null?'暂无数据':portrait.scores[key]+' / 100'}</span></div>
   <small>{portrait.evidence[key]}</small>
  </li>)}</ul>
 </div>
}

function PortraitDetails({portrait,goals}:{portrait:Portrait;goals:Goal[]}){
 return <div className="portrait-details">
  <section><h3>年级</h3><p>{portrait.grade?'大'+['一','二','三','四'][portrait.grade-1]:'未填写'}</p></section>
  <section><h3>已学习课程</h3>{portrait.studied_courses?.length?<ul>{portrait.studied_courses.map(name=><li key={name}>{name}</li>)}</ul>:<p>暂无课程学习证据</p>}</section>
  <section><h3>学习目标</h3>{goals.length?<ul>{goals.map(goal=><li key={goal.id}>{goal.title}</li>)}</ul>:<p>暂无目标</p>}</section>
 </div>
}

type ShareClass={id:string;name:string;portrait_shared?:number};
export function PersonalPortrait({portrait,goals,onGrade,classes,onShare}:{
 portrait:Portrait;goals:Goal[];onGrade:(grade:number|null)=>void;classes:ShareClass[];onShare:(id:string,enabled:boolean)=>void
}){
 return <section className="card" aria-label="个人画像">
  <h2>学习能力雷达</h2>
  <Radar portrait={portrait}/>
  <PortraitDetails portrait={portrait} goals={goals}/>
  <form className="actions portrait-grade" onSubmit={e=>{
   e.preventDefault();const grade=new FormData(e.currentTarget).get('grade');
   onGrade(grade?Number(grade):null);
  }}>
   <label>我的年级<select key={portrait.grade??0} name="grade" defaultValue={portrait.grade??''}>
    <option value="">未填写</option>{['大一','大二','大三','大四'].map((label,index)=><option key={label} value={index+1}>{label}</option>)}
   </select></label><button type="submit">保存年级</button>
  </form>
  {classes.length>0&&<details><summary>向班级共享画像分数</summary>
   <p className="muted">共享六维分数和统计依据。</p>
   <div className="actions">{classes.map(item=><label key={item.id}>
    <input type="checkbox" checked={!!item.portrait_shared} onChange={e=>onShare(item.id,e.target.checked)}/> {item.name}
   </label>)}</div>
  </details>}
 </section>
}

export function ClassPortrait({average,students}:{average:Portrait;students:Member[]}){
 const [selected,setSelected]=useState('');
 const member=students.find(student=>student.student_id===selected)
  ||students.find(student=>student.shared_portrait?.scores.mastery!=null||student.portrait?.scores.mastery!=null)
  ||students[0];
 const displayed=member?.shared_portrait||member?.portrait;
 return <>
  <section className="card" aria-label="班级平均画像">
   <h2>班级平均画像</h2>
   <p className="muted">{students.length} 位在班学生 · 每项平均分按有数据的学生计算。</p>
   {students.length?<Radar portrait={average}/>:<p>这个班还没有学生。可在上方切换到已有学生的班级。</p>}
  </section>
  <section className="card" aria-label="学生个人画像">
   <h2>学生个人画像</h2>
   {member?<><label className="field portrait-picker">选择学生<select value={member.student_id} onChange={e=>setSelected(e.target.value)}>
    {students.map(student=><option key={student.student_id} value={student.student_id}>{student.name}</option>)}
   </select></label>
   {displayed?<><Radar portrait={displayed}/>{member.portrait&&<PortraitDetails portrait={member.portrait} goals={member.learning_context?.goals||[]}/>}</>:<p>暂无该学生的画像。</p>}</>:<p>学生加入班级后，可在这里查看个人画像。</p>}
  </section>
 </>
}
