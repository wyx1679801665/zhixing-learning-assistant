import { useEffect, useState } from 'react';
import { api } from '../api';
import { root, Lesson } from './model';
import { download } from './teacherTools';
import {
  base,
  labels,
  overview,
  Checked,
  RequestRow,
  safe,
  dateText,
  Snapshot,
} from './schoolTools';
import type { Video } from './VideoDesk';
import { Pages } from './Pages';

export function Materials({ lesson: l }: { lesson: Lesson }) {
  const [video, set] = useState<Video>(),
    [error, fail] = useState('');
  async function preview(v: Video) {
    fail('');
    set(undefined);
    try {
      const result = await api<Video>(root + '/video-preview', 'POST', v);
      set(result);
    } catch (e) {
      fail((e as Error).message);
    }
  }
  return (
    <div className="sg-material">
      {l.videos
        ?.filter((v) => v.source_type !== 'local')
        .map((v, i) => (
          <div key={i} className="sg-row">
            <span>视频 · {v.title}</span>
            {safe(v.source_url) && (
              <a href={safe(v.source_url)} target="_blank" rel="noopener noreferrer">
                打开原站 ↗
              </a>
            )}
            {['bilibili', 'direct'].includes(v.source_type) && (
              <button onClick={() => preview(v)}>预览视频</button>
            )}
          </div>
        ))}
      {video && (
        <>
          <button onClick={() => set(undefined)}>收起视频</button>
          {video.source_type === 'bilibili' && video.embed_url ? (
            <iframe title="视频预览" src={video.embed_url} allowFullScreen />
          ) : (
            <video controls src={safe(video.source_url)} />
          )}
        </>
      )}
      {error && <p role="alert">{error}</p>}
      {l.resources.map((r, i) => (
        <p key={i}>
          {r.unavailable ? (
            r.title + ' · 不可用'
          ) : (
            <a href={download(r)} target="_blank" rel="noopener noreferrer">
              {r.kind === 'video' ? '本地视频' : '资料'} · {r.title} ↗
            </a>
          )}
        </p>
      ))}
      {l.public_links?.map((r, i) => (
        <p key={i}>
          {safe(r.url) && (
            <a href={safe(r.url)} target="_blank" rel="noopener noreferrer">
              拓展 · {r.title} ↗
            </a>
          )}
        </p>
      ))}
    </div>
  );
}

export function Outline({ data, focus }: { data: Checked; focus?: number }) {
  const d = data.snapshot;
  const changes: Record<string, string> = {
    title: '课程名称',
    description: '课程简介',
    prerequisites: '先修建议',
    course_id: '课程知识库',
  };
  let n = 0;
  const chapterAt =
    focus === undefined
      ? undefined
      : d.chapters.findIndex(
          (_, i) =>
            d.chapters.slice(0, i + 1).reduce((count, c) => count + c.lessons.length, 0) > focus,
        );
  return (
    <div className="sg-outline">
      <h3>{d.title}</h3>
      <small>{overview(d)}</small>
      {d.description && <p>{d.description}</p>}
      {d.prerequisites && <p>先修建议 · {d.prerequisites}</p>}
      {data.previous && (
        <p>
          相比第 {data.previous} 版，变动项为{' '}
          {data.changes?.map((x) => changes[x] || x).join('、') || '无'}
        </p>
      )}
      {d.chapters.map((c, i) => (
        <section key={i} hidden={chapterAt !== undefined && chapterAt !== i}>
          <h4>{c.title}</h4>
          {c.lessons.map((l, j) => {
            const index = n++;
            if (focus !== undefined && focus !== index) return null;
            return (
              <details key={j} open={focus !== undefined || index === 0}>
                <summary>
                  {i + 1}.{j + 1} {l.title} · {l.required ? '必学' : '选学'}
                </summary>
                <Materials lesson={l} />
              </details>
            );
          })}
        </section>
      ))}
    </div>
  );
}

