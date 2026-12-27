import { AdminSchool } from './AdminSchool';
import { TeacherEditor } from './TeacherEditor';
import { SchoolLibrary } from './SchoolLibrary';
import { useEffect, useState } from 'react';
import { api } from '../api';
import { Course, Named, Draft, root, modes, states, copyDraft } from './model';
import { SchoolDraft } from './SchoolCourseSettings';
import { Player } from './Player';
import { Report } from './Report';
import './offerings.css';

import { Pages } from './Pages';
export default function CourseCenter({
  role,
  initialClass,
}: {
  role: string;
  initialClass: string;
}) {
  if (role === 'admin')
    return (
      <div className="offerings">
        <AdminSchool />
      </div>
    );
  return <PersonalCourses role={role} initialClass={initialClass} />;
}
function PersonalCourses({ role, initialClass }: { role: string; initialClass: string }) {
  useEffect(() => {
    function dismiss(event: MouseEvent | KeyboardEvent) {
      const menu = document.querySelector<HTMLDetailsElement>('.oc-more[open]');
      if (!menu) return;
      if (event instanceof KeyboardEvent) {
        if (event.key !== 'Escape') return;
        menu.querySelector('summary')?.focus();
      } else if (event.target instanceof Node && menu.contains(event.target)) return;
      menu.open = false;
    }
    document.addEventListener('click', dismiss);
    document.addEventListener('keydown', dismiss);
    return () => {
      document.removeEventListener('click', dismiss);
      document.removeEventListener('keydown', dismiss);
    };
  }, []);
  const [creating, create] = useState(false),
    [library, showLibrary] = useState(0),
    [copying, copyMode] = useState(false);
  const [unsaved, setUnsaved] = useState(false);
  const student = role === 'student',
    teacher = role === 'teacher';
  const [view, setView] = useState(student ? 'mine' : 'manage');
  const [cid, setCid] = useState(teacher ? initialClass : ''),
    [mode, setMode] = useState(''),
    [q, setQ] = useState('');
  const [subject,category]=useState('');
  const [completion, filter] = useState('');
  const [page, setPage] = useState(1),
    [refresh, reload] = useState(0);
  const [list, setList] = useState<{ items: Course[]; total: number }>();
  const [classes, setClasses] = useState<Named[]>([]);
  const [draft, edit] = useState<Draft>(),
    [course, open] = useState<Course>(),
    [report, showReport] = useState<Course>();
  const [error, fail] = useState(''),
    [busy, wait] = useState(false);
  useEffect(() => {
    api<Named[]>('/classes')
      .then(setClasses)
      .catch((e) => fail(e.message));
  }, []);
  useEffect(() => {
    let live = true;
    setList(undefined);
    const timer = setTimeout(
      () =>
        api(
          root +
            '?' +
            new URLSearchParams({ view, subject, class_id: cid, mode, q, completion, page: String(page) }),
        )
          .then((data) => {
            if (live) setList(data);
          })
          .catch((e) => {
            if (live) fail(e.message);
          }),
      180,
    );
    return () => {
      live = false;
      clearTimeout(timer);
    };
  }, [view, subject, cid, mode, q, completion, page, refresh]);
  function back() {
    create(false);
    showLibrary(0);
    copyMode(false);
    edit(undefined);
    open(undefined);
    showReport(undefined);
    fail('');
    reload((x) => x + 1);
  }
  async function act(fn: () => Promise<void>) {
    wait(true);
    fail('');
    try {
      await fn();
    } catch (e) {
      fail((e as Error).message);
    } finally {
      wait(false);
    }
  }
  function load(id: string, next: (c: Course) => void) {
    void act(async () => next(await api(root + '/' + id)));
  }
  function enroll(c: Course, join: boolean) {
    if (!join && !confirm('退出后将保留学习进度，确定退出？')) return;
    void act(async () => {
      await api(root + '/' + c.id + '/enrollment', join ? 'PUT' : 'DELETE');
      if (join) {
        reload((x) => x + 1);
        open(await api(root + '/' + c.id));
      } else back();
    });
  }
  const active = classes.filter((c) => c.status === 'active');
  function tab(v: string) {
    setView(v);
    filter('');
    setPage(1);
    setMode('');
    setQ(''); category('');
    setCid('');
    fail('');
  }
  return (
    <div className="offerings">
      {error && (
        <p role="alert" className="error">
          {error}
        </p>
      )}
      {draft ? (
        teacher ? (
          <TeacherEditor initial={draft} classes={active} back={back} />
        ) : (
          <SchoolDraft draft={draft} back={back}>
            {(access) => <TeacherEditor initial={draft} classes={[]} access={access} back={back} />}
          </SchoolDraft>
        )
      ) : report ? (
        <Report course={report} back={back} />
      ) : course ? (
        <>
          <button
            onClick={() => {
              if (unsaved && !confirm('测验答案还没暂存，确定返回课程列表？')) return;
              setUnsaved(false);
              back();
            }}
          >
            ← 返回课程列表
          </button>
          {(!student || !course.enrolled) && (
            <section className="card">
              <span className="oc-tag">{modes[course.mode]}</span>
              <h2>{course.title}</h2>
              <p>
                {course.teacher_name} · {course.class_name || '全校'} · {course.lesson_count} 课时
              </p>
              <p>{course.description?.replace(/^【公开课试验 v1】/, '')}</p>
              {course.prerequisites && <p>先修建议 · {course.prerequisites}</p>}
              {student && !course.enrolled && (
                <button className="primary" disabled={busy} onClick={() => enroll(course, true)}>
                  加入学习
                </button>
              )}
            </section>
          )}
          <Player
            onDirty={setUnsaved}
            key={course.id + String(course.enrolled)}
            course={course}
            student={student}
          />
        </>
      ) : (
        <>
          {!student && (
            <SchoolLibrary
              requestOpen={library}
              teacher={teacher}
              classes={active}
              refresh={refresh}
              reload={back}
              edit={(id) => load(id, edit)}
            />
          )}
          <div className="oc-row oc-tabs">
            {student ? (
              <>
                <button aria-pressed={view === 'mine'} onClick={() => tab('mine')}>
                  我的课程
                </button>
                <button aria-pressed={view === 'discover'} onClick={() => tab('discover')}>
                  选课中心
                </button>
              </>
            ) : (
              <>
                <h2>{teacher ? '我开设的课程' : '我负责的校级课程'}</h2>
                <button
                  className="primary"
                  disabled={teacher && !active.length}
                  onClick={() => create(!creating)}
                >
                  ＋ 创建课程
                </button>
                {teacher && !active.length && <a href="#classes">先创建或启用班级</a>}
              </>
            )}
          </div>
          {creating && (
            <section className="card te-choices">
              <button
                onClick={() => {
                  create(false);
                  edit({
                    title: '',
                    description: '',
                    prerequisites: '',
                    mode: teacher ? 'class_required' : 'school_optional',
                    class_id: !teacher
                      ? null
                      : active.find((c) => c.id === cid)?.id ||
                        (active.length === 1 ? active[0].id : null),
                    course_id: null,
                    chapters: [],
                  });
                }}
              >
                创建新课程<small>自己编排章节与课时</small>
              </button>
              <button
                onClick={() => {
                  create(false);
                  copyMode(false);
                  showLibrary((n) => n + 1);
                }}
              >
                {teacher ? (
                  <>
                    引用全校课程<small>选用学校共享的课程模板</small>
                  </>
                ) : (
                  <>
                    从教师申请入库<small>审核教师提交的班级课程</small>
                  </>
                )}
              </button>
              <button
                onClick={() => {
                  create(false);
                  copyMode(true);
                  setPage(1);
                }}
              >
                复制已有课程<small>沿用原课程内容，另存为新草稿</small>
              </button>
            </section>
          )}
          {copying && (
            <p className="notice">
              在下方课程中选择「{teacher ? '复制并修改' : '复制课程'}」，原课程和学生记录不变。{' '}
              <button onClick={() => copyMode(false)}>取消复制</button>
            </p>
          )}
          <div className="oc-row oc-filters">
              
            {view==='discover'&&<select aria-label="专业方向" value={subject} onChange={e=>{category(e.target.value);setPage(1)}}>
              <option value="">全部方向</option>
              {['编程与数学基础','专业核心','硬件与系统','人工智能','专业拓展','综合实践'].map(g=><option key={g}>{g}</option>)}
            </select>}
            <input
              type="search"
              aria-label="搜索课程"
              placeholder="搜索课程名称"
              value={q}
              onChange={(e) => {
                setQ(e.target.value);
                setPage(1);
              }}
            />
            {role !== 'admin' && (
              <>
                <select
                  aria-label="课程来源"
                  value={mode}
                  onChange={(e) => {
                    setMode(e.target.value);
                    setPage(1);
                  }}
                >
                  <option value="">全部来源</option>
                  {Object.entries(modes)
                    .filter(
                      ([k]) =>
                        !(
                          (teacher && k === 'school_optional') ||
                          (view === 'discover' && k === 'class_required')
                        ),
                    )
                    .map(([k, n]) => (
                      <option value={k} key={k}>
                        {n}
                      </option>
                    ))}
                </select>
                {view === 'mine' && (
                  <select
                    aria-label="学习状态"
                    value={completion}
                    onChange={(e) => {
                      filter(e.target.value);
                      setPage(1);
                    }}
                  >
                    <option value="">全部进度</option>
                    <option value="ongoing">未完成</option>
                    <option value="completed">已完成</option>
                  </select>
                )}
                <select
                  aria-label="筛选班级"
                  value={cid}
                  onChange={(e) => {
                    setCid(e.target.value);
                    setPage(1);
                  }}
                >
                  <option value="">全部班级</option>
                  {classes.map((x) => (
                    <option key={x.id} value={x.id}>
                      {x.name}
                    </option>
                  ))}
                </select>
              </>
            )}
          </div>
          {!list ? (
            !error && <p>正在读取课程…</p>
          ) : !list.total ? (
            <div className="card">
              <h3>
                {q || subject || cid || mode || completion
                  ? '没有符合条件的课程'
                  : view === 'mine'
                    ? '还没有加入课程'
                    : view === 'manage'
                      ? '从创建第一门课程开始'
                      : '暂无可选课程'}
              </h3>
              {view === 'mine' && <button onClick={() => tab('discover')}>浏览选课中心</button>}
            </div>
          ) : (
            <>
              <div className="oc-grid">
                {list.items.map((c) => {
                  const archived = c.status === 'archived';
                  const done =
                    c.required_count > 0 && c.completed_required_count === c.required_count;
                  const learning = student && c.enrolled;
                  const minutes = Math.ceil(c.video_seconds / 60);
                  const time = [
                    minutes >= 60 && Math.floor(minutes / 60) + ' 小时',
                    minutes % 60 > 0 && (minutes % 60) + ' 分钟',
                  ]
                    .filter(Boolean)
                    .join(' ');
                  const facts = [
                    c.lesson_count + ' 课时',
                    !learning &&
                      c.required_count > 0 &&
                      c.required_count < c.lesson_count &&
                      '必学 ' + c.required_count + ' 节',
                    c.video_count > 0 && c.video_count + ' 个视频',
                    c.timed_count > 0 &&
                      time &&
                      (c.timed_count < c.video_count ? '已知时长 ' : '约 ') + time,
                  ].filter(Boolean);
                  const raw = c.description || '';
                  const note = '原导学资料标注待审核，仅用于试学。';
                  const intro = raw
                    .replace(/^【公开课试验 v1】/, '')
                    .replace(note, '')
                    .trim();
                  const context = [
                    student && c.teacher_name !== '管理员' && c.teacher_name,
                    c.class_name,
                  ]
                    .filter(Boolean)
                    .join(' · ');
                  return (
                    <article key={c.id} className="card oc-card">
                      <div className="oc-row oc-heading">
                        <span className="oc-tag">
                          {c.mode === 'school_optional' ? '全校选修' : modes[c.mode]}
                        </span>
                        {(!student || archived) && <small>{states[c.status]}</small>}
                        {raw.includes(note) && (
                          <small className="oc-warning">资料待审核，仅供试学</small>
                        )}
                      </div>
                      <h2>{c.title}</h2>
                      {copying && (
                        <button
                          className="primary"
                          onClick={() =>
                            load(c.id, (d) => {
                              copyMode(false);
                              edit(copyDraft(d));
                            })
                          }
                        >
                          {teacher ? '复制并修改' : '复制课程'}
                        </button>
                      )}
                      {context && <small>{context}</small>}
                      <div className="oc-facts">{facts.join(' · ')}</div>
                      {learning ? (
                        <div className="oc-progress">
                          <div>
                            {done ? '必学课时已完成' : '必学进度'}{' '}
                            <strong>
                              {c.completed_required_count} / {c.required_count}
                            </strong>
                          </div>
                          <progress
                            aria-label="必学进度"
                            value={c.completed_required_count}
                            max={c.required_count || 1}
                          />
                          {!done && c.last_title && <small>上次学到「{c.last_title}」</small>}
                        </div>
                      ) : (
                        intro && <p>{intro}</p>
                      )}
                      <div className="oc-row oc-bottom">
                        {student ? (
                          !archived && (
                            <>
                              <button
                                className={c.enrolled ? 'primary' : undefined}
                                disabled={busy}
                                onClick={() => load(c.id, open)}
                              >
                                {c.enrolled
                                  ? done
                                    ? '复习课程'
                                    : c.last_lesson_id
                                      ? '继续学习'
                                      : '开始学习'
                                  : '查看课程'}
                              </button>
                              {!c.enrolled ? (
                                <button
                                  className="primary"
                                  disabled={busy}
                                  onClick={() => enroll(c, true)}
                                >
                                  加入学习
                                </button>
                              ) : (
                                c.mode !== 'class_required' && (
                                  <details className="oc-more" name="course-actions">
                                    <summary>更多</summary>
                                    <div className="oc-actions">
                                      <button disabled={busy} onClick={() => enroll(c, false)}>
                                        退出课程
                                      </button>
                                    </div>
                                  </details>
                                )
                              )}
                            </>
                          )
                        ) : (
                          <>
                            {c.status === 'draft' ? (
                              <button
                                className="primary"
                                disabled={busy}
                                onClick={() => load(c.id, edit)}
                              >
                                编辑课程
                              </button>
                            ) : (
                              <button className="primary" onClick={() => showReport(c)}>
                                查看学情
                              </button>
                            )}
                            {role === 'admin' && c.status === 'published' && (
                              <button
                                disabled={busy}
                                onClick={() => {
                                  if (
                                    confirm(
                                      '创建新版草稿？失效附件将移除。发布新版前原版照常使用，发布后原版停止选课与引用，已选学生仍可学习。',
                                    )
                                  )
                                    void act(async () => {
                                      const result = await api(
                                        '/school-courses/' + c.id + '/versions',
                                        'POST',
                                        { revision: c.revision },
                                      );
                                      edit(await api(root + '/' + result.id));
                                    });
                                }}
                              >
                                创建新版
                              </button>
                            )}
                            <button disabled={busy} onClick={() => load(c.id, open)}>
                              预览
                            </button>
                            <details className="oc-more" name="course-actions">
                              <summary>更多</summary>
                              <div className="oc-actions">
                                {' '}
                                {teacher && !archived && (
                                  <button
                                    disabled={busy}
                                    onClick={() => {
                                      const note = prompt(
                                        '仅限已授权的全校资料，提交后冻结当前大纲。填写入库说明',
                                      );
                                      if (note !== null)
                                        void act(async () => {
                                          await api('/school-courses/submissions', 'POST', {
                                            offering_id: c.id,
                                            revision: c.revision,
                                            note,
                                          });
                                          back();
                                          alert('已提交，请在我的申请查看进度');
                                        });
                                    }}
                                  >
                                    提交入库
                                  </button>
                                )}
                                <button
                                  disabled={busy}
                                  onClick={() => load(c.id, (d) => edit(copyDraft(d)))}
                                >
                                  {teacher ? '复制并修改' : '复制课程'}
                                </button>
                                {c.status === 'published' && (
                                  <button
                                    disabled={busy}
                                    onClick={() => {
                                      if (confirm('归档后学生将无法继续学习，确定归档？'))
                                        void act(async () => {
                                          await api(root + '/' + c.id + '/archive', 'POST', {
                                            revision: c.revision,
                                          });
                                          back();
                                        });
                                    }}
                                  >
                                    归档
                                  </button>
                                )}
                              </div>
                            </details>{' '}
                          </>
                        )}
                      </div>
                    </article>
                  );
                })}
              </div>
              <Pages page={page} total={list.total} change={setPage} />
            </>
          )}
        </>
      )}
    </div>
  );
}
