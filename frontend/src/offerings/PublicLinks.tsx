import { useState, useEffect } from 'react';
import { api } from '../api';
import { root } from './model';

export type PublicLink = {
  title: string;
  url: string;
  source: string;
  link_key: string;
  visited_at?: string;
  finished_at?: string;
};

export function LinkPicker({
  selected,
  change,
}: {
  selected: string[];
  change: (keys: string[]) => void;
}) {
  const [items, set] = useState<Record<string, PublicLink>>({});
  const [error, fail] = useState('');
  useEffect(() => {
    api(root + '/public/catalog')
      .then(set)
      .catch((e) => fail(e.message));
  }, []);
  return (
    <details>
      <summary>公开课与拓展资料（已选 {selected.length}/10）</summary>
      {error && <p role="alert">{error}</p>}
      <div style={{ maxHeight: 280, overflow: 'auto' }}>
        {Object.entries(items).map(([k, r]) => (
          <label key={k} className="oc-check">
            <input
              type="checkbox"
              checked={selected.includes(k)}
              disabled={selected.length >= 10 && !selected.includes(k)}
              onChange={(e) =>
                change(e.target.checked ? [...selected, k] : selected.filter((v) => v !== k))
              }
            />
            {r.title} · {r.source}
          </label>
        ))}
      </div>
    </details>
  );
}

export function PublicLinks({
  links,
  path,
  student,
}: {
  links: PublicLink[];
  path: string;
  student: boolean;
}) {
  const [records, set] = useState<Record<string, PublicLink>>({});
  const [error, fail] = useState('');
  async function track(link: PublicLink, state: string) {
    if (!student) return;
    try {
      const result = await api(path + '/extensions/' + link.link_key + '?state=' + state, 'PUT');
      set((old) => ({
        ...old,
        [link.link_key]: {
          ...link,
          ...result,
          finished_at: result.finished_at || old[link.link_key]?.finished_at,
        },
      }));
      fail('');
    } catch (e) {
      fail((e as Error).message);
    }
  }
  if (!links.length) return null;
  return (
    <section aria-label="拓展学习资源">
      <h3>拓展学习资源</h3>
      <p>原站打开，部分平台需登录。仅记录点击和自报完成，不计观看时长、必学进度或成绩。</p>
      {error && <p role="alert">{error}</p>}
      {links.map((link) => {
        const r = records[link.link_key] || link;
        return (
          <article className="card" key={r.link_key}>
            <small>{r.source}</small>
            <h4>{r.title}</h4>
            <div className="oc-row">
              <a
                href={r.url}
                target="_blank"
                rel="noopener noreferrer"
                onClick={() => void track(r, 'visited')}
              >
                前往学习 ↗
              </a>
              {student &&
                (r.finished_at ? (
                  <span className="oc-tag">已标记学完</span>
                ) : r.visited_at ? (
                  <>
                    <span>已访问</span>
                    <button onClick={() => track(r, 'finished')}>标记拓展已学</button>
                  </>
                ) : (
                  <small>未访问</small>
                ))}
            </div>
          </article>
        );
      })}
    </section>
  );
}
