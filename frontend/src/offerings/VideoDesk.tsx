import { createPortal } from 'react-dom';
type Slots = { dateSlot: HTMLDivElement | null; timeSlot: HTMLDivElement | null };
import { useEffect, useRef, useState } from 'react';
import { api } from '../api';
import { duration, root, Lesson } from './model';
import './video-desk.css';

type State = {
  revision: number;
  position_seconds: number;
  watched_seconds: number;
  started?: boolean;
  completion_type?: string;
  planned_date?: string;
  updated_at?: string;
};
export type Video = {
  id?: string;
  title: string;
  source_type: 'local' | 'external' | 'direct' | 'bilibili';
  source_url: string;
  version_id?: string;
  embed_url?: string;
  duration_seconds: number;
  required: boolean;
  cover_url?: string;
  description?: string;
  source_license: string;
  caption_id?: string;
  progress?: State;
};
const labels = {
  local: '课程视频',
  bilibili: 'B 站播放器',
  external: '原站观看',
  direct: '授权直链',
};
const blank: Video = {
  title: '',
  source_type: 'bilibili',
  source_url: '',
  duration_seconds: 0,
  required: false,
  source_license: '',
};
export function VideoEditor({
  lesson,
  update,
}: {
  lesson: Lesson;
  update: (fn: (l: Lesson) => void) => void;
}) {
  const list = lesson.videos || [];
  const [editing, edit] = useState(-1),
    [draft, set] = useState(blank),
    [error, fail] = useState('');
  function reset() {
    edit(-1);
    set(blank);
    fail('');
  }
  async function add() {
    try {
      const v = await api<Video>(root + '/video-preview', 'POST', draft);
      update((l) => {
        const a = (l.videos ??= []);
        a.splice(editing < 0 ? a.length : editing, editing < 0 ? 0 : 1, v);
      });
      reset();
    } catch (e) {
      fail((e as Error).message);
    }
  }
  return (
    <div className="vd-editor">
      <h3>课程视频 · {list.length}/20</h3>
      <p>可单独发布，也可与下方讲义一起学习。保存并预览可检查实际播放。</p>
      {list.map((v, i) => (
        <div key={i} className="oc-row vd-item">
          <b>
            {i + 1}. {v.title}
          </b>
          <small>
            {labels[v.source_type]} · {v.required ? '必学' : '选学'}
          </small>
          <button
            type="button"
            onClick={() => {
              edit(i);
              set(v);
              fail('');
            }}
          >
            编辑视频
          </button>
          <button
            disabled={!i}
            onClick={() => {
              update((l) => {
                const a = l.videos!;
                a.splice(i - 1, 0, ...a.splice(i, 1));
              });
              reset();
            }}
          >
            上移视频
          </button>
          <button
            onClick={() => {
              if (confirm('移除本课时视频？')) {
                update((l) => {
                  l.videos!.splice(i, 1);
                  if (v.version_id)
                    l.resources = l.resources.filter((x) => x.version_id !== v.version_id);
                });
                reset();
              }
            }}
          >
            移除视频
          </button>
        </div>
      ))}
      <details open={editing >= 0 || undefined}>
        <summary>{editing < 0 ? '＋ 添加外部视频' : '修改视频信息'}</summary>
        <label>
          视频名称
          <input value={draft.title} onChange={(e) => set({ ...draft, title: e.target.value })} />
        </label>
        {draft.source_type !== 'local' && (
          <>
            <label>
              视频来源
              <select
                value={draft.source_type}
                onChange={(e) =>
                  set({
                    ...draft,
                    caption_id: '',
                    source_type: e.target.value as Video['source_type'],
                  })
                }
              >
                <option value="bilibili">B 站官方播放器</option>
                <option value="direct">授权 HTTPS 视频直链</option>
                <option value="external">仅原站观看（如 MOOC）</option>
              </select>
            </label>
            <label>
              视频地址
              <input
                value={draft.source_url}
                placeholder={
                  draft.source_type === 'bilibili'
                    ? 'https://www.bilibili.com/video/BV…/?p=1'
                    : 'https://…'
                }
                onChange={(e) => set({ ...draft, source_url: e.target.value })}
              />
            </label>
          </>
        )}
        <label>
          视频来源与许可
          <input
            value={draft.source_license}
            onChange={(e) => set({ ...draft, source_license: e.target.value })}
          />
        </label>
        <label>
          预计时长（秒，0 表示未知）
          <input
            type="number"
            min="0"
            max="604800"
            value={draft.duration_seconds}
            onChange={(e) => set({ ...draft, duration_seconds: Number(e.target.value) })}
          />
        </label>
        {(draft.source_type === 'local' || draft.source_type === 'direct') && (
          <label>
            字幕（从课时资料添加 .vtt 文件后选择）
            <select
              value={draft.caption_id || ''}
              onChange={(e) => set({ ...draft, caption_id: e.target.value })}
            >
              <option value="">无字幕</option>
              {lesson.resources
                .filter((r) => r.mime === 'text/vtt' || r.title.endsWith('.vtt'))
                .map((r) => (
                  <option key={r.version_id} value={r.version_id}>
                    {r.title}
                  </option>
                ))}
            </select>
          </label>
        )}
        <label>
          封面地址（可选 HTTPS）
          <input
            value={draft.cover_url || ''}
            onChange={(e) => set({ ...draft, cover_url: e.target.value })}
          />
        </label>
        <label>
          视频简介
          <input
            value={draft.description || ''}
            onChange={(e) => set({ ...draft, description: e.target.value })}
          />
        </label>
        <label className="oc-check">
          <input
            type="checkbox"
            checked={draft.required}
            onChange={(e) => set({ ...draft, required: e.target.checked })}
          />
          必学视频（单独标记，不影响课时进度）
        </label>
        {error && <p role="alert">{error}</p>}
        <button type="button" onClick={add}>
          {editing < 0 ? '添加到课时' : '应用修改'}
        </button>
        <button onClick={reset}>重置</button>
      </details>
    </div>
  );
}

