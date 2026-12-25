import { useEffect, useState } from 'react';
import { api } from '../api';
import { Named, Draft, states } from './model';
import './school.css';

const base = '/school-courses';
type Row = {
  id: string;
  title: string;
  number: number;
  revision: number;
  status: keyof typeof states;
  teacher_name: string;
  mine: boolean;
  selectable: number;
  reusable: number;
  subject: string;
  enrolled_count: number;
  adoptions?: { number: number; class_id: string }[];
  checks?: {
    id: string;
    title: string;
    issues: string[];
    links: string[];
    state: string;
    note: string;
  }[];
};
type RequestRow = {
  id: string;
  title: string;
  state: string;
  author: string;
  class_name: string;
  note: string;
  comment: string;
  revision: number;
};
type Preview = { snapshot: Draft; changes?: string[]; previous?: number };
type Stats = {
  enrolled: number;
  started: number;
  completed: number;
  rate: number;
  adoptions: number;
  visits: number;
  self_reports: number;
  manual: number;
  coverage: number;
};
type Props = {
  requestOpen?: number;
  teacher: boolean;
  classes: Named[];
  refresh: number;
  reload: () => void;
  edit: (id: string) => void;
};
const labels: Record<string, string> = {
  pending: '待审核',
  approve: '已通过',
  return: '已退回',
  withdraw: '已撤回',
};
const fields: Record<string, string> = {
  title: '标题',
  description: '简介',
  prerequisites: '先修建议',
  course_id: '基础课',
};

