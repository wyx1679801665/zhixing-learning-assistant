import { VideoEditor } from './VideoDesk';
import { LinkPicker } from './PublicLinks';
import { useEffect, useRef, useState } from 'react';
import { api } from '../api';
import { Asset, Course, Draft, Named, root, Lesson } from './model';
import { Player } from './Player';

function Order({
  index,
  size,
  move,
  remove,
}: {
  index: number;
  size: number;
  move: (to: number) => void;
  remove: () => void;
}) {
  return (
    <div className="oc-row oc-order">
      <button aria-label="上移" disabled={!index} onClick={() => move(index - 1)}>
        ↑
      </button>
      <button aria-label="下移" disabled={index === size - 1} onClick={() => move(index + 1)}>
        ↓
      </button>
      <button
        onClick={() => {
          if (confirm('确认移除此项？')) remove();
        }}
      >
        移除
      </button>
    </div>
  );
}

type Resource = { id: string; current_version: string; title: string; kind: string; mime: string };
function Picker({
  draft,
  add,
  lock,
}: {
  draft: Draft;
  add: (r: Asset) => void;
  lock: (busy: boolean) => void;
}) {
  const uploadPanel = useRef<HTMLDetailsElement>(null);
  const [query, search] = useState(''),
    [page, setPage] = useState(1),
    [version, refresh] = useState(0);
  const [items, setItems] = useState<Resource[]>([]),
    [more, setMore] = useState(false);
  const [message, notify] = useState(''),
    [busy, wait] = useState(false);
  useEffect(() => {
    let live = true;
    const timer = setTimeout(async () => {
      try {
        const scopes = [
          'scope=school',
          ...(draft.class_id ? ['scope=class&class_id=' + encodeURIComponent(draft.class_id)] : []),
        ];
        const groups = await Promise.all(
          scopes.map((s) =>
            api<Resource[]>(
              '/resources?status=published&' + s + '&page=' + page + '&q=' + encodeURIComponent(query),
            ),
          ),
        );
        if (live) {
          setItems(groups.flat().reverse());
          setMore(groups.some((g) => g.length === 50));
        }
      } catch (e) {
        if (live) notify((e as Error).message);
      }
    }, 220);
    return () => {
      live = false;
      clearTimeout(timer);
    };
  }, [draft.class_id, page, query, version]);
  function attach(r: Resource) {
    add({
      resource_id: r.id,
      version_id: r.current_version,
      title: r.title,
      kind: r.kind,
      mime: r.mime,
    });
  }
  async function upload(form: HTMLFormElement) {
    const data = new FormData(form),
      file = data.get('files') as File;
    if (!file.size || !String(data.get('source_license')).trim()) {
      notify('请选择文件并填写来源和使用许可');
      return;
    }
    if (
      !confirm(
        '将把资料发布至' +
          (draft.class_id ? '当前班级' : '全校') +
          '资料库。保存课程草稿前资料也可见，确认发布？',
      )
    )
      return;
    data.set('description', draft.title || file.name);
    data.set('tags', '课程学习');
    data.set('class_id', draft.class_id || '');
    data.set('cloud_allowed', 'false');
    wait(true);
    lock(true);
    notify('正在上传…');
    try {
      const [r] = await api('/resources', 'POST', data);
      if (r.error || !r.id) throw new Error(r.error || '上传失败');
      if (r.parse_status === 'queued') {
        notify('已上传，待解析完成后请到课程知识库的资料管理中发布，再回此处刷新。');
        return;
      }
      const saved = await api<Resource & { status: string }>('/resources/' + r.id);
      if (saved.status === 'withdrawn') throw new Error('同一资料已撤回，请在资料库核对后重新发布');
      if (saved.status !== 'published') await api('/resources/' + r.id + '/publish', 'POST');
      attach(saved);
      refresh((n) => n + 1);
      form.reset();
      notify('已发布并关联，请保存课程');
    } catch (e) {
      notify((e as Error).message);
    } finally {
      lock(false);
      wait(false);
    }
  }
  return (
    <div className="oc-picker">
      <button
        type="button"
        className="primary"
        onClick={() => {
          const panel = uploadPanel.current!;
          panel.open = true;
          const file = panel.querySelector('input[type=file]')!;
          file.setAttribute('accept', '.mp4,.webm,.mov');
          (file as HTMLInputElement).click();
          file.removeAttribute('accept');
          panel.scrollIntoView({ block: 'nearest' });
        }}
      >
        上传课程视频
      </button>
      <small> MP4 / WebM / MOV，单个不超过 200 MiB</small>
      <h4>从已发布资料中添加</h4>
      <div className="oc-row">
        <input
          type="search"
          placeholder="按标题或标签搜索资料"
          value={query}
          onChange={(e) => {
            search(e.target.value);
            setPage(1);
          }}
        />
        <button onClick={() => refresh((n) => n + 1)}>刷新资料</button>
      </div>
      <div className="oc-results">
        {items.map((r) => (
          <button key={r.id} onClick={() => attach(r)}>
            ＋ {r.title} · {r.kind === 'video' ? '视频' : r.kind === 'text' ? '讲义' : '附件'}
          </button>
        ))}
        {!items.length && <p>暂无匹配资料</p>}
      </div>
      {(more || page > 1) && (
        <div className="oc-row">
          <button disabled={page === 1} onClick={() => setPage(page - 1)}>
            上一页
          </button>
          {page}
          <button disabled={!more} onClick={() => setPage(page + 1)}>
            下一页
          </button>
        </div>
      )}
      <details ref={uploadPanel}>
        <summary>上传并发布新资料</summary>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            void upload(e.currentTarget);
          }}
        >
          <label>
            教学文件
            <input required type="file" name="files" />
          </label>
          <label>
            来源及使用许可
            <input
              name="source_license"
              required
              maxLength={1000}
              placeholder="例如：本人原创，授权班级学习"
            />
          </label>
          <button disabled={busy} type="submit">
            上传并发布资料
          </button>
        </form>
      </details>
      <p role="status">{message}</p>
    </div>
  );
}

