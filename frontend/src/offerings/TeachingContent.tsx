import {requestId} from '../requestId';
import { useEffect, useRef, useState } from 'react';
import { api } from '../api';
import { Asset, Lesson, root, duration } from './model';
import type { Video } from './VideoDesk';
import type { PublicLink } from './PublicLinks';
import { download, FileInfo, isCaption, parseClock, identify } from './teacherTools';

export function Modal({
  title,
  close,
  children,
  locked = false,
}: {
  title: string;
  close: () => void;
  children: React.ReactNode;
  locked?: boolean;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const el = ref.current!;
    el.showModal();
    return () => el.close();
  }, []);
  return (
    <dialog
      aria-label={title}
      className="te-dialog"
      ref={ref}
      onCancel={(e) => {
        e.preventDefault();
        if (!locked) close();
      }}
    >
      <div className="te-row">
        <h3>{title}</h3>
        <button disabled={locked} onClick={close}>
          关闭
        </button>
      </div>
      {children}
    </dialog>
  );
}

function upload(data: FormData, progress: (n: number) => void) {
  return new Promise<{ id: string; error?: string; parse_status: string }[]>((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open('POST', '/api/v1/resources');
    xhr.setRequestHeader('Idempotency-Key', requestId());
    xhr.responseType = 'json';
    xhr.upload.onprogress = (e) => {
      if (e.lengthComputable) progress(Math.round((e.loaded * 100) / e.total));
    };
    xhr.onerror = () => reject(Error('上传中断，请检查网络后重试'));
    xhr.onload = () =>
      xhr.status === 201
        ? resolve(xhr.response)
        : reject(Error(xhr.response?.message || '上传失败，请检查文件和权限'));
    xhr.send(data);
  });
}
export function FilePicker({
  cid,
  className,
  video,
  single,
  busy,
  lock,
  attach,
}: {
  cid: string;
  className: string;
  video: boolean;
  single: boolean;
  busy: boolean;
  lock: (b: boolean) => void;
  attach: (assets: Asset[]) => void;
}) {
  const [page, go] = useState(1),
    [q, search] = useState(''),
    [items, list] = useState<FileInfo[]>([]),
    [more, next] = useState(false);
  const [selected, choose] = useState<FileInfo[]>([]),
    [files, pick] = useState<File[]>([]),
    [message, notify] = useState(''),
    [percent, progress] = useState(0),
    [version, refresh] = useState(0);
  const [view, tab] = useState('库');
  const [uploaded, ready] = useState<FileInfo[]>([]);
  const convert = (r: FileInfo): Asset => ({
    resource_id: r.id,
    version_id: r.current_version,
    title: r.title,
    kind: r.kind,
    mime: r.filename?.toLowerCase().endsWith('.vtt') ? 'text/vtt' : r.mime,
  });
  useEffect(() => {
    let live = true;
    const timer = setTimeout(async () => {
      try {
        const groups = await Promise.all(
          (cid ? ['school', 'class'] : ['school']).map((scope) =>
            api<FileInfo[]>(
              '/resources?' +
                new URLSearchParams({
                  scope,
                  status: 'published',
                  page: String(page),
                  q,
                  ...(video ? { kind: 'video' } : {}),
                  ...(scope === 'class' ? { class_id: cid } : {}),
                }),
            ),
          ),
        );
        if (live) {
          list(
            groups
              .flat()
              .filter(
                (r) =>
                  (cid || r.scope === 'school') &&
                  r.kind !== 'link' &&
                  (video || r.kind !== 'video'),
              ),
          );
          next(groups.some((g) => g.length === 50));
        }
      } catch (e) {
        if (live) notify((e as Error).message);
      }
    }, 200);
    return () => {
      live = false;
      clearTimeout(timer);
    };
  }, [cid, page, q, version, video]);
  function select(files: File[]) {
    const match = (file: File) => /\.(mp4|webm|mov)$/i.test(file.name);
    if (files.length > (single ? 1 : 10) || files.some((f) => !f.size || video !== match(f))) {
      notify('请检查文件类型和数量，视频请从添加视频入口上传');
      return;
    }
    pick(files);
    notify('');
    ready([]);
  }
  async function send(form: HTMLFormElement) {
    if (!files.length) return;
    const data = new FormData(form);
    data.delete('files');
    files.forEach((f) => data.append('files', f));
    data.set('description', '课程资料');
    if (cid) data.set('class_id', cid);
    data.set('cloud_allowed', 'false');
    data.set('tags', '课程学习');
    if (!String(data.get('source_license')).trim()) {
      notify('请填写来源及使用许可');
      return;
    }
    if (
      !confirm(
        !cid
          ? '文件将发布到全校资料库，即使课程仍是草稿，全校用户也可查看。继续？'
          : '将发布至「' +
              className +
              '」班级资料库。即使课程仍为草稿，班内学生也能查看已发布资料。继续？',
      )
    )
      return;
    lock(true);
    progress(0);
    notify('上传中…');
    try {
      const results = await upload(data, progress);
      const errors: string[] = [],
        ok: FileInfo[] = [];
      for (const item of results) {
        try {
          if (item.error || !item.id) throw Error(item.error || '上传失败');
          let r = await api<FileInfo>('/resources/' + item.id);
          if (cid ? r.scope !== 'class' || r.class_id !== cid : r.scope !== 'school')
            throw Error('资料范围不符，未发布');
          if (r.status === 'withdrawn') throw Error(r.title + ' 已撤回');
          for (let i = 0; i < 5 && r.parse_status === 'queued'; i++) {
            await new Promise((resolve) => setTimeout(resolve, 600));
            r = await api('/resources/' + item.id);
          }
          if (r.parse_status === 'queued')
            throw Error(r.title + ' 正在解析，稍后到课程知识库发布并重新选取');
          if (r.status !== 'published') await api('/resources/' + r.id + '/publish', 'POST');
          ok.push(r);
        } catch (e) {
          errors.push((e as Error).message);
        }
      }
      ready(ok);
      refresh((v) => v + 1);
      notify(['已发布 ' + ok.length + ' 份资料', ...errors].join('。'));
      if (ok.length && !errors.length) attach(ok.map(convert));
    } catch (e) {
      notify((e as Error).message);
    } finally {
      lock(false);
    }
  }
  return (
    <fieldset disabled={busy}>
      <div className="oc-row">
        <button aria-pressed={view === '库'} onClick={() => tab('库')}>
          {cid ? '从资料库选择' : '从全校资料库选择'}
        </button>
        <button aria-pressed={view === '上传'} onClick={() => tab('上传')}>
          上传新文件
        </button>
      </div>
      {view === '库' ? (
        <>
          <input
            type="search"
            placeholder="搜索标题或标签"
            value={q}
            onChange={(e) => {
              go(1);
              search(e.target.value);
            }}
          />
          <div className="te-files">
            {items.map((r) => (
              <label key={r.id} className="te-check">
                <input
                  type={single ? 'radio' : 'checkbox'}
                  checked={selected.some((x) => x.id === r.id)}
                  onChange={(e) =>
                    choose(
                      e.target.checked
                        ? single
                          ? [r]
                          : [...selected, r]
                        : selected.filter((x) => x.id !== r.id),
                    )
                  }
                />
                {r.title}
                <small>{r.scope === 'school' ? '全校' : className}</small>
              </label>
            ))}
            {!items.length && <p>这一页没有匹配资料</p>}
          </div>
          {(more || page > 1) && (
            <div className="oc-row">
              <button disabled={page === 1} onClick={() => go(page - 1)}>
                上一页
              </button>
              {page}
              <button disabled={!more} onClick={() => go(page + 1)}>
                下一页
              </button>
            </div>
          )}
          <button
            className="primary"
            disabled={!selected.length}
            onClick={() => attach(selected.map(convert))}
          >
            确认添加（{selected.length}）
          </button>
        </>
      ) : (
        <form
          onSubmit={(e) => {
            e.preventDefault();
            void send(e.currentTarget);
          }}
        >
          <p>上传后将发布到「{className}」资料库，未发布课程也能看到文件。</p>
          <label
            className="te-drop"
            onDragOver={(e) => e.preventDefault()}
            onDrop={(e) => {
              e.preventDefault();
              if (!busy) select(Array.from(e.dataTransfer.files));
            }}
          >
            拖入或选择文件 · {video ? 'MP4 / WebM / MOV，单个不超过 200 MiB' : '讲义、字幕或附件'}
            <input
              name="files"
              type="file"
              multiple={!single}
              accept={video ? '.mp4,.webm,.mov' : undefined}
              onChange={(e) => select(Array.from(e.target.files || []))}
            />
            {files.map((f) => f.name).join('、')}
          </label>
          <label>
            来源及使用许可
            <input
              required
              maxLength={1000}
              placeholder={cid ? '例如：本人原创，授权本班学习' : '例如：本人原创，授权全校学习'}
              name="source_license"
            />
          </label>
          {busy && <progress max="100" value={percent} />}
          <button className="primary" disabled={!files.length}>
            上传并发布资料
          </button>
          {!!uploaded.length && (
            <button type="button" onClick={() => attach(uploaded.map(convert))}>
              添加已发布的文件
            </button>
          )}
        </form>
      )}
      <p role="status">{message}</p>
    </fieldset>
  );
}