export type ReviewFilter = {
  state: string;
  q: string;
  className: string;
  oldest: boolean;
  page: number;
};
export const reviewDefault: ReviewFilter = {
  state: 'pending',
  q: '',
  className: '',
  oldest: false,
  page: 1,
};
export function filteredRequests(rows: RequestRow[], f: ReviewFilter) {
  return rows
    .filter(
      (x) =>
        x.state === f.state &&
        (!f.className || x.class_name === f.className) &&
        [x.title, x.author].some((v) => v.toLowerCase().includes(f.q.trim().toLowerCase())),
    )
    .sort((a, b) => a.created.localeCompare(b.created) * (f.oldest ? 1 : -1));
}
export function ReviewList({
  rows,
  f,
  set,
  open,
}: {
  rows: RequestRow[];
  f: ReviewFilter;
  set: (f: ReviewFilter) => void;
  open: (r: RequestRow) => void;
}) {
  const list = filteredRequests(rows, f);
  const update = (x: Partial<ReviewFilter>) => set({ ...f, page: 1, ...x });
  const [summaries, save] = useState<Record<string, string>>({});
  const page = Math.min(f.page, Math.ceil(list.length / 20) || 1);
  const items = list.slice((page - 1) * 20, page * 20);
  useEffect(() => {
    let live = true;
    async function load() {
      for (const x of items) {
        if (!live) return;
        if (summaries[x.id]) continue;
        try {
          const r = await api<Snapshot>(base + '/submissions/' + x.id);
          if (live) save((old) => ({ ...old, [x.id]: overview(r.snapshot) }));
        } catch {
          /* details can retry */
        }
      }
    }
    void load();
    return () => {
      live = false;
    };
  }, [rows, f]);
  return (
    <>
      <div className="sg-row">
        {Object.entries(labels).map(([k, v]) => (
          <button key={k} aria-pressed={k === f.state} onClick={() => update({ state: k })}>
            {v} {rows.filter((x) => x.state === k).length}
          </button>
        ))}
      </div>
      <div className="sg-row">
        <input
          aria-label="搜索申请"
          placeholder="搜索课程或教师姓名"
          value={f.q}
          onChange={(e) => update({ q: e.target.value })}
        />
        <select
          aria-label="来源班级"
          value={f.className}
          onChange={(e) => update({ className: e.target.value })}
        >
          <option value="">全部班级</option>
          {Array.from(new Set(rows.map((x) => x.class_name)))
            .filter(Boolean)
            .map((c) => (
              <option key={c}>{c}</option>
            ))}
        </select>
        <button onClick={() => update({ oldest: !f.oldest })}>
          {f.oldest ? '最早提交优先' : '最近提交优先'}
        </button>
        <button onClick={() => set(reviewDefault)}>重置</button>
      </div>
      {!items.length && <p>当前没有符合条件的申请</p>}
      {items.map((x) => (
        <article className="sg-box" key={x.id}>
          <div className="sg-row">
            <b className="sg-fill">{x.title}</b>
            <span>{labels[x.state]}</span>
            <small>{dateText(x.created)}</small>
          </div>
          <p>
            {x.author} · {x.class_name}　{summaries[x.id]}
          </p>
          <p>申请说明 · {x.note || '未填写'}</p>
          {x.comment && <p>审核意见 · {x.comment}</p>}
          <button className="primary" onClick={() => open(x)}>
            {x.state === 'pending' ? '查看并审核' : '查看快照'}
          </button>
        </article>
      ))}
      <Pages total={list.length} page={page} change={(page) => update({ page })} />
    </>
  );
}
export function ReviewPanel({
  x,
  data,
  decide,
}: {
  x: RequestRow;
  data: Checked;
  decide: (choice: 'approve' | 'return', comment: string) => void;
}) {
  const [action, pick] = useState(''),
    [reason, choose] = useState<string[]>([]),
    [note, write] = useState('');
  const comment = [...(action === 'return' ? reason : []), note.trim()].filter(Boolean).join('。');
  return (
    <div className="sg-review">
      <Outline data={data} />
      <div>
        <h3>
          {labels[x.state]} · {x.author}
        </h3>
        <small>
          {x.class_name} · {dateText(x.created)}
        </small>
        <p>申请说明 · {x.note || '未填写'}</p>
        {x.comment && <p>审核意见 · {x.comment}</p>}
        {x.state === 'pending' && (
          <>
            <h4>内容检查</h4>
            {data.blocking.length ? (
              data.blocking.map((v, i) => (
                <p className="sg-warn" key={i}>
                  {v}
                </p>
              ))
            ) : (
              <p>✓ 目录、必学课时和资料检查通过</p>
            )}
            <small>请人工核对外部链接和授权。提交后原课程的修改不会改变此快照。</small>
            {!!data.tips.length && (
              <details>
                <summary>优化建议（{data.tips.length}）</summary>
                {data.tips.map((t, i) => (
                  <p key={i}>{t}</p>
                ))}
              </details>
            )}
            <div className="sg-row">
              <button aria-pressed={action === 'return'} onClick={() => pick('return')}>
                退回修改
              </button>
              <button
                disabled={!!data.blocking.length}
                aria-pressed={action === 'approve'}
                onClick={() => pick('approve')}
              >
                通过入库
              </button>
            </div>
            {action && (
              <>
                {action === 'approve' ? (
                  <p>将生成未开放的全校草稿。教师原课保持不变。</p>
                ) : (
                  [
                    '课程内容不完整',
                    '教学资料不可用',
                    '视频链接异常',
                    '授权范围不符',
                    '课程介绍需要完善',
                  ].map((t) => (
                    <label key={t}>
                      <input
                        type="checkbox"
                        checked={reason.includes(t)}
                        onChange={(e) =>
                          choose(e.target.checked ? [...reason, t] : reason.filter((r) => r !== t))
                        }
                      />
                      {t}
                    </label>
                  ))
                )}
                <label>
                  {action === 'return' ? '退回说明（选择原因或填写说明）' : '审核意见（选填）'}
                  <textarea maxLength={1000} value={note} onChange={(e) => write(e.target.value)} />
                </label>
                {comment.length > 1000 && <p role="alert">合计不能超过 1000 字</p>}
                <button
                  className="primary"
                  disabled={comment.length > 1000 || (action === 'return' && !comment)}
                  onClick={() => decide(action === 'return' ? 'return' : 'approve', comment)}
                >
                  {action === 'return' ? '确认退回' : '确认通过'}
                </button>
              </>
            )}
          </>
        )}
      </div>
    </div>
  );
}