export function SchoolLibrary({ requestOpen, teacher, classes, refresh, reload, edit }: Props) {
  const [tab, setTab] = useState(teacher ? '' : '全校课程');
  const [items, setItems] = useState<Row[]>([]),
    [requests, setRequests] = useState<RequestRow[]>([]);
  const [q, search] = useState(''),
    [subject, filter] = useState(''),
    [status, select] = useState('');
  const [page, paginate] = useState(1),
    [total, count] = useState(0);
  const [counts, summary] = useState<{ opened: number; paused: number; flagged: number }>();
  const [busy, wait] = useState(false),
    [error, fail] = useState(''),
    [message, notice] = useState('');
  const [preview, show] = useState<Preview>(),
    [stats, report] = useState<Record<string, Stats>>({});
  const [start, from] = useState(''),
    [end, to] = useState('');
  useEffect(() => {
    if (requestOpen) {
      setTab(teacher ? '全校课程' : '入库审核');
      search('');
      filter('');
      paginate(1);
      document.querySelector('.school-library')?.scrollIntoView({ block: 'start' });
    }
  }, [requestOpen]);
  const review = teacher ? '我的申请' : '入库审核';
  useEffect(() => {
    let live = true;
    fail('');
    show(undefined);
    report({});
    setItems([]);
    const timer = setTimeout(async () => {
      try {
        const [data, queue] = await Promise.all([
          api(base + '?' + new URLSearchParams({ q, subject, status, page: String(page) })),
          api(base + '/submissions'),
        ]);
        if (!live) return;
        summary(data.counts);
        setRequests(queue);
        setItems(data.items);
        count(data.total);
        if (tab === '学习统计') {
          const entries = await Promise.all(
            data.items.map(async (x: Row) => [
              x.id,
              await api(
                base +
                  '/' +
                  x.id +
                  '/statistics?' +
                  new URLSearchParams({ ...(start && { start }), ...(end && { end }) }),
              ),
            ]),
          );
          if (live) report(Object.fromEntries(entries));
        }
      } catch (e) {
        if (live) fail((e as Error).message);
      }
    }, 180);
    return () => {
      live = false;
      clearTimeout(timer);
    };
  }, [tab, refresh, q, subject, status, page, start, end]);
  async function call(path: string, body?: object, method = 'POST') {
    wait(true);
    fail('');
    notice('');
    try {
      const result = await api(base + path, body ? method : 'GET', body);
      if (!body) {
        show(result);
        return;
      }
      notice('已保存。' + (result.id ? '草稿可在下方本人课程中查看。' : ''));
      if (!teacher && result.id && (path.endsWith('/versions') || path.endsWith('/review'))) {
        edit(result.id);
        return;
      }
      reload();
    } catch (e) {
      fail((e as Error).message);
    } finally {
      wait(false);
    }
  }
  async function download(x: Row) {
    try {
      const params = new URLSearchParams({ ...(start && { start }), ...(end && { end }) });
      const data = await api(base + '/' + x.id + '/export?' + params, 'POST');
      const url = URL.createObjectURL(
        new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' }),
      );
      const a = document.createElement('a');
      a.href = url;
      a.download = x.title + '-V' + x.number + '-统计.json';
      a.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch (e) {
      fail((e as Error).message);
    }
  }
  function decide(x: RequestRow, decision: string) {
    const comment = prompt(
      decision === 'return'
        ? '退回原因（必填）'
        : decision === 'approve'
          ? '通过后生成停招草稿，请设置开放范围再发布。审核意见'
          : '确认撤回？可填写原因',
    );
    if (comment !== null)
      void call('/submissions/' + x.id + '/review', { revision: x.revision, decision, comment });
  }
  const pending = requests.filter((x) => x.state === 'pending').length;
  const tabs = teacher ? ['全校课程', review] : ['全校课程', review, '资源检查', '学习统计'];
  return (
    <section className="school-library card">
      <div className="oc-row">
        {tabs.map((x) => (
          <button
            key={x}
            aria-pressed={tab === x}
            onClick={() => {
              setTab(x);
              select('');
              paginate(1);
              notice('');
            }}
          >
            {x}
            {x === review ? ' · ' + pending : ''}
          </button>
        ))}
        <button onClick={() => setTab(tab ? '' : '全校课程')}>
          {tab ? '收起课程库' : '展开课程库'}
        </button>
      </div>
      {counts && tab && (
        <div className="oc-row school-summary">
          <button
            onClick={() => {
              setTab('全校课程');
              select('open');
              paginate(1);
              search('');
              filter('');
            }}
          >
            在招 {counts.opened}
          </button>
          <button
            onClick={() => {
              setTab('全校课程');
              select('paused');
              paginate(1);
              search('');
              filter('');
            }}
          >
            停招 {counts.paused}
          </button>
          <button
            onClick={() => {
              setTab('资源检查');
              select('published');
              paginate(1);
              search('');
              filter('');
            }}
          >
            链接或资料待处理 {counts.flagged}
          </button>
          <small>发布新版会停止旧版选课和引用，已选学生仍可学习。</small>
        </div>
      )}
      {error && (
        <p role="alert" className="error">
          {error}
        </p>
      )}
      {message && <p role="status">{message}</p>}
      {tab && (
        <fieldset disabled={busy}>
          {tab === review ? (
            <>
              {!requests.length && <p>暂无申请</p>}
              {requests.map((x) => (
                <article key={x.id}>
                  <span className="oc-tag">{labels[x.state]}</span> <strong>{x.title}</strong> ·{' '}
                  {x.author} · {x.class_name}
                  <p>
                    {x.note}
                    {x.comment && '　处理意见：' + x.comment}
                  </p>
                  <div className="oc-row">
                    <button onClick={() => call('/submissions/' + x.id)}>查看快照</button>
                    {x.state === 'pending' &&
                      (teacher ? (
                        <button onClick={() => decide(x, 'withdraw')}>撤回</button>
                      ) : (
                        <>
                          <button onClick={() => decide(x, 'approve')}>通过入库</button>
                          <button onClick={() => decide(x, 'return')}>退回</button>
                        </>
                      ))}
                  </div>
                </article>
              ))}
            </>
          ) : (
            <>
              <div className="oc-row">
                <input
                  placeholder="搜索课程"
                  value={q}
                  onChange={(e) => {
                    search(e.target.value);
                    paginate(1);
                  }}
                />
                <input
                  placeholder="学科分类"
                  value={subject}
                  onChange={(e) => {
                    filter(e.target.value);
                    paginate(1);
                  }}
                />
                {!teacher && (
                  <select
                    aria-label="开放状态"
                    value={status}
                    onChange={(e) => {
                      select(e.target.value);
                      paginate(1);
                    }}
                  >
                    <option value="">全部状态</option>
                    <option value="draft">草稿</option>
                    <option value="open">在招</option>
                    <option value="paused">停招</option>
                    <option value="archived">已归档</option>
                  </select>
                )}
                <small>共 {total} 个版本</small>
              </div>
              {tab === '学习统计' && (
                <div className="oc-row">
                  活跃与引用日期{' '}
                  <input
                    aria-label="开始日期"
                    type="date"
                    value={start}
                    onChange={(e) => from(e.target.value)}
                  />{' '}
                  至
                  <input
                    aria-label="结束日期"
                    type="date"
                    value={end}
                    onChange={(e) => to(e.target.value)}
                  />
                  <small>选课与完成率为当前值，活跃按最近进度更新时间统计。</small>
                </div>
              )}
              {items.map((x) => {
                const path = '/' + x.id,
                  revision = x.revision,
                  stat = stats[x.id];
                return (
                  <article key={x.id + ':' + revision}>
                    <div className="oc-row">
                      <strong>{x.title}</strong>
                      <span className="oc-tag">V{x.number}</span>
                      {x.subject && x.subject + ' · '}
                      {x.mine ? '我负责' : x.teacher_name} · {states[x.status]}
                      {x.status !== 'archived' && (
                        <small>
                          {x.selectable ? '全校选修' : '停招'} ·{' '}
                          {x.reusable ? '可引用' : '未开放引用'}
                        </small>
                      )}
                      {!teacher && <small>{x.enrolled_count} 人选课</small>}
                    </div>
                    {tab === '学习统计' ? (
                      stat && (
                        <p>
                          已选 {stat.enrolled}　活跃 {stat.started}　完成 {stat.completed}　完成率{' '}
                          {stat.rate}%　班级引用 {stat.adoptions}
                          <br />
                          拓展访问 {stat.visits} 项　拓展自报完成 {stat.self_reports} 项　视频自报{' '}
                          {stat.manual} 项　播放覆盖达标 {stat.coverage} 项
                          <button onClick={() => download(x)}>导出汇总</button>
                        </p>
                      )
                    ) : tab === '资源检查' ? (
                      x.checks?.map((c) => (
                        <div className="oc-row" key={c.id}>
                          {c.title} · {c.issues.join('、') || '未发现资料异常'}{' '}
                          {c.state === 'verified' && '已复核'} {c.note}
                          {c.links.map((link, i) => (
                            <a key={i} href={link} target="_blank" rel="noreferrer">
                              检查链接 {i + 1}
                            </a>
                          ))}
                          {x.mine && (
                            <button
                              onClick={() => {
                                const note = prompt('填写复核记录');
                                if (note !== null)
                                  void call(
                                    path + '/checks/' + c.id,
                                    {
                                      revision,
                                      state: c.state === 'broken' ? 'verified' : 'broken',
                                      note,
                                    },
                                    'PUT',
                                  );
                              }}
                            >
                              {c.state === 'broken' ? '复核通过' : '标记失效'}
                            </button>
                          )}
                        </div>
                      ))
                    ) : (
                      <>
                        <div className="oc-row">
                          <button onClick={() => call(path + '/preview')}>预览与版本差异</button>
                          {!teacher && !x.mine && (
                            <button
                              onClick={() => {
                                const reason = prompt('请填写接管原因，原负责人将失去编辑权限');
                                if (reason) void call(path + '/transfer', { revision, reason });
                              }}
                            >
                              接管课程
                            </button>
                          )}
                          {x.mine &&
                            (x.status === 'draft' ? (
                              <button onClick={() => edit(x.id)}>编辑草稿</button>
                            ) : (
                              <button
                                onClick={() => {
                                  if (confirm('创建新版本草稿？失效附件将移除，原版本继续保留。'))
                                    void call(path + '/versions', { revision });
                                }}
                              >
                                创建新版
                              </button>
                            ))}
                        </div>
                        {teacher ? (
                          <form
                            className="oc-row"
                            onSubmit={(e) => {
                              e.preventDefault();
                              const f = new FormData(e.currentTarget);
                              void call(path + '/versions/' + x.number + '/adopt', {
                                revision,
                                class_id: f.get('cid'),
                                mode: f.get('mode'),
                              });
                            }}
                          >
                            <select name="cid" aria-label="引用班级">
                              {classes.map((c) => (
                                <option key={c.id} value={c.id}>
                                  {c.name}
                                </option>
                              ))}
                            </select>
                            <select name="mode" aria-label="班级类型">
                              <option value="class_required">必修</option>
                              <option value="class_optional">选修</option>
                            </select>
                            <button disabled={!classes.length}>引用到班级</button>
                            {x.adoptions?.map((a) => (
                              <small key={a.class_id + a.number}>
                                {classes.find((c) => c.id === a.class_id)?.name} 已引用 V{a.number}
                                {a.number < x.number ? '，有新版' : ''}
                              </small>
                            ))}
                          </form>
                        ) : (
                          x.mine &&
                          x.status !== 'archived' && (
                            <details className="oc-settings">
                              <summary>设置开放范围</summary>
                              <form
                                className="oc-row"
                                onSubmit={(e) => {
                                  e.preventDefault();
                                  const f = new FormData(e.currentTarget);
                                  void call(
                                    path + '/availability',
                                    {
                                      revision,
                                      subject: f.get('subject'),
                                      selectable: f.has('selectable'),
                                      reusable: f.has('reusable'),
                                    },
                                    'PUT',
                                  );
                                }}
                              >
                                <input
                                  name="subject"
                                  placeholder="设置学科"
                                  maxLength={60}
                                  defaultValue={x.subject}
                                />
                                <label>
                                  <input
                                    type="checkbox"
                                    name="selectable"
                                    defaultChecked={!!x.selectable}
                                  />{' '}
                                  开放选课
                                </label>
                                <label>
                                  <input
                                    type="checkbox"
                                    name="reusable"
                                    defaultChecked={!!x.reusable}
                                  />{' '}
                                  教师可引用
                                </label>
                                <button>保存范围</button>
                              </form>
                            </details>
                          )
                        )}
                      </>
                    )}
                  </article>
                );
              })}
              {!items.length && <p>当前没有可显示的课程</p>}
              {total > 30 && (
                <div className="oc-row">
                  <button disabled={page === 1} onClick={() => paginate(page - 1)}>
                    上一页
                  </button>
                  {page}
                  <button disabled={page * 30 >= total} onClick={() => paginate(page + 1)}>
                    下一页
                  </button>
                </div>
              )}
            </>
          )}
          {preview && (
            <dialog
              ref={(el) => {
                if (el && !el.matches(':modal')) {
                  el.close();
                  el.showModal();
                }
              }}
              onCancel={() => show(undefined)}
            >
              <button onClick={() => show(undefined)}>关闭预览</button>
              <h2>{preview.snapshot.title}</h2>
              <p>{preview.snapshot.description}</p>
              {preview.previous && (
                <p>
                  相比 V{preview.previous}，变动项为{' '}
                  {preview.changes?.map((k) => fields[k] || k).join('、') || '无'}
                </p>
              )}
              {preview.snapshot.chapters.map((c, i) => (
                <section key={i}>
                  <h3>{c.title}</h3>
                  {c.lessons.map((l, j) => (
                    <div key={j}>
                      {l.title} · {l.required ? '必学' : '选学'} · {l.resources.length} 份资料 ·{' '}
                      {l.skill_ids.length} 个知识点
                      {l.videos?.map((v, n) => (
                        <p key={n}>
                          {v.source_url ? (
                            <a href={v.source_url} target="_blank" rel="noreferrer">
                              {v.title}
                            </a>
                          ) : (
                            v.title
                          )}{' '}
                          · {v.source_license}
                        </p>
                      ))}
                    </div>
                  ))}
                </section>
              ))}
            </dialog>
          )}
        </fieldset>
      )}
    </section>
  );
}