const initial: State = { revision: 0, position_seconds: 0, watched_seconds: 0 };
export function VideoDesk({
  videos,
  path,
  student,
  context,
  slots,
  change,
  opened,
}: {
  videos: Video[];
  path: string;
  student: boolean;
  context: (s: string) => void;
  slots: Slots;
  change: (v: Video, p: State) => void;
  opened: () => void;
}) {
  const [selected, choose] = useState(() => {
    const resume = videos
      .filter((v) => v.progress?.position_seconds && !v.progress.completion_type)
      .sort((a, b) =>
        (b.progress?.updated_at || '').localeCompare(a.progress?.updated_at || ''),
      )[0];
    return resume ? videos.indexOf(resume) : 0;
  });
  const v = videos[selected];
  return (
    <section className="vd" aria-label="课程视频">
      {videos.length > 1 && (
        <div className="oc-row">
          <strong>课程视频</strong>
          <small>
            {selected + 1} / {videos.length}
          </small>
        </div>
      )}
      {videos.length > 1 && (
        <div className="vd-list">
          {videos.map((x, i) => (
            <button key={x.id} aria-pressed={i === selected} onClick={() => choose(i)}>
              {x.progress?.completion_type ? '✓' : '▶'} {x.title}
            </button>
          ))}
        </div>
      )}
      <Track key={v.id} {...{ v, path, student, context, slots, change, opened }} />
    </section>
  );
}