export function CourseEditor({
  initial,
  classes,
  teacher,
  back,
}: {
  initial: Draft;
  classes: Named[];
  teacher: boolean;
  back: () => void;
}) {
  const [d, set] = useState<Draft>(initial),
    [dirty, mark] = useState(!initial.id);
  const [ci, chapter] = useState(0),
    [li, lesson] = useState(0);
  const [courses, catalog] = useState<Named[]>([]),
    [skills, setSkills] = useState<Named[]>([]);
  const [error, fail] = useState(''),
    [note, msg] = useState(''),
    [busy, wait] = useState(false),
    [preview, show] = useState<Course>();
  useEffect(() => {
    api(root + '/catalog')
      .then(catalog)
      .catch((e) => fail(e.message));
  }, []);
  useEffect(() => {
    let live = true;
    setSkills([]);
    if (d.course_id)
      api(root + '/catalog?course_id=' + encodeURIComponent(d.course_id))
        .then((x) => {
          if (live) setSkills(x);
        })
        .catch((e) => fail(e.message));
    return () => {
      live = false;
    };
  }, [d.course_id]);
  useEffect(() => {
    function warn(e: BeforeUnloadEvent) {
      e.preventDefault();
      e.returnValue = true;
    }
    function navigate(e: MouseEvent) {
      const link = e.target instanceof Element && e.target.closest('a[href^="#"]');
      if (link && !confirm('离开将放弃未保存的课程修改，继续？')) {
        e.preventDefault();
        e.stopPropagation();
      }
    }
    if (dirty) {
      window.addEventListener('beforeunload', warn);
      document.addEventListener('click', navigate, true);
    }
    return () => {
      window.removeEventListener('beforeunload', warn);
      document.removeEventListener('click', navigate, true);
    };
  }, [dirty]);
  function change(fn: (x: Draft) => void) {
    set((old) => {
      const copy = structuredClone(old);
      fn(copy);
      return copy;
    });
    mark(true);
    msg('');
    fail('');
  }
  function select(i: number, j: number) {
    chapter(i);
    lesson(j);
  }
  function update(fn: (l: Lesson) => void) {
    change((x) => fn(x.chapters[ci].lessons[li]));
  }
  async function save(action: 'save' | 'publish' | 'preview') {
    if (
      !d.title.trim() ||
      d.chapters.some((c) => !c.title.trim() || c.lessons.some((l) => !l.title.trim()))
    ) {
      fail('请填写课程、章节和课时名称');
      return;
    }
    if (
      action === 'publish' &&
      !confirm(
        '确认发布至' +
          (classes.find((c) => c.id === d.class_id)?.name || '校级课程库（按已保存范围开放，新版会停止旧版选课和引用）') +
          '？发布后结构锁定，修改需复制开课。',
      )
    )
      return;
    wait(true);
    fail('');
    msg('');
    try {
      const saved = await api<Course>(root + (d.id ? '/' + d.id : ''), d.id ? 'PUT' : 'POST', d);
      set(saved);
      mark(false);
      msg('草稿已保存 · 版本 ' + saved.revision);
      if (action === 'preview') show(saved);
      if (action === 'publish') {
        await api(root + '/' + saved.id + '/publish', 'POST', { revision: saved.revision });
        back();
      }
    } catch (e) {
      fail((e as Error).message);
    } finally {
      wait(false);
    }
  }
  const current = d.chapters[ci]?.lessons[li];
  if (preview)
    return (
      <>
        <button onClick={() => show(undefined)}>← 返回编辑</button>
        <h2>{preview.title} · 学生视角预览</h2>
        <Player student={false} course={preview} />
      </>
    );
  return (
    <fieldset disabled={busy} className="oc-editor">
      <div className="oc-row oc-tools">
        <button
          onClick={() => {
            if (!dirty || confirm('放弃未保存的修改？')) back();
          }}
        >
          ← 返回
        </button>
        <b>{d.id ? '编辑课程' : '新建课程'}</b>
        <small>{dirty ? '尚未保存' : note}</small>
        <button onClick={() => save('save')}>保存草稿</button>
        <button onClick={() => save('preview')}>保存并预览</button>
        <button className="primary" onClick={() => save('publish')}>
          发布课程
        </button>
      </div>
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      <section className="card">
        <h3>基本信息</h3>
        <div className="oc-fields">
          <label>
            课程名称
            <input
              maxLength={150}
              value={d.title}
              onChange={(e) => {
                const v = e.target.value;
                change((x) => (x.title = v));
              }}
            />
          </label>
          <label>
            关联基础课程
            <select
              value={d.course_id || ''}
              onChange={(e) => {
                const v = e.target.value;
                if (
                  d.chapters.some((c) => c.lessons.some((l) => l.skill_ids.length)) &&
                  !confirm('切换将清除已选知识点，继续？')
                )
                  return;
                change((x) => {
                  x.course_id = v || null;
                  x.chapters.forEach((c) => c.lessons.forEach((l) => (l.skill_ids = [])));
                });
              }}
            >
              <option value="">独立开课</option>
              {courses.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name}
                  {c.status === 'draft' ? '（候选目录）' : ''}
                </option>
              ))}
            </select>
          </label>
          {teacher && (
            <>
              <label>
                授课班级
                <select
                  value={d.class_id || ''}
                  onChange={(e) => {
                    const v = e.target.value;
                    change((x) => (x.class_id = v));
                  }}
                >
                  <option disabled value="">
                    选择班级
                  </option>
                  {classes.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.name}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                课程性质
                <select
                  value={d.mode}
                  onChange={(e) => {
                    const v = e.target.value as Draft['mode'];
                    change((x) => (x.mode = v));
                  }}
                >
                  <option value="class_required">班级必修</option>
                  <option value="class_optional">班级选修</option>
                </select>
              </label>
            </>
          )}
          <label>
            课程简介
            <textarea
              maxLength={3000}
              value={d.description}
              onChange={(e) => {
                const v = e.target.value;
                change((x) => (x.description = v));
              }}
            />
          </label>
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
        </div>
      </section>
      <div className="oc-split">
        <section className="card">
          <h3>章节编排</h3>
          {d.chapters.map((c, i) => (
            <div key={i} className="oc-chapter">
              <input
                aria-label={'章节名称 ' + (i + 1)}
                maxLength={150}
                value={c.title}
                onChange={(e) => {
                  const v = e.target.value;
                  change((x) => (x.chapters[i].title = v));
                }}
              />
              <Order
                index={i}
                size={d.chapters.length}
                move={(to) => {
                  change((x) => x.chapters.splice(to, 0, ...x.chapters.splice(i, 1)));
                  select(to, 0);
                }}
                remove={() => {
                  change((x) => x.chapters.splice(i, 1));
                  select(0, 0);
                }}
              />
              {c.lessons.map((l, j) => (
                <div key={j}>
                  <button
                    className="oc-line"
                    aria-pressed={ci === i && li === j}
                    onClick={() => select(i, j)}
                  >
                    {i + 1}.{j + 1} {l.title || '未命名'} · {l.required ? '必学' : '选学'}
                  </button>
                  <Order
                    index={j}
                    size={c.lessons.length}
                    move={(to) => {
                      change((x) => {
                        const a = x.chapters[i].lessons;
                        a.splice(to, 0, ...a.splice(j, 1));
                      });
                      select(i, to);
                    }}
                    remove={() => {
                      change((x) => x.chapters[i].lessons.splice(j, 1));
                      select(i, 0);
                    }}
                  />
                </div>
              ))}
              <button
                onClick={() => {
                  change((x) =>
                    x.chapters[i].lessons.push({
                      title: '新课时',
                      required: true,
                      skill_ids: [],
                      resources: [],
                    }),
                  );
                  select(i, c.lessons.length);
                }}
              >
                ＋ 添加课时
              </button>
            </div>
          ))}
          <button
            onClick={() => {
              change((x) =>
                x.chapters.push({ title: '第 ' + (x.chapters.length + 1) + ' 章', lessons: [] }),
              );
              select(d.chapters.length, 0);
            }}
          >
            ＋ 添加章节
          </button>
        </section>
        <section className="card">
          <h3>课时设计</h3>
          {!current ? (
            <p>添加章节和课时后，在这里编排视频与讲义。</p>
          ) : (
            <>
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
              <label className="oc-check">
                <input
                  type="checkbox"
                  checked={current.required}
                  onChange={(e) => {
                    const v = e.target.checked;
                    update((l) => (l.required = v));
                  }}
                />
                必学课时，计入完成进度
              </label>
              {!!skills.length && (
                <details>
                  <summary>关联知识点（已选 {current.skill_ids.length}）</summary>
                  {skills.map((s) => (
                    <label className="oc-check" key={s.id}>
                      <input
                        type="checkbox"
                        checked={current.skill_ids.includes(s.id)}
                        onChange={(e) => {
                          const v = e.target.checked;
                          update(
                            (l) =>
                              (l.skill_ids = v
                                ? [...l.skill_ids, s.id]
                                : l.skill_ids.filter((id) => id !== s.id)),
                          );
                        }}
                      />
                      {s.name}
                    </label>
                  ))}
                </details>
              )}
              <VideoEditor key={ci + '-' + li} lesson={current} update={update} />
              <LinkPicker
                selected={current.extensions || []}
                change={(keys) => update((l) => (l.extensions = keys))}
              />
              <h4>课时资料</h4>
              <p>可添加视频与讲义。首份讲义在播放器下方展示。</p>
              {current.resources.map((r, k) => (
                <div className="oc-row" key={r.resource_id}>
                  <b>
                    {k ? '附件' : '主资料'} · {r.title}
                  </b>
                  <Order
                    index={k}
                    size={current.resources.length}
                    move={(to) => update((l) => l.resources.splice(to, 0, ...l.resources.splice(k, 1)))}
                    remove={() =>
                      update((l) => {
                        l.resources.splice(k, 1);
                        l.videos = l.videos?.filter((v) => v.version_id !== r.version_id);
                        l.videos?.forEach((v) => {
                          if (v.caption_id === r.version_id) v.caption_id = '';
                        });
                      })
                    }
                  />
                </div>
              ))}
              <Picker
                lock={wait}
                key={ci + '-' + li + '-' + d.class_id}
                draft={d}
                add={(r) =>
                  update((l) => {
                    if (!l.resources.some((a) => a.resource_id === r.resource_id)) {
                      l.resources.push(r);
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
                  })
                }
              />
            </>
          )}
        </section>
      </div>
    </fieldset>
  );
}
