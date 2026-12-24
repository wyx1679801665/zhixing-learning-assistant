export function DiagnosticCoverage({coverage}:{coverage:any}){
 if(!coverage||typeof coverage.required_skill_count!=='number')return null;
 return <aside role="status" aria-label="诊断知识点覆盖">
  <p><strong>知识点映射：{coverage.mapped_skill_count}/{coverage.required_skill_count} 项</strong> · {coverage.complete?'本卷已映射全部要求的知识点':'本卷未覆盖全部要求的知识点'}</p>
  {!coverage.target_version_matches&&<p>目标版本已变化，以上按当前目标范围对照；历史试卷和原成绩未改动。</p>}
  {!!coverage.missing_skills?.length&&<p>未测内容：{coverage.missing_skills.map((s:any)=>s.name).join('、')}。未测不等于零分或未掌握。</p>}
  {!!coverage.out_of_scope_question_count&&<p>有 {coverage.out_of_scope_question_count} 道题未映射到当前目标范围，需复核。</p>}
  <p className="footnote">映射数量不等于题目内容已通过审核；选择题仅提供相关理解证据，不能单独证明完整实操能力。</p>
 </aside>;
}