function Track({
  v,
  path,
  student,
  context,
  slots,
  change,
  opened,
}: {
  v: Video;
  path: string;
  student: boolean;
  context: (s: string) => void;
  slots: Slots;
  change: (v: Video, p: State) => void;
  opened: () => void;
}) {
  const el = useRef<HTMLVideoElement>(null);
  const [error, fail] = useState(''),
    [retry, reload] = useState(0),
    [time, stamp] = useState(''),
    [broken, unavailable] = useState(false);
  const current = useRef(v.progress || initial),
    queue = useRef(Promise.resolve()),
    active = useRef(false);
  const state = v.progress || initial;
  const native = v.source_type === 'direct' || v.source_type === 'local';
  const endpoint = path + '/videos/' + v.id + '/progress';
  function write(action: string, body: object = {}) {
    if (!student) return;
    queue.current = queue.current.then(async () => {
      try {
        const data = { action, ...body, revision: current.current.revision };
        const response = await fetch('/api/v1' + endpoint, {
          method: 'PUT',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(data),
          keepalive: true,
        });
        const next = await response.json();
        if (!response.ok) throw Error(next.message || next.detail?.message || '进度未同步，请刷新');
        current.current = next;
        change(v, next);
        fail('');
      } catch (e) {
        fail((e as Error).message);
      }
    });
  }
  function visit() {
    if (!active.current) {
      active.current = true;
      opened();
      write('visit');
    }
  }
  useEffect(() => {
    const node = el.current;
    if (!node || !student) return;

    const flush = () => {
      if (!active.current || !node.readyState) return;
      const ranges = Array.from({ length: node.played.length }, (_, i) => [
        node.played.start(i),
        node.played.end(i),
      ])
        .filter(([a, b]) => a < b)
        .slice(-100);

      write('play', {
        position_seconds: node.currentTime,
        duration_seconds: Number.isFinite(node.duration) ? node.duration : 0,
        ranges,
      });
    };
    const timer = setInterval(() => {
      if (!node.paused) flush();
    }, 10000);
    node.addEventListener('pause', flush);
    window.addEventListener('pagehide', flush);
    return () => {
      clearInterval(timer);
      node.removeEventListener('pause', flush);
      window.removeEventListener('pagehide', flush);
      flush();
    };
  }, [retry]);
  useEffect(() => {
    context(v.title);
  }, [v.id]);
  return (
    <>
      {native ? (
        <>
          <video
            key={retry}
            ref={el}
            playsInline
            controls
            preload="metadata"
            poster={v.cover_url || undefined}
            src={v.version_id ? '/api/v1' + path + '/assets/' + v.version_id : v.source_url}
            onLoadedMetadata={(e) => {
              const node = e.currentTarget;
              const pos = current.current.position_seconds;
              if (pos > 0 && (!Number.isFinite(node.duration) || pos < node.duration))
                node.currentTime = pos;
            }}
            onPlay={() => {
              if (!active.current) {
                active.current = true;
                opened();
                write('play', { position_seconds: el.current?.currentTime || 0 });
              }
            }}
            onTimeUpdate={(e) => context(v.title + ' · ' + duration(e.currentTarget.currentTime))}
            onError={() => unavailable(true)}
          >
            {v.caption_id && (
              <track
                default
                kind="subtitles"
                srcLang="zh"
                label="中文字幕"
                src={'/api/v1' + path + '/assets/' + v.caption_id}
              />
            )}
          </video>
          <div className="oc-row">
            <select
              aria-label="播放速度"
              key={retry}
              defaultValue="1"
              onChange={(e) => {
                if (el.current) el.current.playbackRate = Number(e.target.value);
              }}
            >
              {[0.5, 0.75, 1, 1.25, 1.5, 2].map((x) => (
                <option key={x} value={x}>
                  {x} 倍速
                </option>
              ))}
            </select>
            {student && (
              <small>
                已保存至 {duration(state.position_seconds)} · 已覆盖{' '}
                {duration(state.watched_seconds)}
              </small>
            )}
          </div>
          {broken && <p role="alert">无法播放，请检查权限或编码。可继续阅读下方讲义。</p>}
        </>
      ) : (
        <>
          {v.embed_url ? (
            <iframe
              key={retry}
              title={v.title}
              src={v.embed_url}
              loading="eager"
              allowFullScreen
              allow="fullscreen; picture-in-picture"
              referrerPolicy="strict-origin-when-cross-origin"
              onLoad={() => {
                if (student) visit();
              }}
            />
          ) : v.cover_url ? (
            <img src={v.cover_url} alt={v.title} />
          ) : null}
        </>
      )}
      <div className="oc-row study-video-meta">
        <strong>{v.title}</strong>
        <small>
          {v.source_type === 'bilibili' ? '哔哩哔哩' : labels[v.source_type]} ·{' '}
          {v.required ? '必学' : '选学'}
          {v.duration_seconds > 0 ? ' · ' + duration(v.duration_seconds) : ''}
        </small>
        {v.source_url && (
          <a
            href={v.source_url}
            target="_blank"
            rel="noreferrer"
            onClick={() => {
              if (!native) visit();
            }}
          >
            原站观看 ↗
          </a>
        )}
        {student &&
          (state.completion_type ? (
            <b>✓ {state.completion_type === 'manual' ? '手动完成' : '已覆盖 90%'}</b>
          ) : (
            <button disabled={!state.started} onClick={() => write('finish')}>
              视频已看完
            </button>
          ))}
      </div>
      <div className="oc-row study-video-help">
        {!native && student && (
          <small>站外视频只记录打开和手动完成。无法播放时可到原站观看。</small>
        )}
        <details key={String(broken)} open={broken || undefined}>
          <summary>更多操作与来源</summary>
          <p>{v.source_license}</p>
          {v.description && <p>{v.description}</p>}
          {v.source_type !== 'external' && (
            <button
              onClick={() => {
                unavailable(false);
                reload(retry + 1);
              }}
            >
              重新加载视频
            </button>
          )}
        </details>
      </div>
      {student &&
        slots.dateSlot &&
        createPortal(
          <details className="study-schedule">
            <summary>设置本节学习日期</summary>
            <label>
              计划观看日期 · {v.title}
              <input
                type="date"
                value={state.planned_date || ''}
                onChange={(e) => write('plan', { planned_date: e.target.value || null })}
              />
            </label>
          </details>,
          slots.dateSlot,
        )}
      {student &&
        !native &&
        slots.timeSlot &&
        createPortal(
          <label className="study-time">
            关联视频时间
            <input
              placeholder="如 08:35"
              maxLength={12}
              value={time}
              onChange={(e) => {
                stamp(e.target.value);
                context(v.title + (e.target.value ? ' · ' + e.target.value : ''));
              }}
            />
          </label>,
          slots.timeSlot,
        )}
      {error && <p role="alert">{error}</p>}
    </>
  );
}
