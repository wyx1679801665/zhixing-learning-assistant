import { readReport, studentDetail } from './reportCompatibility';
import { useEffect, useState, useRef } from 'react';
import { api } from '../api';
import { Course, root } from './model';
import { Pages } from './Pages';
import {
  Stats,
  Student,
  SchoolCounts,
  percent,
  elapsed,
  statuses,
  stateOf,
  collect,
  csv,
  period,
  download,
} from './reportTools';
import './report.css';

type Props = {
  course: Pick<Course, 'title' | 'id' | 'mode' | 'class_name'>;
  back: () => void;
  start?: string;
  end?: string;
};
const reset = { lesson_id: '', q: '', state: '', sort: '' };
export function Bar({ value, total }: { value: number; total: number }) {
  return (
    <div className="lr-bar">
      <progress value={value} max={total || 1} />
      <b>{percent(value, total)}</b>
    </div>
  );
}
export function Report({ course, back, start = '', end = '' }: Props) {
  const school = course.mode === 'school_optional';
  const [filter, apply] = useState(reset),
    [page, change] = useState(1),
    [refresh, reload] = useState(0);
  const [stats, set] = useState<Stats>(),
    [extra, counts] = useState<SchoolCounts>(),
    [error, fail] = useState(''),
    [busy, wait] = useState(false),
    [loading, load] = useState(true);
  const [person, detail] = useState<{ student: Student; completed: string[] }>();
  const [kind, pick] = useState(''),
    [order, sort] = useState(''),
    [pending, only] = useState(false);
  const [videoType, choose] = useState('');
  const roster = useRef<HTMLElement>(null);
  const prefix = '/school-courses/' + course.id;
  const url = school
    ? prefix + '/learning-report?'
    : root + '/' + course.id + '/report?' + new URLSearchParams(filter);
  const dates = period(start, end);
  const [notice, warn] = useState('');
  useEffect(() => {
    let live = true;
    fail('');
    load(true);
    warn('');
    const timer = setTimeout(
      async () => {
        try {
          const [r, x] = await Promise.all([
            readReport(url, course.id, page, school),
            school ? api<SchoolCounts>(prefix + '/statistics?' + dates) : undefined,
          ]);
          if (live) {
            set(r);
            counts(x);
          }
        } catch (e) {
          if (live) fail((e as Error).message);
        } finally {
          if (live) load(false);
        }
      },
      filter.q ? 220 : 0,
    );
    return () => {
      live = false;
      clearTimeout(timer);
    };
  }, [url, page, refresh, school, prefix, dates]);
  function select(next: Partial<typeof reset>, jump = false) {
    apply({ ...reset, ...next });
    change(1);
    load(true);
    if (jump) requestAnimationFrame(() => roster.current?.scrollIntoView({ block: 'start' }));
  }
  async function run(fn: () => Promise<void>) {
    wait(true);
    warn('');
    try {
      await fn();
    } catch (e) {
      warn((e as Error).message);
    } finally {
      wait(false);
    }
  }
  async function exportData() {
    if (school) {
      const data = await api(prefix + '/export?' + dates, 'POST');
      download(
        course.title + '-统计.json',
        new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' }),
      );
      return;
    }
    if (!stats) return;
    const all = stats.legacyRows ?? (await collect<Student>(url, 'students'));
    const lesson = stats.lessons.find((l) => l.id === filter.lesson_id);
    csv(course.title + (lesson ? '-' + lesson.title + '未完成' : '') + '-名单', [
      ['姓名', '账号', '已完成必学', '必学总数', '必学进度', '课程状态'],
      ...all.map((s) => [
        s.name,
        s.username,
        s.completed_required_count,
        stats.required_count,
        percent(s.completed_required_count, stats.required_count),
        statuses[stateOf(s, stats.required_count)],
      ]),
    ]);
  }
  const n = stats?.learner_count || 0,
    done = stats?.completed_count || 0,
    idle = stats?.not_started_count || 0;
  const lowest = stats?.lessons
    .filter((l) => l.required && l.completed_count < n)
    .sort((a, b) => a.completed_count - b.completed_count)[0];
  const lesson = stats?.lessons.find((l) => l.id === filter.lesson_id);
  const groups = new Map<string, Stats['lessons']>();
  for (const l of stats?.lessons || []) {
    if (
      (kind && l.required !== (kind === 'required')) ||
      (pending && (!l.required || l.completed_count === n))
    )
      continue;
    const group = order ? '全部章节' : l.chapter;
    if (!groups.has(group)) groups.set(group, []);
    groups.get(group)!.push(l);
  }
  const exportButton = (
    <button
      disabled={busy || loading || !!error || !stats || (!school && !stats.total)}
      onClick={() => run(exportData)}
    >
      {school ? '导出汇总' : '导出名单 CSV'}
    </button>
  );
  const states = [
    ['done', '已完成', done],
    ['learning', '学习中', n - done - idle],
    ['idle', '未开始', idle],
  ] as const;
  return (
    <div className="lr">
      <div className="lr-row">
        <button onClick={back}>← 返回</button>
        <h2>{course.title} · 学情</h2>
        <button onClick={() => reload(refresh + 1)}>刷新学情</button>
        {school && exportButton}
      </div>
      <p>
        {school
          ? '全校选修 · 仅显示汇总'
          : course.class_name +
            ' · ' +
            (course.mode === 'class_required' ? '按当前有效班级名单统计' : '按当前在选学生统计')}
        {stats?.school && (
          <>
            {' '}
            · 第 {stats.school.number} 版 {stats.school.subject}
          </>
        )}
      </p>
      {school && notice && <p role="alert">{notice}</p>}
      {error ? (
        <p role="alert">
          {error} <button onClick={() => reload(refresh + 1)}>重试</button>
        </p>
      ) : !stats ? (
        <p>正在加载学情…</p>
      ) : (
        <>
          <div className="lr-cards">
            {school && extra
              ? ['当前选课人数', '活跃学生', '课程完成率', '班级引用'].map((label, i) => (
                  <div className="card" key={label}>
                    {label}
                    <strong>
                      {
                        [
                          extra.enrolled,
                          extra.started,
                          percent(extra.completed, extra.enrolled),
                          extra.adoptions,
                        ][i]
                      }
                    </strong>
                    <small>{['人', '人', extra.completed + ' 人已完成', '次'][i]}</small>
                  </div>
                ))
              : [['', '学习人数', n] as const, ...states].map(([key, label, count]) => (
                  <button
                    key={label}
                    className="card"
                    aria-pressed={filter.state === key && !filter.lesson_id}
                    onClick={() => select({ state: key }, true)}
                    disabled={!n}
                  >
                    {label}
                    <strong>{count}</strong>
                    <small>{key ? percent(count, n) : '人 · 查看全部'}</small>
                  </button>
                ))}
          </div>
          {school && (
            <small>
              活跃与引用按{start || end ? (start || '最早') + ' 至 ' + (end || '现在') : '全部日期'}
              统计。活跃依据课时或视频进度最近更新时间，选课和完成率为当前值。
            </small>
          )}
          {!n ? (
            <div className="card">暂无学生数据，学生加入后将在这里显示学习情况。</div>
          ) : (
            <>
              <div className="lr-split">
                <section className="card">
                  <h3>学习状态分布</h3>
                  <div className="lr-chart">
                    <div
                      className="lr-ring"
                      style={{
                        background:
                          'conic-gradient(#206b59 ' +
                          (done / n) * 100 +
                          '%,#477ab4 0 ' +
                          ((n - idle) / n) * 100 +
                          '%,#e1e8e6 0)',
                      }}
                    >
                      <b>
                        {percent(done, n)}
                        <small>课程完成率</small>
                      </b>
                    </div>
                    <div>
                      {states.map(([key, label, value]) => (
                        <p key={key}>
                          <i className={key} />
                          {label}　{value} 人
                        </p>
                      ))}
                    </div>
                  </div>
                  <small>
                    按有效学生的课时进度统计，全部必学课时标记完成即为已完成。
                    {school && extra?.enrolled !== n
                      ? '有效学生 ' + n + ' 人，选课人数含已停用账号。'
                      : ''}
                  </small>
                </section>
                <section className="card">
                  <h3>{school ? '课程使用情况' : '学习提醒'}</h3>
                  {school && stats.school && (
                    <>
                      <p>
                        学生选课　{stats.school.selectable ? '已开放' : '暂停'}　·　教师引用　
                        {stats.school.reusable ? '已开放' : '关闭'}
                      </p>
                      <p>班级引用 {extra?.adoptions} 次</p>
                    </>
                  )}
                  {!school && idle > 0 && (
                    <button className="lr-link" onClick={() => select({ state: 'idle' }, true)}>
                      {idle} 人尚未开始学习　→
                    </button>
                  )}
                  {!school && n > done && (
                    <button className="lr-link" onClick={() => select({ state: 'pending' }, true)}>
                      {n - done} 人尚未完成课程　→
                    </button>
                  )}
                  {lowest ? (
                    <p>
                      必学课时中完成率最低的是「{lowest.title}」 ·{' '}
                      {percent(lowest.completed_count, n)}{' '}
                      {!school && (
                        <button onClick={() => select({ lesson_id: lowest.id }, true)}>
                          查看名单
                        </button>
                      )}
                    </p>
                  ) : (
                    <p>✓ 全部学生已完成课程</p>
                  )}
                </section>
              </div>
              <section className="card">
                <div className="lr-row">
                  <h3>课时分析</h3>
                  <select
                    aria-label="课时类型"
                    value={kind}
                    onChange={(e) => {
                      pick(e.target.value);
                      only(false);
                    }}
                  >
                    <option value="">全部课时</option>
                    <option value="required">必学</option>
                    <option value="optional">选学</option>
                  </select>
                  <select
                    aria-label="课时排序"
                    value={order}
                    onChange={(e) => sort(e.target.value)}
                  >
                    <option value="">课程顺序</option>
                    <option value="asc">完成率从低到高</option>
                    <option value="desc">完成率从高到低</option>
                  </select>
                  <button
                    aria-pressed={pending}
                    onClick={() => {
                      only(!pending);
                      pick('');
                    }}
                  >
                    仅看未完成必学
                  </button>
                </div>
                {!groups.size && <p>没有符合条件的课时</p>}
                {Array.from(groups).map(([chapter, lessons]) => (
                  <details open key={chapter}>
                    <summary>
                      {chapter} · {lessons.length} 节
                    </summary>
                    {(order
                      ? lessons.sort(
                          (a, b) =>
                            (a.completed_count - b.completed_count) * (order === 'asc' ? 1 : -1),
                        )
                      : lessons
                    ).map((l) => {
                      const content = (
                        <>
                          <span>
                            {order && l.chapter + ' / '}
                            {l.title} {!l.required && '· 选学'}
                          </span>
                          <Bar value={l.completed_count} total={n} />
                          <span>
                            {l.completed_count}/{n} 人
                            {!school &&
                              l.required &&
                              ' · ' + (n - l.completed_count) + ' 人未完成 →'}
                          </span>
                        </>
                      );
                      return school || !l.required ? (
                        <div key={l.id} className="lr-line">
                          {content}
                        </div>
                      ) : (
                        <button
                          key={l.id}
                          className="lr-line"
                          onClick={() => select({ lesson_id: l.id }, true)}
                        >
                          {content}
                        </button>
                      );
                    })}
                  </details>
                ))}
              </section>
              {!school && (
                <section className="card" ref={roster}>
                  <div className="lr-row">
                    <h3>
                      {lesson ? lesson.title + ' · 未完成名单' : '学生学习详情'}（{stats.total}）
                    </h3>
                    <button onClick={() => select({})}>全部学生</button>
                    {exportButton}
                    {notice && <p role="alert">{notice}</p>}
                  </div>
                  <div className="lr-row">
                    <input
                      aria-label="搜索学生"
                      placeholder="搜索姓名或账号"
                      value={filter.q}
                      onChange={(e) => select({ ...filter, q: e.target.value })}
                    />
                    <select
                      aria-label="学习状态"
                      value={filter.state}
                      onChange={(e) => select({ ...filter, state: e.target.value })}
                    >
                      <option value="">全部状态</option>
                      {Object.entries(statuses).map(([k, v]) => (
                        <option value={k} key={k}>
                          {v}
                        </option>
                      ))}
                    </select>
                    <select
                      aria-label="进度排序"
                      value={filter.sort}
                      onChange={(e) => select({ ...filter, sort: e.target.value })}
                    >
                      <option value="">姓名顺序</option>
                      <option value="asc">进度从低到高</option>
                      <option value="desc">进度从高到低</option>
                    </select>
                  </div>
                  {loading ? (
                    <p>正在查询…</p>
                  ) : !stats.total ? (
                    <p>没有符合条件的学生</p>
                  ) : (
                    stats.students.map((s) => (
                      <div key={s.id} className="lr-line">
                        <button
                          disabled={busy}
                          onClick={() =>
                            run(async () => detail(await studentDetail(course.id, s, stats)))
                          }
                        >
                          {s.name} · {s.username}
                        </button>
                        <Bar value={s.completed_required_count} total={stats.required_count} />
                        <span>
                          {s.completed_required_count}/{stats.required_count} 必学　
                          <i className={stateOf(s, stats.required_count)} />
                          {statuses[stateOf(s, stats.required_count)]}
                        </span>
                      </div>
                    ))
                  )}
                  <Pages total={stats.total} page={page} change={change} />
                  {person && (
                    <dialog
                      className="lr-dialog"
                      ref={(el) => {
                        if (el && !el.open) el.showModal();
                      }}
                      onClose={() => detail(undefined)}
                    >
                      <div className="lr-row">
                        <h3>{person.student.name} · 学习详情</h3>
                        <button onClick={() => detail(undefined)}>关闭</button>
                      </div>
                      <p>
                        必学已完成 {person.student.completed_required_count} 节，待完成{' '}
                        {stats.required_count - person.student.completed_required_count} 节
                      </p>
                      <Bar
                        value={person.student.completed_required_count}
                        total={stats.required_count}
                      />
                      {stats.lessons.map((l) => (
                        <p key={l.id}>
                          {person.completed.includes(l.id) ? '✓ 已完成' : '○ 未完成'}　{l.chapter} /{' '}
                          {l.title}
                          {!l.required && '（选学）'}
                        </p>
                      ))}
                    </dialog>
                  )}
                </section>
              )}
              <details className="card">
                <summary>视频学情 · {stats.videos.length} 个视频</summary>
                {!stats.videos.length ? (
                  <p>课程暂无视频</p>
                ) : (
                  <>
                    <select
                      aria-label="视频类型"
                      value={videoType}
                      onChange={(e) => choose(e.target.value)}
                    >
                      <option value="">全部视频</option>
                      <option value="tracked">可记录播放</option>
                      <option value="external">第三方视频</option>
                    </select>
                    {videoType &&
                      !stats.videos.some(
                        (v) =>
                          (['local', 'direct'].includes(v.source_type) ? 'tracked' : 'external') ===
                          videoType,
                      ) && <p>此类型暂无视频</p>}
                    {stats.videos.map((v, i) => {
                      const tracked =
                        ['local', 'direct'].includes(v.source_type) ||
                        (!v.source_type && v.seconds > 0);
                      if (videoType && videoType !== (tracked ? 'tracked' : 'external'))
                        return null;
                      return (
                        <article key={i}>
                          <h4>
                            {v.lesson} / {v.title}{' '}
                            {v.duration_seconds ? elapsed(v.duration_seconds) : ''}
                          </h4>
                          <div className="lr-line">
                            <span>已打开 {v.started} 人</span>
                            <Bar value={v.started} total={n} />
                          </div>
                          <div className="lr-line">
                            <span>已完成 {v.completed} 人</span>
                            <Bar value={v.completed} total={n} />
                          </div>
                          <small>
                            {tracked
                              ? '系统记录观看达标 ' +
                                (v.completed - v.manual) +
                                ' 人 · 累计观看覆盖 ' +
                                elapsed(v.seconds)
                              : v.source_type
                                ? '第三方视频仅统计打开和自行标记'
                                : '仅展示已记录的打开和完成情况'}{' '}
                            · 学生手动标记完成 {v.manual} 人
                          </small>
                        </article>
                      );
                    })}
                    <small>
                      比例以当前有效学生为分母。观看覆盖按每位学生去重后的播放区间累加，不含重复播放。
                    </small>
                  </>
                )}
              </details>
            </>
          )}
          {extra && (
            <section className="card">
              <h3>资源使用</h3>
              <p>
                拓展资源访问 {extra.visits} 项　·　学生标记已学 {extra.self_reports} 项
              </p>
              <p>
                视频自行标记完成 {extra.manual} 项　·　系统记录观看达标 {extra.coverage} 项
              </p>
              <small>按当前在选学生的资源记录计数，不代表去重人数。拓展学习不计入必学进度。</small>
            </section>
          )}
        </>
      )}
    </div>
  );
}
