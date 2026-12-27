import {Prep} from "./Professional";
import { RelatedMooc } from '../VideoStudy';
import { Access, SchoolCourseSettings } from './SchoolCourseSettings';
import { useState, useEffect, useRef } from 'react';
import { api, ApiError } from '../api';
import { Asset, Course, Draft, Named, Lesson, root, duration } from './model';
import { Player } from './Player';
import { Video } from './VideoDesk';
import { PublicLink } from './PublicLinks';
import { Modal, FilePicker, ReadingPicker, VideoForm } from './TeachingContent';
import {
  checkFiles,
  download,
  duplicate,
  emptyLesson,
  inspect,
  Issue,
  mainMaterial,
  problem,
  Support,
  supportFor,
} from './teacherTools';
import './teacher-editor.css';

type Panel = 'video' | 'files' | 'reading' | 'skills' | 'publish';
type Props = {
  position?: { ci: number; li: number; message?: string };
  access?: Access;
  initial: Draft;
  classes: Named[];
  back: () => void;
};
const titles = {
  video: '课程视频',
  files: '添加教学资料',
  reading: '拓展阅读',
  skills: '智能学习设置',
  publish: '发布前检查',
};
const move = <T,>(list: T[], i: number, to: number) => list.splice(to, 0, ...list.splice(i, 1));
function fresh(d: Draft) {
  const copy = structuredClone(d);
  for (const c of copy.chapters) {
    delete c.id;
    for (const l of c.lessons) delete l.id;
  }
  return copy;
}
export function TeacherEditor({ initial, classes, back, access, position }: Props) {
  const [range, setRange] = useState(access);
  const persisted = useRef(initial.id ? access : undefined);
  function configure(value: Access) {
    setRange(value);
    change(() => {});
  }

  const [d, set] = useState<Draft>(() =>
    initial.id || initial.chapters.length
      ? initial
      : { ...initial, chapters: [{ title: '第一章', lessons: [emptyLesson()] }] },
  );
  const [info, setup] = useState(!initial.id),
    [dirty, mark] = useState(!initial.id);
  const [ci, chapter] = useState(position?.ci ?? 0),
    [li, lesson] = useState(position?.li ?? 0);
  const [panel, open] = useState<Panel>(),
    [videoIndex, videoAt] = useState(-1),
    [replace, replaceAt] = useState(-1),
    [source, method] = useState<'url' | 'file'>('url');
  const [note, msg] = useState(''),
    [error, fail] = useState(''),
    [modalError, warn] = useState('');
  const [busy, lock] = useState(false),
    [saving, writing] = useState(false),
    [conflict, stale] = useState(false);
  const [preview, show] = useState<Course>(),
    [checks, issues] = useState<Issue[]>([]);
  const [catalog, courses] = useState<Named[]>([]),
    [support, capacity] = useState<Support>(),
    [links, resources] = useState<Record<string, PublicLink>>({});
  const [search, filter] = useState(''),
    [history, undo] = useState<Draft>(),
    [collapsed, collapse] = useState<number[]>([]);
  const [drag, grab] = useState<{ i: number; j?: number }>();
  const writingRef = useRef(false),
    epoch = useRef(0);
  const active = range ? { id: '', name: '全校' } : classes.find((c) => c.id === d.class_id),
    current = d.chapters[ci]?.lessons[li];
  const lessons = d.chapters.flatMap((c) => c.lessons);
  const complete = lessons.filter((l) => !problem(l)).length;
  const canSave =
    !!active &&
    !!d.title.trim() &&
    d.chapters.every((c) => c.title.trim() && c.lessons.every((l) => l.title.trim()));
  useEffect(() => {
    api<Named[]>(root + '/catalog')
      .then(courses)
      .catch((e) => fail(e.message));
    api(root + '/public/catalog')
      .then(resources)
      .catch((e) => fail(e.message));
  }, []);
  useEffect(() => {
    let live = true;
    capacity(undefined);
    if (d.course_id)
      supportFor(d.course_id)
        .then((v) => {
          if (live) capacity(v);
        })
        .catch(() => {
          if (live) capacity({ known: false, skills: [] });
        });
    return () => {
      live = false;
    };
  }, [d.course_id]);
  useEffect(() => {
    if (!dirty && !busy && !panel) return;
    function leave(e: BeforeUnloadEvent) {
      e.preventDefault();
      e.returnValue = true;
    }
    function navigate(e: MouseEvent) {
      if (
        e.target instanceof Element &&
        e.target.closest('a[href^="#"]') &&
        (busy || !confirm('离开将放弃尚未保存的内容，继续？'))
      ) {
        e.preventDefault();
        e.stopPropagation();
      }
    }
    window.addEventListener('beforeunload', leave);
    document.addEventListener('click', navigate, true);
    return () => {
      window.removeEventListener('beforeunload', leave);
      document.removeEventListener('click', navigate, true);
    };
  }, [dirty, busy, panel]);
  function change(fn: (draft: Draft) => void) {
    epoch.current++;
    set((old) => {
      const x = structuredClone(old);
      fn(x);
      return x;
    });
    mark(true);
    fail('');
    msg('');
  }
  function update(fn: (l: Lesson) => void) {
    change((x) => fn(x.chapters[ci].lessons[li]));
  }
  function focus(i: number, j = 0) {
    chapter(i);
    lesson(j);
    collapse((a) => a.filter((n) => n !== i));
  }
  function close() {
    open(undefined);
    warn('');
    replaceAt(-1);
    videoAt(-1);
    method('url');
    filter('');
  }
  function start(mode: Panel, index = -1) {
    close();
    if (mode === 'video') videoAt(index);
    if (mode === 'files') replaceAt(index);
    open(mode);
  }
  function remove(fn: (x: Draft) => void, i = ci, j = li) {
    if (!confirm('确认移除此项？可撤销最近一次删除。')) return;
    undo(d);
    change(fn);
    focus(i, j);
  }
  function revert() {
    if (!history || !confirm('恢复至最近一次删除前，之后的编辑也会撤销。继续？')) return;
    const copy = fresh(history);
    change((x) => Object.assign(x, copy, { id: x.id, revision: x.revision }));
    undo(undefined);
    collapse([]);
    focus(0);
  }
  async function save(action: 'auto' | 'save' | 'preview' | 'publish') {
    if (writingRef.current || conflict) return;
    if (!canSave) {
      fail(range ? '请填写课程、章节和课时名称' : '请填写课程名称、有效班级和章节、课时名称');
      return;
    }
    const token = epoch.current;
    writingRef.current = true;
    writing(true);
    if (action !== 'auto') lock(true);
    fail('');
    warn('');
    try {
      const saved = await api<Course>(root + (d.id ? '/' + d.id : ''), d.id ? 'PUT' : 'POST', d);
      if (range && range !== persisted.current) {
        const { subject, selectable, reusable } = range;
        try {
          const updated = await api<{ revision: number }>(
            '/school-courses/' + saved.id + '/availability',
            'PUT',
            { revision: saved.revision, subject, selectable, reusable },
          );
          saved.revision = updated.revision;
          persisted.current = range;
        } catch (e) {
          // Content was already committed. Retain its revision so retry cannot create another draft.
          set((x) => ({ ...fresh(x), id: saved.id, revision: saved.revision }));
          mark(true);
          if (e instanceof ApiError && e.status === 409) throw e;
          throw Error('课程内容已保存，分类或开放范围未保存，请重试。' + (e as Error).message);
        }
      }
      if (token === epoch.current) {
        set(saved);
        mark(false);
        msg(
          '草稿已保存 · ' +
            new Date().toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' }),
        );
      } else {
        set((x) => ({ ...fresh(x), id: saved.id, revision: saved.revision }));
      }
      if (action === 'preview') show(saved);
      if (action === 'publish') {
        await api(root + '/' + saved.id + '/publish', 'POST', { revision: saved.revision });
        back();
      }
    } catch (e) {
      const problem = (e as Error).message;
      if (e instanceof ApiError && e.status === 409) {
        stale(true);
        fail('课程已被更新，请重新加载。当前修改未覆盖他人的版本。');
        close();
      } else if (action === 'publish') {
        warn(problem);
        fail(problem);
      } else fail('保存失败：' + problem);
    } finally {
      writingRef.current = false;
      writing(false);
      if (action !== 'auto') lock(false);
    }
  }
  useEffect(() => {
    if (info || panel || preview || busy || saving || !dirty || !canSave || error || conflict)
      return;
    const timer = setTimeout(() => void save('auto'), 2400);
    return () => clearTimeout(timer);
  }, [d, range, info, panel, preview, busy, saving, dirty, error, canSave, conflict]);
  async function check() {
    if (saving || busy) return;
    const problems = inspect(d, classes);
    if (range) {
      if (!range.subject.trim())
        problems.push({ chapter: -1, lesson: -1, text: '未设置学科分类', tip: true });
      if (!d.description.trim())
        problems.push({ chapter: -1, lesson: -1, text: '未填写课程简介', tip: true });
      d.chapters.forEach((c, chapter) =>
        c.lessons.forEach((l, lesson) => {
          if (
            support?.known &&
            support.skills.some((s) => l.skill_ids.includes(s.id) && !s.practice)
          )
            problems.push({ chapter, lesson, text: '部分知识点缺少练习题', tip: true });
          if (l.videos?.some((v) => !v.duration_seconds))
            problems.push({ chapter, lesson, text: '部分视频未填写时长', tip: true });
          if (!l.extensions?.length)
            problems.push({ chapter, lesson, text: '未添加拓展阅读', tip: true });
        }),
      );
    }
    issues(problems);
    start('publish');
    lock(true);
    try {
      issues([...problems, ...(await checkFiles(d))]);
    } finally {
      lock(false);
    }
  }
  function locate(item: Issue) {
    close();
    setup(item.chapter < 0);
    if (item.chapter >= 0) focus(item.chapter, Math.max(0, item.lesson));
    requestAnimationFrame(() =>
      document
        .querySelector(item.chapter < 0 ? '.te-info' : '.te-detail')
        ?.scrollIntoView({ block: 'start' }),
    );
  }
  function switchCourse(id: string) {
    if (id === d.course_id) return;
    if (
      lessons.some((l) => l.skill_ids.length) &&
      !confirm('课程知识库对整门课生效，切换会清除所有课时已选知识点。继续？')
    )
      return;
    change((x) => {
      x.course_id = id || null;
      x.chapters.forEach((c) => c.lessons.forEach((l) => (l.skill_ids = [])));
    });
  }
  const library = (
    <label>
      关联课程知识库
      <select value={d.course_id || ''} onChange={(e) => switchCourse(e.target.value)}>
        <option value="">暂不关联知识库</option>
        {catalog.map((c) => (
          <option key={c.id} value={c.id}>
            {c.name}
            {c.status === 'draft' ? '（候选）' : ''}
          </option>
        ))}
      </select>
    </label>
  );
  function addChapter() {
    if (d.chapters.length >= 50) return;
    change((x) => x.chapters.push({ title: '第 ' + (x.chapters.length + 1) + ' 章', lessons: [] }));
    focus(d.chapters.length);
  }
  function addLesson(i: number) {
    change((x) => x.chapters[i].lessons.push(emptyLesson()));
    focus(i, d.chapters[i].lessons.length);
  }
  function transfer(i: number, j: number, k: number, pos: number) {
    if (i !== k && d.chapters[k].lessons.length >= 100) {
      fail('单章最多 100 课时');
      return;
    }
    change((x) => {
      const [l] = x.chapters[i].lessons.splice(j, 1);
      x.chapters[k].lessons.splice(pos, 0, l);
    });
    focus(k, Math.min(pos, d.chapters[k].lessons.length - (i === k ? 1 : 0)));
  }
  function shift(i: number, k: number) {
    change((x) => move(x.chapters, i, k));
    collapse([]);
    focus(k);
  }
  function drop(i: number, j?: number) {
    if (!drag) return;
    if (drag.j === undefined) shift(drag.i, i);
    else transfer(drag.i, drag.j, i, j ?? d.chapters[i].lessons.length);
    grab(undefined);
  }
  function detach(l: Lesson, index: number) {
    const [asset] = l.resources.splice(index, 1);
    l.videos = l.videos?.filter((v) => v.version_id !== asset.version_id);
    l.videos?.forEach((v) => {
      if (v.caption_id === asset.version_id) v.caption_id = '';
    });
  }
  function attach(files: Asset[]) {
    if (!current) return;
    const incoming = files.filter(
      (r, i) =>
        files.findIndex((a) => a.resource_id === r.resource_id) === i &&
        !current.resources.some((o, k) => k !== replace && o.resource_id === r.resource_id),
    );
    if (!incoming.length) {
      warn('已在本课时中，请选择其他文件');
      return;
    }
    if (incoming.length + current.resources.length - (replace >= 0 ? 1 : 0) > 20) {
      warn('每节最多 20 份资料，请减少选择');
      return;
    }
    update((l) => {
      if (replace >= 0) detach(l, replace);
      for (const r of incoming) {
        l.resources.splice(replace >= 0 ? replace : l.resources.length, 0, r);
        if (r.kind === 'video')
          (l.videos ??= []).push({
            source_type: 'local',
            version_id: r.version_id,
            title: r.title,
            source_url: '',
            source_license: '见资料库来源及许可',
            duration_seconds: 0,
            required: false,
          });
      }
      if (!mainMaterial(l.resources[0])) {
        const i = l.resources.findIndex(mainMaterial);
        if (i > 0) move(l.resources, i, 0);
      }
    });
    close();
  }
  function applyVideo(v: Video) {
    if (
      current?.videos?.some(
        (r, i) =>
          i !== videoIndex &&
          (v.version_id ? r.version_id === v.version_id : r.source_url === v.source_url),
      )
    ) {
      warn('当前课时已添加这个视频');
      return;
    }
    update((l) => {
      const list = (l.videos ??= []);
      list.splice(videoIndex < 0 ? list.length : videoIndex, videoIndex < 0 ? 0 : 1, v);
    });
    close();
  }
  const missing = checks.filter((x) => !x.tip),
    tips = checks.filter((x) => x.tip);
  const selected = support?.skills.filter((s) => current?.skill_ids.includes(s.id)) || [];
  const summary = (
    <div className="te-row">
      <b>{d.title || '未命名课程'}</b>
      <small>
        {range ? (
          <>
            {range.subject || '全校课程'} · 第 {range.number} 版草稿 ·{' '}
          </>
        ) : (
          <>
            {active?.name || '未选班级'} · {d.mode === 'class_required' ? '班级必修' : '班级选修'}{' '}
            ·{' '}
          </>
        )}
        {d.chapters.length} 章 · {lessons.length} 课时
        {range && <> · {lessons.reduce((n, l) => n + (l.videos?.length || 0), 0)} 个视频</>}
      </small>
    </div>
  );
  if (preview)
    return (
      <>
        <div className="oc-row">
          <button onClick={() => show(undefined)}>← 返回编辑</button>
          <b>学生视角预览</b>
          <small>不会生成学习记录</small>
        </div>
        <Player
          student={false}
          course={preview}
          previewIndex={Math.max(0, lessons.indexOf(current))}
        />
      </>
    );
  return (
    <fieldset disabled={busy && !panel} className="te-editor">
      {position?.message && <p role="status">{position.message}</p>}
      <div className="te-row te-top">
        <button
          onClick={() => {
            if (!dirty || confirm('放弃尚未保存的修改？')) back();
          }}
          disabled={saving}
        >
          ← 返回
        </button>
        <nav aria-label="开课步骤">
          <button aria-current={info ? 'step' : undefined} onClick={() => setup(true)}>
            1 课程信息
          </button>
          <button
            aria-current={!info && !panel ? 'step' : undefined}
            onClick={() => {
              if (active && d.title.trim()) setup(false);
              else fail(range ? '请先填写课程名称' : '请先填写名称和班级');
            }}
          >
            2 教学内容
          </button>
          <button
            aria-current={panel === 'publish' ? 'step' : undefined}
            disabled={saving || conflict}
            onClick={check}
          >
            3 预览发布
          </button>
        </nav>
        <small role="status">
          {saving
            ? '正在保存…'
            : dirty
              ? !info && !panel && canSave && !error && !conflict
                ? '等待自动保存…'
                : '有未保存的修改'
              : note || (d.id ? '草稿已保存' : '新建课程')}
        </small>
      </div>
      {error && (
        <p role="alert" className="error">
          {error}{' '}
          {conflict && (
            <button
              onClick={() => {
                if (confirm('放弃本页未保存内容并重新加载？')) location.reload();
              }}
            >
              重新加载
            </button>
          )}
        </p>
      )}
      {info ? (
        <section className="card te-info">
          <h2>{initial.id ? '编辑课程信息' : range ? '创建全校课程' : '创建课程'}</h2>
          <label>
            课程名称
            <input
              maxLength={150}
              placeholder="例如：Python 程序设计基础"
              value={d.title}
              onChange={(e) => {
                const v = e.target.value;
                change((x) => (x.title = v));
              }}
            />
          </label>
          {range ? (
            <label>
              学科分类
              <input
                maxLength={60}
                placeholder="例如：人工智能"
                value={range.subject}
                onChange={(e) => configure({ ...range, subject: e.target.value })}
              />
            </label>
          ) : (
            <>
              <label>
                授课班级
                <select
                  value={d.class_id || ''}
                  onChange={(e) => {
                    const v = e.target.value;
                    if (
                      lessons.some((l) => l.resources.length) &&
                      !confirm('换班后原班级资料可能无法使用，请重新检查。继续？')
                    )
                      return;
                    change((x) => (x.class_id = v));
                  }}
                >
                  <option value="">请选择班级</option>
                  {classes.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.name}
                    </option>
                  ))}
                </select>
              </label>
              <h4>课程类型</h4>
              <div className="te-choices">
                {(['class_required', 'class_optional'] as const).map((m, i) => (
                  <button
                    key={m}
                    aria-pressed={d.mode === m}
                    onClick={() => change((x) => (x.mode = m))}
                  >
                    {i ? '班级选修' : '班级必修'}
                    <small>{i ? '学生自主选择是否加入' : '全班学生自动加入'}</small>
                  </button>
                ))}
              </div>
            </>
          )}
          <label>
            课程简介（选填）
            <textarea
              maxLength={3000}
              placeholder="学生能学到什么？"
              value={d.description}
              onChange={(e) => {
                const v = e.target.value;
                change((x) => (x.description = v));
              }}
            />
          </label>
          <details>
            <summary>更多设置</summary>
            {library}
            <RelatedMooc courseId={d.course_id} editor />
            <small>关联后可为课时配置测验、答疑和学习规划。</small>
            <label>
              先修建议
              <textarea
                maxLength={500}
                value={d.prerequisites}
                onChange={(e) => {
                  const v = e.target.value;
                  change((x) => (x.prerequisites = v));
                }}
              />
            </label>
          </details>
          <div className="te-row">
            <button disabled={saving || conflict} onClick={() => save('save')}>
              保存草稿
            </button>
            <button
              className="primary"
              disabled={!active || !d.title.trim() || saving}
              onClick={() => {
                fail('');
                setup(false);
              }}
            >
              下一步：添加内容
            </button>
          </div>
        </section>
      ) : (
        <>
          <section className="card te-row">
            {summary}
            <button onClick={() => setup(true)}>编辑课程信息</button>
          </section>
          <div className="te-work">
            <aside className="card te-outline">
              <div className="te-row">
                <h3>课程目录</h3>
                <button disabled={d.chapters.length >= 50} onClick={addChapter}>
                  ＋ 添加章节
                </button>
              </div>
              <small>
                已完善 {complete} / {lessons.length} 课时
              </small>
              <progress value={complete} max={lessons.length || 1} />
              {d.chapters.map((c, i) => (
                <section
                  key={i}
                  onDragOver={(e) => e.preventDefault()}
                  onDrop={(e) => {
                    e.preventDefault();
                    drop(i);
                  }}
                >
                  <div className="te-node">
                    <button
                      draggable
                      onDragStart={() => grab({ i })}
                      onDragEnd={() => grab(undefined)}
                      aria-expanded={!collapsed.includes(i)}
                      onClick={() =>
                        collapse(
                          collapsed.includes(i)
                            ? collapsed.filter((k) => k !== i)
                            : [...collapsed, i],
                        )
                      }
                    >
                      {collapsed.includes(i) ? '▸' : '▾'} {c.title || '未命名章节'}
                    </button>
                    <details>
                      <summary aria-label={'章节操作 ' + (i + 1)}>•••</summary>
                      <div>
                        <button
                          onClick={() => {
                            const v = prompt('章节名称', c.title);
                            if (v?.trim())
                              change((x) => (x.chapters[i].title = v.trim().slice(0, 150)));
                          }}
                        >
                          重命名
                        </button>
                        <button disabled={!i} onClick={() => shift(i, i - 1)}>
                          上移
                        </button>
                        <button
                          disabled={i === d.chapters.length - 1}
                          onClick={() => shift(i, i + 1)}
                        >
                          下移
                        </button>
                        <button onClick={() => remove((x) => x.chapters.splice(i, 1), 0, 0)}>
                          删除章节
                        </button>
                      </div>
                    </details>
                  </div>
                  {!collapsed.includes(i) && (
                    <>
                      {c.lessons.map((l, j) => (
                        <div
                          className="te-node te-lesson"
                          key={j}
                          onDrop={(e) => {
                            e.preventDefault();
                            e.stopPropagation();
                            drop(i, j);
                          }}
                        >
                          <button
                            draggable
                            onDragStart={() => grab({ i, j })}
                            onDragEnd={() => grab(undefined)}
                            aria-pressed={i === ci && j === li}
                            onClick={() => focus(i, j)}
                            title={problem(l) || '已有教学内容'}
                          >
                            {!problem(l)
                              ? '✓'
                              : l.resources.some((r) => r.unavailable)
                                ? '⚠'
                                : '○'}{' '}
                            {i + 1}.{j + 1} {l.title || '未命名'}
                          </button>
                          <details>
                            <summary aria-label={'课时操作 ' + (i + 1) + '.' + (j + 1)}>
                              •••
                            </summary>
                            <div>
                              <button
                                onClick={() => {
                                  const v = prompt('课时名称', l.title);
                                  if (v?.trim())
                                    change(
                                      (x) =>
                                        (x.chapters[i].lessons[j].title = v.trim().slice(0, 150)),
                                    );
                                }}
                              >
                                重命名
                              </button>
                              <button
                                disabled={c.lessons.length >= 100 || lessons.length >= 300}
                                onClick={() => {
                                  change((x) =>
                                    x.chapters[i].lessons.splice(j + 1, 0, duplicate(l)),
                                  );
                                  focus(i, j + 1);
                                }}
                              >
                                复制课时
                              </button>
                              <button disabled={!j} onClick={() => transfer(i, j, i, j - 1)}>
                                上移
                              </button>
                              <button
                                disabled={j === c.lessons.length - 1}
                                onClick={() => transfer(i, j, i, j + 1)}
                              >
                                下移
                              </button>
                              <select
                                aria-label="移动到其他章节"
                                value=""
                                onChange={(e) =>
                                  transfer(
                                    i,
                                    j,
                                    Number(e.target.value),
                                    d.chapters[Number(e.target.value)].lessons.length,
                                  )
                                }
                              >
                                <option value="" disabled>
                                  移动到其他章节
                                </option>
                                {d.chapters.map(
                                  (ch, k) =>
                                    k !== i && (
                                      <option key={k} value={k}>
                                        {ch.title}
                                      </option>
                                    ),
                                )}
                              </select>
                              <button
                                onClick={() =>
                                  remove(
                                    (x) => x.chapters[i].lessons.splice(j, 1),
                                    i,
                                    Math.max(0, j - 1),
                                  )
                                }
                              >
                                删除课时
                              </button>
                            </div>
                          </details>
                        </div>
                      ))}
                      <button
                        disabled={lessons.length >= 300 || c.lessons.length >= 100}
                        onClick={() => addLesson(i)}
                      >
                        ＋ 添加课时
                      </button>
                    </>
                  )}
                </section>
              ))}
              {history && <button onClick={revert}>撤销删除</button>}
            </aside>
            <section className="card te-detail">
              {!current ? (
                <p>在课程目录中添加章节和课时即可开始。</p>
              ) : (
                <>
                  <div className="te-row">
                    <h3>
                      编辑课时 · {ci + 1}.{li + 1}
                    </h3>
                    <button disabled={saving || conflict} onClick={() => save('preview')}>
                      预览本节
                    </button>
                  </div>
                  <label>
                    课时名称
                    <input
                      maxLength={150}
                      value={current.title}
                      onChange={(e) => {
                        const v = e.target.value;
                        update((l) => (l.title = v));
                      }}
                    />
                  </label>
                  <div className="oc-row">
                    课时要求
                    {[true, false].map((v) => (
                      <label key={String(v)} className="te-check">
                        <input
                          type="radio"
                          name="required"
                          checked={current.required === v}
                          onChange={() => update((l) => (l.required = v))}
                        />
                        {v ? '必学（计入课程进度）' : '选学'}
                      </label>
                    ))}
                  </div>
                  <h4>教学内容</h4>
                  <div className="te-choices">
                    <button onClick={() => start('video')}>＋ 添加视频</button>
                    <button onClick={() => start('files')}>＋ 添加资料</button>
                    <button onClick={() => start('reading')}>＋ 拓展阅读</button>
                  </div>
                  {problem(current) && <p className="te-hint">{problem(current)}</p>}
                  {current.videos?.map((v, i) => (
                    <div className="te-item" key={i}>
                      <strong>▶ {v.title}</strong>
                      <small>
                        {v.required ? '必学' : '选学'}{' '}
                        {v.duration_seconds ? duration(v.duration_seconds) : ''}
                      </small>
                      <button onClick={() => start('video', i)}>编辑视频</button>
                      <button
                        disabled={!i}
                        onClick={() => update((l) => move(l.videos!, i, i - 1))}
                      >
                        上移
                      </button>
                      <button
                        onClick={() =>
                          remove((x) => {
                            const l = x.chapters[ci].lessons[li];
                            l.videos!.splice(i, 1);
                            if (v.version_id)
                              l.resources = l.resources.filter(
                                (a) => a.version_id !== v.version_id,
                              );
                          })
                        }
                      >
                        移除
                      </button>
                    </div>
                  ))}
                  {current.resources.map((r, k) => (
                    <div key={r.resource_id} className="te-item">
                      <strong>
                        {r.kind === 'video' ? '视频文件' : k === 0 ? '主要讲义' : '附件'} ·{' '}
                        {r.title}
                      </strong>
                      {!r.unavailable && (
                        <a href={download(r)} target="_blank" rel="noreferrer">
                          查看 ↗
                        </a>
                      )}
                      {k > 0 && mainMaterial(r) && r.kind === 'text' && (
                        <button onClick={() => update((l) => move(l.resources, k, 0))}>
                          设为主要讲义
                        </button>
                      )}
                      <button
                        onClick={() => {
                          start(r.kind === 'video' ? 'video' : 'files', k);
                          replaceAt(k);
                          videoAt(-1);
                          method('file');
                        }}
                      >
                        替换
                      </button>
                      <button onClick={() => remove((x) => detach(x.chapters[ci].lessons[li], k))}>
                        移除
                      </button>
                    </div>
                  ))}
                  {current.extensions?.map((k) => (
                    <div className="te-item" key={k}>
                      <a target="_blank" rel="noreferrer" href={links[k]?.url}>
                        ↗ {links[k]?.title || k}
                      </a>
                      <button
                        onClick={() =>
                          remove((x) => {
                            const l = x.chapters[ci].lessons[li];
                            l.extensions = l.extensions?.filter((id) => id !== k);
                          })
                        }
                      >
                        移除
                      </button>
                    </div>
                  ))}
                  <div className="te-smart">
                    <div className="te-row">
                      <strong>智能学习设置 · 选填</strong>
                      <button onClick={() => start('skills')}>
                        {current.skill_ids.length ? '编辑知识点' : '关联知识点'}
                      </button>
                    </div>
                    {!current.skill_ids.length ? (
                      <small>关联后可配置随堂测验、答疑和学习规划。不影响正常发布。</small>
                    ) : !support?.known ? (
                      <p>已关联 {current.skill_ids.length} 项，暂未确认题库和资料状态。</p>
                    ) : (
                      <>
                        {selected.map(s=><Prep key={s.id} cid={d.course_id!} sid={s.id} name={s.name}/>)}
                        <p>
                          已发布练习 {selected.reduce((n, s) => n + (s.practice || 0), 0)} 题 · AI
                          答疑资料覆盖 {selected.filter((s) => s.materials).length}/
                          {selected.length} 个知识点
                        </p>
                        <small>
                          {support.project
                            ? '项目课按教师量规学习'
                            : selected.some((s) => s.diagnostic)
                              ? '完成可用初测后可制定学习计划'
                              : '暂无初测题，暂不能据此制定计划'}
                          。
                          {support.cloud === 'not_configured' || support.cloud === 'missing_key'
                            ? '云端答疑未配置。'
                            : ''}
                          实际可用题量以学生端为准。
                        </small>
                      </>
                    )}
                  </div>
                  {lessons.indexOf(current) < lessons.length - 1 && (
                    <button
                      onClick={() => {
                        const next = lessons[lessons.indexOf(current) + 1];
                        const i = d.chapters.findIndex((c) => c.lessons.includes(next));
                        focus(i, d.chapters[i].lessons.indexOf(next));
                      }}
                    >
                      下一节 →
                    </button>
                  )}
                </>
              )}
            </section>
          </div>
          <footer className="te-row">
            <small>{lessons.length - complete} 课时待完善</small>
            <button disabled={saving || conflict} onClick={() => save('save')}>
              保存草稿
            </button>
            <button disabled={saving || conflict} onClick={() => save('preview')}>
              学生预览
            </button>
            <button className="primary" disabled={saving || conflict} onClick={check}>
              发布课程
            </button>
          </footer>
        </>
      )}
      {panel && (
        <Modal title={titles[panel]} close={close} locked={busy}>
          {panel === 'publish' ? (
            <>
              {summary}
              {busy ? (
                <p>正在检查资料版本与访问范围…</p>
              ) : (
                <>
                  <h4>
                    {missing.length
                      ? '需要处理（' + missing.length + '）'
                      : '✓ 基本信息与教学内容检查通过'}
                  </h4>
                  {missing.map((p, i) => (
                    <div className="te-item" key={i}>
                      <span>
                        {p.chapter >= 0
                          ? p.chapter + 1 + (p.lesson >= 0 ? '.' + (p.lesson + 1) : '') + ' '
                          : ''}
                        {p.text}
                      </span>
                      <button onClick={() => locate(p)}>去完善</button>
                    </div>
                  ))}
                  {!!tips.length && (
                    <details>
                      <summary>优化建议（{tips.length}，不影响发布）</summary>
                      {tips.map((p, i) => (
                        <p key={i}>
                          {p.chapter < 0 ? '课程信息' : p.chapter + 1 + '.' + (p.lesson + 1)}{' '}
                          {p.text} <button onClick={() => locate(p)}>去设置</button>
                        </p>
                      ))}
                    </details>
                  )}
                  {range ? (
                    <>
                      <SchoolCourseSettings value={range} onChange={configure} />
                      <p>发布后课程结构锁定，可创建新版继续修改。</p>
                      <button
                        disabled={conflict || !canSave}
                        onClick={() => {
                          close();
                          void save('save');
                        }}
                      >
                        仅保存草稿
                      </button>
                      <button
                        disabled={conflict || !canSave}
                        onClick={() => {
                          close();
                          void save('preview');
                        }}
                      >
                        学生预览
                      </button>
                    </>
                  ) : (
                    <p>发布后结构锁定。需要修改时请复制并修改，原课程和学习记录会保留。</p>
                  )}
                  <button
                    disabled={!!missing.length || conflict}
                    className="primary"
                    onClick={() => save('publish')}
                  >
                    确认发布
                  </button>
                </>
              )}
            </>
          ) : (
            current && (
              <>
                {panel === 'skills' && (
                  <>
                    {library}
            <RelatedMooc courseId={d.course_id} editor />
                    {d.course_id && (
                      <>
                        <input
                          placeholder="搜索知识点"
                          value={search}
                          onChange={(e) => filter(e.target.value)}
                        />
                        <div className="te-files">
                          {support?.skills
                            .filter((s) => s.name.includes(search))
                            .map((s) => (
                              <label className="te-check" key={s.id}>
                                <input
                                  type="checkbox"
                                  checked={current.skill_ids.includes(s.id)}
                                  disabled={
                                    current.skill_ids.length >= 50 &&
                                    !current.skill_ids.includes(s.id)
                                  }
                                  onChange={(e) => {
                                    const checked = e.target.checked;
                                    update(
                                      (l) =>
                                        (l.skill_ids = checked
                                          ? [...l.skill_ids, s.id]
                                          : l.skill_ids.filter((k) => k !== s.id)),
                                    );
                                  }}
                                />
                                {s.name}
                                <small>
                                  {support.known
                                    ? s.practice +
                                      ' 道练习 · ' +
                                      (s.materials ? '有辅导资料' : '缺辅导资料')
                                    : '状态待核对'}
                                </small>
                              </label>
                            ))}
                          {!support?.skills.length && <p>暂无可选知识点</p>}
                        </div>
                      </>
                    )}
                    <button className="primary" onClick={close}>
                      完成设置
                    </button>
                  </>
                )}
                {panel === 'reading' && (
                  <ReadingPicker
                    selected={current.extensions || []}
                    apply={(keys) => {
                      update((l) => (l.extensions = keys));
                      close();
                    }}
                  />
                )}
                {panel === 'video' && videoIndex < 0 && replace < 0 && (
                  <div className="oc-row">
                    <button
                      aria-pressed={source === 'url'}
                      disabled={busy}
                      onClick={() => method('url')}
                    >
                      视频链接
                    </button>
                    <button
                      disabled={busy}
                      aria-pressed={source === 'file'}
                      onClick={() => method('file')}
                    >
                      本地上传与资料库
                    </button>
                  </div>
                )}
                {panel === 'video' && source === 'url' && (
                  <VideoForm
                    lesson={current}
                    initial={current.videos?.[videoIndex]}
                    apply={applyVideo}
                    busy={busy}
                    lock={lock}
                  />
                )}
                {(panel === 'files' || (panel === 'video' && source === 'file')) && active && (
                  <FilePicker
                    single={replace >= 0}
                    cid={active.id}
                    className={active.name}
                    video={panel === 'video'}
                    busy={busy}
                    lock={lock}
                    attach={attach}
                  />
                )}
              </>
            )
          )}
          {modalError && <p role="alert">{modalError}</p>}
        </Modal>
      )}
    </fieldset>
  );
}
