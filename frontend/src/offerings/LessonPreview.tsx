import {useState} from 'react'
import {Checked, lessons, overview} from './schoolTools'
import {Materials} from './SchoolReview'
import {Companion} from './Companion'

export function LessonPreview({data, initial=0}:{data:Checked,initial?:number}){
 const d=data.snapshot, rows=lessons(d)
 const [index,select]=useState(rows[initial]?initial:0)
 const lesson=rows[index]?.lesson
 const count=data.practice && lesson?.skill_ids.length ? lesson.skill_ids.reduce((n,k)=>n+(data.practice?.[k]||0),0):undefined
 return <>
  <h2>{d.title}</h2><p>{overview(d)}</p>
  <small>只读预览 · 视频入口数量不代表实际播放结果</small>
  {lesson ? <div className="sg-reader">
   <div className="sg-directory">{rows.map(({chapter,lesson:l,li},i)=>
    <div key={i}>{li===0&&<h4>{chapter}</h4>}
    <button aria-pressed={index===i} onClick={()=>select(i)}>{i+1}. {l.title} {l.companion?.video||l.videos?.length?'▶':''}</button></div>)}</div>
   <div key={index} className="sg-reading">
    <small>第 {index+1} 课时 · {count===undefined?'暂无练习统计':'关联知识点练习 '+count+' 题'}</small>
    {lesson.companion ? <Companion item={lesson.companion} feedback={false}/> : <h3>{lesson.title}</h3>}
    <h4>原始资料与拓展阅读</h4><Materials lesson={lesson}/>
    {!lesson.resources.length&&!lesson.public_links?.length&&!lesson.videos?.length&&<p>本节暂无其他资料</p>}
   </div>
  </div>:<p>暂无课时</p>}
 </>
}
