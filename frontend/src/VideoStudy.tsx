import mooc from '../../docs/curriculum/mooc-course-links.json';
import {useState} from 'react';
import {CourseLinks, type Entry} from './CourseLinks';

export function matchedCourses(courseId:string, provided:Entry[]=[]):Entry[]{
  const unique=new Map<string,Entry>();
  for(const item of mooc.courses){
    if(item.course_id===courseId) unique.set(item.url,{...item,platform:'中国大学 MOOC',checked_at:item.checked_at||mooc.checked_at});
  }
  for(const link of provided){
    if(!/^https:\/\//i.test(link.url)) continue;
    unique.set(link.url,link);
  }
  return [...unique.values()];
}

export function RelatedMooc({courseId,existing=[],editor=false}:{courseId?:string|null;existing?:{url:string}[];editor?:boolean}){
  if(!courseId)return null;
  const links=matchedCourses(courseId).filter(c=>!existing.some(e=>e.url===c.url));
  if(!links.length)return null;
  return <details key={courseId} className="course-chapter">
    <summary>拓展学习 · 中国大学 MOOC（{links.length}）</summary>
    <p>{editor?'由关联课程自动匹配，学生可在课时资料中查看。':'请在原站按本节主题选择视频。'}选学，不计入必修进度。</p>
    <CourseLinks links={links}/>
  </details>;
}

type Chapter={id:string;title:string;skill_ids:string[]};
type Skill={id:string;name:string};
type Props={
  courseId:string; links:Entry[]; name:string; chapters:Chapter[]; skills:Skill[];
  available:Skill[]; student:boolean; ready:boolean; onPractice:(ids:string[])=>void;
};

export function VideoStudy({courseId,links:provided,name,chapters,skills,available,student,ready,onPractice}:Props){
  const links=matchedCourses(courseId,provided);
  const [selected,setSelected]=useState('');
  const chapter=chapters.find(c=>c.id===selected) || chapters[0];
  const topics=chapter ? skills.filter(s=>chapter.skill_ids.includes(s.id)) : skills;
  const ids=topics.filter(t=>available.some(s=>s.id===t.id)).map(t=>t.id);
  const range=ids.slice(0,30);
  const search='https://www.icourse163.org/search.htm?search='+encodeURIComponent(name);
  return <details className="course-chapter">
    <summary>章节视频与随堂练习 · 中国大学 MOOC</summary>
    {chapter && <label>知行章节 <select value={chapter.id} onChange={e=>setSelected(e.target.value)}>
      {chapters.map((c,i)=><option key={c.id} value={c.id}>{i+1}. {c.title}</option>)}
    </select></label>}
    <p>{chapter?'本节知识点':'课程知识点'}　{topics.map(t=>t.name).join('、') || '暂无关联知识点'}</p>
    {links.length>0 ? <>
      <p>按上方知识点在原站目录选择视频。切换知行章节不会自动切换原站播放器。</p>
      <CourseLinks links={links}/>
    </> : <p>尚未匹配课程主页。<a href={search} target="_blank" rel="noopener noreferrer">在中国大学 MOOC 搜索本课程 ↗</a></p>}
    {student && <section aria-label="随堂练习">
      <h4>随堂练习 · 知行题库</h4>
      {!ready ? <p>暂未取得可用题量，请检查测验设置或刷新课程。</p> : <>
        <p>按当前测验设置，{ids.length} / {topics.length} 个知识点题量充足。{ids.length>30?'本次选入前 30 个，可在下方调整。':'仅选入有足够正式题目的知识点。'}</p>
        <button type="button" disabled={!ids.length} onClick={()=>onPractice(range)}>用本节知识点替换已选范围并前往测验</button>
      </>}
    </section>}
  </details>;
}
