import { useEffect, useState } from 'react';
import { api } from '../api';
import { Guide, Goal, Paper, Answers, Phase, Question, phases, papers } from './guide';

type Props = {
  initialPhase: Phase;
  mark: (value: boolean) => void;
  savedAnswers: (a: Answers) => void;
  data: Guide;
  paper?: Paper;
  busy: boolean;
  run: (f: () => Promise<void>) => void;
  open: (id: string) => Promise<void>;
  refresh: () => Promise<Guide>;
  explain: (q: Question) => void;
  plan: (id?: string) => void;
  afterSubmit: (id: string, goal?: Goal) => Promise<void>;
};

export function LessonQuiz({
  initialPhase,
  mark,
  savedAnswers,
  data,
  paper,
  busy,
  run,
  open,
  refresh,
  explain,
  plan,
  afterSubmit,
}: Props) {
  const [custom, expand] = useState(false);
  const [phase, selectPhase] = useState<Phase>(initialPhase);
  const [count, setCount] = useState(1),
    [selected, select] = useState<string[]>([]);
  const [counts, setCounts] = useState<Record<string, number>>(),
    [error, fail] = useState('');
  const [answers, answer] = useState<Answers>(paper?.draft_answers || {}),
    [saved, setSaved] = useState(true);
  const [goalId, choose] = useState('');
  const [retry, again] = useState(0);
  const choices = phase === 'diagnostic' ? 'choice' : 'all';
  useEffect(() => {
    let live = true;
    setCounts(undefined);
    fail('');
    api(
      '/learning/courses/' +
        data.course_id +
        '/assessment-readiness?phase=' +
        phase +
        '&kind=' +
        choices,
    )
      .then((r) => {
        if (!live) return;
        const available: Record<string, number> = Object.fromEntries(
          r.skills.map((s: { id: string; available_count: number }) => [s.id, s.available_count]),
        );
        setCounts(available);
        select(
          data.skills
            .filter((s) => available[s.id] >= count && !s.pending)
            .slice(0, 30)
            .map((s) => s.id),
        );
      })
      .catch((e) => {
        if (live) fail(e.message);
      });
    return () => {
      live = false;
    };
  }, [phase, choices, count, data, retry]);
  const relevant = data.goals.filter(
    (g) =>
      g.status !== 'archived' && paper?.questions.some((q) => g.skill_ids.includes(q.skill_id)),
  );
  const matching = relevant.filter((g) => !g.auto_enabled);
  const submitted = paper?.status === 'submitted';
  const unavailable = data.history.find((a) => a.id === paper?.id)?.valid === false;
  const canSwitch = () => saved || confirm('当前作答尚未暂存，确认更换试卷？');
  const set = (id: string, value: string | number) => {
    answer((old) => ({ ...old, [id]: value }));
    setSaved(false);
    mark(true);
  };
  const pending = data.history.filter((a) => a.status === 'open');
  return (
    <div>
      {pending.length > 0 && (
        <div className="notice">
          有 {pending.length} 份未交卷测验，请先恢复作答。
          {pending.map((a) => (
            <button
              disabled={busy || paper?.id === a.id}
              key={a.id}
              onClick={() => {
                if (a.id !== paper?.id && canSwitch()) run(() => open(a.id));
              }}
            >
              恢复{phases[a.phase]} · {new Date(a.created_at).toLocaleString()}
            </button>
          ))}
        </div>
      )}
      {data.skills.some((s) => s.pending && !pending.some((a) => a.skill_ids.includes(s.id))) && (
        <p>
          存在跨课时未交卷试卷，请到<a href="#resources">课程知识库</a>打开对应课程继续作答。
        </p>
      )}
      {data.project_mode && <p>项目课仅提供辅助练习，项目评价沿用教师量规。</p>}
      {error ? (
        <p className="error">
          {error} <button onClick={() => again(retry + 1)}>重试</button>
        </p>
      ) : !counts ? (
        <p>正在核对题库…</p>
      ) : (
        <>
          <details
            className="study-options"
            open={custom}
            onToggle={(e) => expand(e.currentTarget.open)}
          >
            <summary>自定义练习</summary>
            <div className="oc-row">
              <label>
                测验类型{' '}
                <select
                  disabled={busy}
                  value={phase}
                  onChange={(e) => selectPhase(e.target.value as Phase)}
                >
                  <option value="practice">练习</option>
                  {!data.project_mode && (
                    <>
                      <option value="diagnostic">初测</option>
                      <option value="retest">重测</option>
                    </>
                  )}
                </select>
              </label>
              <label>
                每个知识点的题数{' '}
                <select value={count} onChange={(e) => setCount(Number(e.target.value))}>
                  {[1, 2, 3, 4, 5].map((n) => (
                    <option key={n}>{n}</option>
                  ))}
                </select>
              </label>
            </div>
            <p>
              {phase === 'diagnostic'
                ? '初测使用选择题，提交后可以创建学习目标。'
                : phase === 'retest'
                  ? '重测排除已见题。'
                  : '练习支持选择题和填空题。'}{' '}
              可选最多 30 个知识点。
            </p>
            {data.skills.map((s) => (
              <label key={s.id} className="oc-check">
                <input
                  type="checkbox"
                  checked={selected.includes(s.id)}
                  disabled={
                    busy ||
                    s.pending ||
                    !(counts[s.id] >= count) ||
                    (!selected.includes(s.id) && selected.length >= 30)
                  }
                  onChange={(e) =>
                    select(
                      e.target.checked ? [...selected, s.id] : selected.filter((id) => id !== s.id),
                    )
                  }
                />
                {s.name} · {s.pending ? '待交卷' : '可用 ' + (counts[s.id] || 0) + ' 题'}
              </label>
            ))}
          </details>
          {!data.skills.some((s) => counts[s.id] >= count) && (
            <p>题量不足，可切换测验类型、减少题数或请管理员补题。视频和讲义仍可学习。</p>
          )}
          <button
            className="primary"
            disabled={busy || !selected.length}
            onClick={() => {
              if (canSwitch())
                run(async () => {
                  const { id } = await api(papers, 'POST', {
                    course_id: data.course_id,
                    skill_ids: selected,
                    phase,
                    kind: choices,
                    per_skill: count,
                  });
                  await refresh();
                  await open(id);
                });
            }}
          >
            开始{phases[phase]}（{count * selected.length} 题）
          </button>
        </>
      )}
      {paper && (
        <section className="og-paper">
          <h3>
            {phases[paper.phase]} · {submitted ? '已交卷' : '作答中'}
          </h3>
          {unavailable && !submitted && (
            <p className="error">试卷中有停用题目，请联系管理员处理。</p>
          )}
          {paper.evaluation && (
            <p className="notice">
              得分 {paper.evaluation.score.toFixed(1)} · 答对 {paper.evaluation.correct_count}/
              {paper.evaluation.total_count} 题
            </p>
          )}
          {paper.questions.map((q, i) => (
            <fieldset key={q.id} disabled={busy}>
              <legend>
                {i + 1}. {q.prompt}
              </legend>
              {q.kind === 'fill' ? (
                <input
                  aria-label={'第' + (i + 1) + '题答案'}
                  disabled={submitted}
                  maxLength={200}
                  value={answers[q.id] ?? ''}
                  onChange={(e) => set(q.id, e.target.value)}
                />
              ) : (
                q.options.map((o, j) => (
                  <label key={j} className="oc-check">
                    <input
                      type="radio"
                      name={q.id}
                      disabled={submitted}
                      checked={answers[q.id] === j}
                      onChange={() => set(q.id, j)}
                    />
                    {o}
                  </label>
                ))
              )}
              {submitted && (
                <>
                  <p>
                    参考答案 ·{' '}
                    {q.kind === 'fill' ? q.accepted_answers?.join(' / ') : q.options[q.answer!]}
                  </p>
                  <p>{q.explanation}</p>
                  <button onClick={() => explain(q)}>请 AI 讲解这道题</button>
                </>
              )}
            </fieldset>
          ))}
          {submitted ? (
            <button onClick={() => plan()}>查看学习规划</button>
          ) : (
            <>
              {relevant.some((g) => g.auto_enabled) && (
                <p>已开启自动重规划的目标将由后台检查新证据，无需重复申请。</p>
              )}
              {!!matching.length && (
                <label className="field">
                  交卷后使用本地规划器
                  <select value={goalId} onChange={(e) => choose(e.target.value)}>
                    <option value="">不额外申请候选路径</option>
                    {matching.map((g) => (
                      <option value={g.id} key={g.id}>
                        生成候选路径 · {g.title}
                      </option>
                    ))}
                  </select>
                </label>
              )}
              <div className="oc-row">
                <button
                  disabled={busy}
                  onClick={() =>
                    run(async () => {
                      await api(papers + '/' + paper.id + '/draft', 'PUT', { answers });
                      savedAnswers({ ...answers });
                      setSaved(true);
                      mark(false);
                    })
                  }
                >
                  暂存答案
                </button>
                <button
                  className="primary"
                  disabled={
                    busy ||
                    unavailable ||
                    paper.questions.some((q) => !String(answers[q.id] ?? '').trim())
                  }
                  onClick={() => {
                    if (confirm('确认交卷？交卷后不可更改答案。'))
                      run(async () => {
                        await api(papers + '/' + paper.id + '/submit', 'POST', { answers });
                        await afterSubmit(
                          paper.id,
                          matching.find((g) => g.id === goalId),
                        );
                      });
                  }}
                >
                  提交测验
                </button>
                <small role="status">{saved ? '答案已同步' : '尚未暂存，离开前请先保存'}</small>
              </div>
            </>
          )}
        </section>
      )}
      {!!data.history.length && (
        <details className="og-history">
          <summary>历史测验记录（{data.history.length}）</summary>
          <p>同一基础课程中，试题范围完全属于本课时的个人试卷。</p>
          {data.history.map((a) => (
            <button
              className="oc-line"
              key={a.id}
              disabled={busy || paper?.id === a.id}
              onClick={() => {
                if (a.id !== paper?.id && canSwitch()) run(() => open(a.id));
              }}
            >
              {phases[a.phase]} · {new Date(a.created_at).toLocaleString()} ·{' '}
              {a.status === 'open' ? '恢复作答' : a.score?.toFixed(1) + ' 分'}
            </button>
          ))}
        </details>
      )}
    </div>
  );
}