export function VideoForm({
  lesson,
  initial,
  apply,
  lock,
  busy,
}: {
  lesson: Lesson;
  initial?: Video;
  apply: (v: Video) => void;
  lock: (v: boolean) => void;
  busy: boolean;
}) {
  const [v, set] = useState<Video>(
    initial || {
      title: '',
      source_type: 'bilibili',
      source_url: '',
      source_license: '',
      required: false,
      duration_seconds: 0,
    },
  );
  const [clock, time] = useState(
    initial?.duration_seconds ? duration(initial.duration_seconds) : '',
  );
  const [error, fail] = useState(''),
    [sample, show] = useState<Video>();
  function patch(fields: Partial<Video>) {
    show(undefined);
    fail('');
    set((old) => ({ ...old, ...fields }));
  }
  const local = lesson.resources.find((r) => r.version_id === v.version_id);
  async function validate(preview: boolean) {
    lock(true);
    fail('');
    try {
      const result = await api<Video>(root + '/video-preview', 'POST', {
        ...v,
        duration_seconds: parseClock(clock),
      });
      if (preview) show(result);
      else apply(result);
    } catch (e) {
      fail((e as Error).message);
    } finally {
      lock(false);
    }
  }
  return (
    <fieldset disabled={busy} className="te-video">
      {!local && (
        <>
          <label>
            视频地址
            <input
              type="url"
              value={v.source_url}
              placeholder="粘贴哔哩哔哩 BV 地址、公开课网址或 HTTPS 视频直链"
              onChange={(e) => {
                const url = e.target.value.trim();
                const type = identify(url);
                let title = v.title;
                if (!title && type === 'direct') {
                  try {
                    title = decodeURIComponent(new URL(url).pathname.split('/').pop() || '')
                      .replace(/\.[^.]+$/, '')
                      .slice(0, 200);
                  } catch {}
                }
                patch({ source_url: url, source_type: type, caption_id: '', title });
              }}
            />
          </label>
          <label>
            播放方式
            <select
              value={v.source_type}
              onChange={(e) =>
                patch({ source_type: e.target.value as Video['source_type'], caption_id: '' })
              }
            >
              <option value="bilibili">哔哩哔哩播放器</option>
              <option value="direct">视频直链</option>
              <option value="external">在原站观看（如 MOOC）</option>
            </select>
          </label>
        </>
      )}
      <label>
        视频名称
        <input maxLength={200} value={v.title} onChange={(e) => patch({ title: e.target.value })} />
      </label>
      <label>
        视频来源与许可
        <input
          value={v.source_license}
          maxLength={1000}
          placeholder="填写作者、来源与允许的使用方式"
          onChange={(e) => patch({ source_license: e.target.value })}
        />
      </label>
      <details>
        <summary>更多设置 · 时长、字幕与简介</summary>
        <label>
          视频时长（选填）
          <input
            placeholder="15:30 或秒数"
            value={clock}
            onChange={(e) => {
              time(e.target.value);
              show(undefined);
            }}
          />
        </label>
        {(local || v.source_type === 'direct') && (
          <label>
            字幕文件
            <select
              value={v.caption_id || ''}
              onChange={(e) => patch({ caption_id: e.target.value })}
            >
              <option value="">无字幕</option>
              {lesson.resources.filter(isCaption).map((r) => (
                <option key={r.version_id} value={r.version_id}>
                  {r.title}
                </option>
              ))}
            </select>
          </label>
        )}
        <label>
          封面地址
          <input
            placeholder="HTTPS"
            value={v.cover_url || ''}
            onChange={(e) => patch({ cover_url: e.target.value })}
          />
        </label>
        <label>
          视频简介
          <textarea
            maxLength={500}
            value={v.description || ''}
            onChange={(e) => patch({ description: e.target.value })}
          />
        </label>
        <label className="te-check">
          <input
            type="checkbox"
            checked={v.required}
            onChange={(e) => patch({ required: e.target.checked })}
          />
          必学视频（单独记录）
        </label>
      </details>
      {error && <p role="alert">{error}</p>}
      {sample &&
        (sample.embed_url ? (
          <iframe title="视频预览" src={sample.embed_url} allowFullScreen />
        ) : sample.source_type === 'external' ? (
          <a href={sample.source_url} target="_blank" rel="noreferrer">
            到原站预览 ↗
          </a>
        ) : (
          <video
            controls
            src={local ? download(local) : sample.source_url}
            onLoadedMetadata={(e) => {
              const n = Math.ceil(e.currentTarget.duration);
              if (!clock && Number.isFinite(n)) time(duration(n));
            }}
          />
        ))}
      <div className="oc-row">
        <button onClick={() => validate(true)}>预览视频</button>
        <button className="primary" onClick={() => validate(false)}>
          {initial ? '应用修改' : '添加到课时'}
        </button>
      </div>
    </fieldset>
  );
}
export function ReadingPicker({
  selected,
  apply,
}: {
  selected: string[];
  apply: (keys: string[]) => void;
}) {
  const [items, set] = useState<Record<string, PublicLink>>({}),
    [q, search] = useState(''),
    [keys, choose] = useState(selected),
    [error, fail] = useState('');
  useEffect(() => {
    api('/course-offerings/public/catalog')
      .then(set)
      .catch((e) => fail(e.message));
  }, []);
  return (
    <>
      <input
        placeholder="搜索标题、平台或关键词"
        value={q}
        onChange={(e) => search(e.target.value)}
      />
      {error && <p role="alert">{error}</p>}
      <div className="te-files">
        {Object.entries(items)
          .filter(([, v]) => (v.source + v.title).toLowerCase().includes(q.toLowerCase()))
          .map(([k, v]) => (
            <label key={k} className="te-check">
              <input
                type="checkbox"
                checked={keys.includes(k)}
                disabled={!keys.includes(k) && keys.length >= 10}
                onChange={(e) =>
                  choose(e.target.checked ? [...keys, k] : keys.filter((x) => x !== k))
                }
              />
              {v.title} · {v.source}
            </label>
          ))}
      </div>
      <p>选学内容，不计入必学进度或成绩。</p>
      <button className="primary" onClick={() => apply(keys)}>
        确认选择（{keys.length}）
      </button>
    </>
  );
}
