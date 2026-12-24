import { useEffect, useState } from 'react';
import { api } from '../api';
import { Course, root } from './model';
import { Pages } from './Pages';

type Stats = {
  videos: {
    lesson: string;
    title: string;
    started: number;
    completed: number;
    manual: number;
    seconds: number;
  }[];
  learner_count: number;
  completed_count: number;
  not_started_count: number;
  required_count: number;
  total: number;
  lessons: { id: string; chapter: string; title: string; completed_count: number; required: boolean }[];
  students: {
    id: string;
    name: string;
    username: string;
    started: boolean;
    completed_required_count: number;
  }[];
};
export function Report({ course, back }: { course: Course; back: () => void }) {
  const [id, filter] = useState(''),
    [page, change] = useState(1),
    [error, fail] = useState('');
  const [stats, set] = useState<Stats>(),
    [refresh, reload] = useState(0);
  useEffect(() => {
    let live = true;
    fail('');
    api(root + '/' + course.id + '/report?lesson_id=' + id + '&page=' + page)
      .then((r) => {
        if (live) set(r);
      })
      .catch((e) => {
        if (live) fail(e.message);
      });
    return () => {
      live = false;
    };
  }, [course.id, page, id, refresh]);
  const n = stats?.learner_count || 0;
  return (
    <>
      <div className="oc-row">
        <button onClick={back}>← 返回</button>
        <h2>{course.title} · 学情</h2>
        <button onClick={() => reload(refresh + 1)}>刷新学情</button>
      </div>
      <p>
        {course.class_name || '全校'} · 按当前
        {course.mode === 'class_required' ? '有效班级名单' : '在选学生'}统计，完成由学生标记。
      </p>
      {!!stats?.videos?.length && (
        <details className="card">
          <summary>视频学情 · {stats.videos.length} 项</summary>
          <p>覆盖为当前学生各自去重的播放区间之和，第三方仅记录打开与手动完成。</p>
          {stats.videos.map((v, i) => (
            <p key={i}>
              <strong>
                {v.lesson} / {v.title}
              </strong>
              <br />
              打开 {v.started}/{n} · 完成 {v.completed}（手动 {v.manual}） · 累计覆盖{' '}
              {Math.round(v.seconds)} 秒
            </p>
          ))}
        </details>
      )}
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      {stats && (
        <>
          <div className="oc-grid oc-counts">
            {Object.entries({
              学习人数: n,
              已完成: stats.completed_count,
              学习中: n - stats.completed_count - stats.not_started_count,
              未开始: stats.not_started_count,
            }).map(([k, v]) => (
              <div className="card" key={k}>
                {k}
                <h2>{v}</h2>
              </div>
            ))}
          </div>
          {!n ? (
            <div className="card">暂无学生数据</div>
          ) : (
            <>
              <section className="card">
                <h3>课时完成率</h3>
                <p>{course.mode==='school_optional'?'仅显示校级汇总':'点击课时查看未完成名单'}</p>
                {stats.lessons.map((l) => (
                  <button
                    className="oc-line"
                    aria-pressed={l.id === id}
                    key={l.id}
                    onClick={() => {
                      filter(l.id);
                      change(1);
                    }}
                  >
                    {l.chapter} / {l.title}
                    {!l.required && '（选学）'} · {l.completed_count}/{n} ·{' '}
                    {Math.round((l.completed_count / n) * 100)}%
                    <progress max={n} value={l.completed_count} />
                  </button>
                ))}
              </section>
              {course.mode!=='school_optional' && <section className="card">
                <div className="oc-row">
                  <h3>
                    {id
                      ? stats.lessons.find((l) => l.id === id)?.title + ' · 未完成名单'
                      : '学生学习详情'}
                    （{stats.total}）
                  </h3>
                  {id && (
                    <button
                      onClick={() => {
                        filter('');
                        change(1);
                      }}
                    >
                      全部学生
                    </button>
                  )}
                </div>
                <div className="scroll">
                  <table>
                    <thead>
                      <tr>
                        <th>学生</th>
                        <th>必学进度</th>
                        <th>课程状态</th>
                      </tr>
                    </thead>
                    <tbody>
                      {stats.students.map((s) => (
                        <tr key={s.id}>
                          <td>
                            {s.name} · {s.username}
                          </td>
                          <td>
                            {s.completed_required_count}/{stats.required_count}
                          </td>
                          <td>
                            {s.completed_required_count === stats.required_count
                              ? '已完成'
                              : s.started
                                ? '学习中'
                                : '未开始'}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                <Pages page={page} total={stats.total} change={change} />
              </section>}
            </>
          )}
        </>
      )}
    </>
  );
}
