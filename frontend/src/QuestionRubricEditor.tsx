import {AdditionalSkillPicker,SkillName} from './AdditionalSkillPicker';

export type RubricDimension={name:string;maximum:number;skills:string[]};
export function QuestionRubricEditor({primary,additional,dimensions,onChange}:{primary:string;additional:string[];dimensions:RubricDimension[];onChange:(additional:string[],dimensions:RubricDimension[])=>void}){
 const scope=[primary,...additional].filter(Boolean);
 const update=(i:number,patch:Partial<RubricDimension>)=>onChange(additional,dimensions.map((d,j)=>j===i?{...d,...patch}:d));
 return <section>
  <AdditionalSkillPicker primary={primary} value={additional} onChange={ids=>{const keep=[primary,...ids];onChange(ids,dimensions.map(d=>({...d,skills:d.skills.filter(id=>keep.includes(id))})))}}/>
  <fieldset><legend>题目评分维度与知识点映射</legend>
   <p className="footnote">每个考查知识点至少映射一个维度；表达等通用维度可不绑定。保存任务后，还需将评分标准送管理员审核，评分仅作为成绩。</p>
   {dimensions.map((d,i)=><fieldset key={i}><legend>维度 {i+1}</legend>
    <label>维度名称<input required maxLength={80} value={d.name} onChange={e=>update(i,{name:e.target.value})}/></label>
    <label>满分<input required type="number" min={1} max={100} value={d.maximum} onChange={e=>update(i,{maximum:Number(e.target.value)})}/></label>
    {scope.map(id=><label key={id}><input type="checkbox" checked={d.skills.includes(id)} onChange={e=>update(i,{skills:e.target.checked?[...d.skills,id]:d.skills.filter(s=>s!==id)})}/><SkillName id={id}/></label>)}
    <button type="button" onClick={()=>onChange(additional,dimensions.filter((_,j)=>j!==i))}>删除维度</button>
   </fieldset>)}
   <button type="button" disabled={dimensions.length>=7} onClick={()=>onChange(additional,[...dimensions,{name:'',maximum:5,skills:[]}])}>添加评分维度</button>
   <p>总分：{dimensions.reduce((sum,d)=>sum+d.maximum,0)} 分</p>
  </fieldset>
 </section>;
}
