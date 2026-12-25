import { useEffect, useState } from 'react';
import { api } from '../api';
import { LearningTutor } from '../LearningTutor';
import { LearningReplanning } from '../LearningReplanning';
import { Guide, Goal, Paper, Question, papers, phases, suggestPath } from './guide';
import { LessonQuiz } from './LessonQuiz';
import { root } from './model';
import './study-guide.css';

const tabs = { materials: '课时资料', quiz: '随堂测验', tutor: 'AI 答疑', plan: '学习规划' };
const actions = { study: '继续学习', verify: '尚未测验', review: '优先复习' };

export function StudyGuide({
  materials,
  dateRef,
  timeRef,
  total,
  done,
  oid,
  lid,
  title,
  videoPoint,
  agenda,
  completed,
  onMove,
  markDirty,
}: {
  materials: React.ReactNode;
  dateRef: React.RefCallback<HTMLDivElement>;
  timeRef: React.RefCallback<HTMLDivElement>;
  total: number;
  done: number;
  oid: string;
  lid: string;
  title: string;
  videoPoint: string;
  agenda: (import('./VideoDesk').Video & { lid: string })[];
  completed: number;
  markDirty: (value: boolean) => void;
  onMove: (id: string) => void;
}) {
  const path = root + '/' + oid + '/lessons/' + lid + '/study-guide';
  const [data, setData] = useState<Guide>(),
    [tab, switchTo] = useState<keyof typeof tabs>('materials');
  const [initialPhase, selectPhase] = useState<'practice' | 'diagnostic'>('practice');
  const [paper, setPaper] = useState<Paper>(),
    [target, focus] = useState<Question>();
  const [goalId, choose] = useState(''),
    [version, reload] = useState(0);
  const [busy, wait] = useState(false),
    [error, fail] = useState(''),
    [note, msg] = useState('');

  const [dirty, setDirty] = useState(false);
  function mark(value: boolean) {
    setDirty(value);
    markDirty(value);
  }
  useEffect(() => {
    if (!dirty) return;
    const warn = (e: BeforeUnloadEvent) => {
      e.preventDefault();
      e.returnValue = true;
    };
    window.addEventListener('beforeunload', warn);
    return () => window.removeEventListener('beforeunload', warn);
  }, [dirty]);
  useEffect(() => {
    let live = true;
    api<Guide>(path)
      .then((d) => {
        if (live) {
          setData(d);
        }
      })
      .catch((e) => {
        if (live) fail(e.message);
      });
    return () => {
      live = false;
    };
  }, [path, completed]);
  async function refresh() {
    const next = await api<Guide>(path);
    setData(next);
    return next;
  }
  async function run(fn: () => Promise<void>) {
    if (busy) return;
    wait(true);
    fail('');
    msg('');
    try {
      await fn();
    } catch (e) {
      fail((e as Error).message);
    } finally {
      wait(false);
    }
  }
  async function open(id: string) {
    const p = await api<Paper>(papers + '/' + id);
    if (
      !data ||
      p.course_id !== data.course_id ||
      p.questions.some((q) => !data.skills.some((s) => s.id === q.skill_id))
    )
      throw Error('试卷与当前课时范围不符，请刷新');
    setPaper(p);
    focus(undefined);
    mark(false);
  }
  function plan(id?: string) {
    choose(id || data?.goals.find((g) => g.assessment_id === paper?.id)?.id || '');
    switchTo('plan');
  }
  async function generate(id: string, prefix: string) {
    try {
      msg(prefix + (await suggestPath(id)));
    } catch (e) {
      fail(prefix + '候选路径请求失败，可在下方重试。' + (e as Error).message);
    }
    reload((n) => n + 1);
  }
  async function afterSubmit(id: string, g?: Goal) {
    mark(false);
    msg('已交卷。如刷新失败，可从相关测验记录查看结果。');
    await open(id);
    await refresh();
    msg('已交卷，复习建议已更新。');
    if (g) {
      plan(g.id);
      await generate(g.id, '已交卷。');
    }
  }
  const linked = !!data?.skills.length;
  const goals = data?.goals.filter((g) => g.status !== 'archived') || [];
  const goal = goals.find((g) => g.id === goalId) || goals[0];
  const tutorSkills = data?.skills.filter((s) => !s.pending && s.local) || [];
  const diagnostics =
    data?.history.filter(
      (a) =>
        a.phase === 'diagnostic' &&
        a.status === 'submitted' &&
        a.valid &&
        !data.goals.some((g) => g.assessment_id === a.id),
    ) || [];
  return (
    <section className="card og" aria-label="课时学习助手">
      <nav className="study-tabs" aria-label="学习工具">
        {(Object.keys(tabs) as (keyof typeof tabs)[]).map((k) => (
          <button
            key={k}
            disabled={busy}
            aria-pressed={tab === k}
            onClick={() => {
              switchTo(k);
              if (k === 'quiz' && tab !== 'quiz' && !paper)
                run(async () => {
                  await refresh();
                });
            }}
          >
            {tabs[k]}
          </button>
        ))}
      </nav>
      <div hidden={tab !== 'materials'}>{materials}</div>
      <div hidden={tab !== 'plan'}>
        <h3>我的学习计划</h3>
        <p>
          必学课时已完成 {done}/{total} · 剩余 {Math.max(0, total - done)} 节
        </p>
        <div ref={dateRef} />
      </div>
      <div hidden={tab !== 'tutor' || !tutorSkills.length || !!target} ref={timeRef} />
      <div hidden={tab === 'materials'} className="study-panel">
        {error && (
          <p className="error" role="alert">
            {error}
          </p>
        )}
        {note && (
          <p role="status" className="notice">
            {note}
          </p>
        )}
        {!data ? (
          !error && <p>正在加载学习建议…</p>
        ) : (
          <>
            {!linked && (tab === 'quiz' || tab === 'tutor') && (
              <p>本节暂未关联知识点，暂不能测验或答疑。可继续学习资料或查看学习规划。</p>
            )}
            {linked && tab === 'quiz' && !paper && (
              <>
                {data.skills.slice(0, 3).map((s) => (
                  <p key={s.id}>
                    <strong>{s.name}</strong>
                    {s.latest && (
                      <span>
                        {' '}
                        · 上次答对 {s.latest.correct_count}/{s.latest.total_count} 题
                        {s.latest.correct_count < s.latest.total_count ? '，建议再练习' : ''}
                      </span>
                    )}
                  </p>
                ))}
                {data.skills.length > 3 && (
                  <small>共 {data.skills.length} 个知识点，可在自定义练习中选择。</small>
                )}
              </>
            )}
            {linked && (tab === 'quiz' || paper) && (
              <div hidden={tab !== 'quiz'}>
                <LessonQuiz
                  key={(paper?.id || 'new') + ':' + (paper?.status || 'none')}
                  initialPhase={initialPhase}
                  data={data}
                  paper={paper}
                  busy={busy}
                  run={run}
                  open={open}
                  refresh={refresh}
                  mark={mark}
                  savedAnswers={(answers) =>
                    setPaper((p) => (p ? { ...p, draft_answers: answers } : p))
                  }
                  explain={(q) => {
                    focus(q);
                    switchTo('tutor');
                  }}
                  plan={plan}
                  afterSubmit={afterSubmit}
                />
              </div>
            )}
            {tab === 'tutor' && linked && data.course_id && (
              <>
                <p>本节 · {title}。默认根据课程资料提供本地辅导，云端答疑需另行同意。</p>
                {target && !tutorSkills.some((s) => s.id === target.skill_id) ? (
                  <p>
                    此题暂不可辅导，请先交卷并检查对应知识点正文。
                    <button onClick={() => focus(undefined)}>返回知识点提问</button>
                  </p>
                ) : tutorSkills.length ? (
                  <LearningTutor
                    key={tutorSkills.map((s) => s.id).join(',') + ':' + (target?.id || '')}
                    quickPrompts
                    videoPoint={videoPoint ? title + ' / ' + videoPoint : ''}
                    courseId={data.course_id}
                    skills={tutorSkills}
                    target={
                      target
                        ? { item_id: target.id, skill_id: target.skill_id, prompt: target.prompt }
                        : null
                    }
                    onClear={() => focus(undefined)}
                    assessmentPending={false}
                  />
                ) : (
                  <p>暂无可辅导知识点。请先提交相关测验，若仍不可用，请联系教师补充资料。</p>
                )}
              </>
            )}
            {tab === 'plan' && (
              <>
                {!!agenda.length && (
                  <>
                    <h4>本课程视频计划</h4>
                    {agenda.map((v) => (
                      <p key={v.id}>
                        {v.progress?.planned_date} ·{' '}
                        {v.progress?.completion_type
                          ? '✓ 已学'
                          : v.progress?.started
                            ? '学习中'
                            : '待观看'}{' '}
                        · {v.title}{' '}
                        {v.duration_seconds > 0
                          ? '约 ' + Math.ceil(v.duration_seconds / 60) + ' 分钟'
                          : ''}{' '}
                        <button onClick={() => onMove(v.lid)}>进入课时</button>
                      </p>
                    ))}
                  </>
                )}
                <div className="oc-row">
                  {goal && (
                    <button
                      onClick={() =>
                        document.getElementById('study-goal')?.scrollIntoView({ block: 'center' })
                      }
                    >
                      查看已有计划
                    </button>
                  )}
                  {!goal && <a href="#goal">查看已有计划</a>}
                  {linked && !data.project_mode && !diagnostics.length && !goal && (
                    <button
                      className="primary"
                      disabled={busy}
                      onClick={() => {
                        if (!paper || paper.status === 'submitted') {
                          setPaper(undefined);
                          selectPhase('diagnostic');
                        }
                        switchTo('quiz');
                      }}
                    >
                      制定学习计划 · 先做初测
                    </button>
                  )}
                  {!!diagnostics.length && (
                    <button
                      onClick={() =>
                        document.getElementById('study-goal')?.scrollIntoView({ block: 'center' })
                      }
                    >
                      制定学习计划
                    </button>
                  )}
                </div>
                <h4>下一步建议</h4>
                <p>
                  优先复习最近一次测验中有错题的知识点，再学习未完成的必学课时。课时完成和知识掌握分别记录。
                </p>
                {data.suggestions.length === 0 && <p>暂无待学习或复习项，可回看讲义或自主选学。</p>}
                {data.suggestions.map((r) => (
                  <div className="og-next" key={r.lesson_id}>
                    <div>
                      <span className="oc-tag">{actions[r.action]}</span> {r.chapter} / {r.title}
                      {!r.required && ' · 选学'}
                      {r.weak.length > 0 && <p>最近有错题 · {r.weak.join('、')}</p>}
                    </div>
                    {r.lesson_id === lid ? (
                      linked ? (
                        <button onClick={() => switchTo('quiz')}>本节测验</button>
                      ) : (
                        <small>当前课时</small>
                      )
                    ) : (
                      <button
                        disabled={busy}
                        onClick={() => {
                          onMove(r.lesson_id);
                        }}
                      >
                        前往课时
                      </button>
                    )}
                  </div>
                ))}
                {data.project_mode ? (
                  <p>项目课需按教师量规验收，不能以辅助练习生成诊断目标。</p>
                ) : (
                  linked && (
                    <>
                      <h4 id="study-goal">个人学习路径</h4>
                      <p>
                        用已交卷的初测创建个人目标，系统会纳入相关测验证据与必要先修。生成结果需确认后才会替换当前路径。
                      </p>
                      {!!diagnostics.length && (
                        <form
                          className="og-goal"
                          key={paper?.id}
                          onSubmit={(e) => {
                            e.preventDefault();
                            const form = new FormData(e.currentTarget);
                            run(async () => {
                              const r = await api(
                                '/learning/courses/' + data.course_id + '/goals',
                                'POST',
                                {
                                  assessment_id: form.get('exam'),
                                  title: form.get('title'),
                                  due_date: form.get('due'),
                                  weekly_minutes: Number(form.get('minutes')),
                                },
                              );
                              msg('目标已保存，可到目标与诊断查看。');
                              await refresh();
                              choose(r.id);
                              if (!r.already_created) await generate(r.id, '目标已保存。');
                            });
                          }}
                        >
                          <label>
                            初测试卷
                            <select
                              name="exam"
                              defaultValue={
                                diagnostics.some((a) => a.id === paper?.id)
                                  ? paper?.id
                                  : diagnostics[0].id
                              }
                            >
                              {diagnostics.map((a) => (
                                <option value={a.id} key={a.id}>
                                  {new Date(a.created_at).toLocaleString()} · {a.score?.toFixed(1)}{' '}
                                  分 ·{' '}
                                  {a.skill_ids
                                    .map((id) => data.skills.find((s) => s.id === id)?.name)
                                    .join('、')}
                                </option>
                              ))}
                            </select>
                          </label>
                          <label>
                            目标名称
                            <input
                              name="title"
                              defaultValue={title.slice(0, 190) + ' · 课时补强'}
                              maxLength={200}
                              required
                            />
                          </label>
                          <label>
                            截止日期
                            <input type="date" name="due" required />
                          </label>
                          <label>
                            每周分钟
                            <input
                              type="number"
                              name="minutes"
                              defaultValue={180}
                              min={1}
                              max={10080}
                              required
                            />
                          </label>
                          <button disabled={busy} className="primary">
                            创建目标并生成本地候选路径
                          </button>
                        </form>
                      )}
                      {!goals.length && !diagnostics.length && (
                        <p>
                          在随堂测验的「自定义练习」中选择初测，交卷后即可创建计划。已有目标可从
                          <a href="#goal">目标与诊断</a>
                          查看。
                        </p>
                      )}
                      {goal && (
                        <>
                          <label className="field">
                            关联的学习目标
                            <select value={goal.id} onChange={(e) => choose(e.target.value)}>
                              {goals.map((g) => (
                                <option value={g.id} key={g.id}>
                                  {g.title} · 每周 {g.weekly_minutes} 分钟 · {g.due_date}
                                </option>
                              ))}
                            </select>
                          </label>
                          <p>
                            保存首次路径后可开启自动重规划。开启后，系统按所选引擎检查新测验证据、学习用时和预算变化，生成候选供你确认。
                          </p>
                          <LearningReplanning
                            key={goal.id + ':' + version}
                            goalId={goal.id}
                            archived={false}
                          />
                        </>
                      )}
                    </>
                  )
                )}
              </>
            )}
          </>
        )}
        {tab === 'quiz' && linked && data && (
          <details className="study-mastery">
            <summary>查看掌握情况</summary>
            {data.skills.map((s) => (
              <p key={s.id}>
                {s.name} ·{' '}
                {s.latest
                  ? phases[s.latest.phase] +
                    ' · 掌握情况（估算）' +
                    Math.round(s.latest.probability * 100) +
                    '%'
                  : '暂无测验记录'}
              </p>
            ))}
            <small>估算值仅供复习参考，不计入考试成绩。</small>
          </details>
        )}
        <button
          className="study-refresh"
          disabled={busy}
          onClick={() =>
            run(async () => {
              await refresh();
              reload((n) => n + 1);
            })
          }
        >
          刷新学习状态
        </button>
      </div>
    </section>
  );
}
