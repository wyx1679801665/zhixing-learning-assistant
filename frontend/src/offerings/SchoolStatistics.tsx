import { useEffect, useState } from 'react';
import { overview } from './reportCompatibility';
import { Report, Bar } from './Report';
import { Pages } from './Pages';
import { collect, csv, period } from './reportTools';
export type Row = {
  id: string;
  title: string;
  number: number;
  subject: string;
  enrolled: number;
  started: number;
  completed: number;
  rate: number | null;
  adoptions: number;
  selectable: number;
  status: string;
};
export type Result = {
  legacyRows?: Row[];
  items: Row[];
  total: number;
  totals: Pick<Row, 'enrolled' | 'completed' | 'adoptions'>;
};
const defaults = {
  q: '',
  subject: '',
  status: '',
  sort: 'enrolled',
  direction: 'desc',
  start: '',
  end: '',
};
export function SchoolStatistics({ refresh }: { refresh: number }) {
  const [f, filter] = useState(defaults),
    [page, change] = useState(1),
    [selected, show] = useState<Row>(),
    [data, set] = useState<Result>(),
    [error, fail] = useState(''),
    [busy, wait] = useState(false),
    [version, reload] = useState(0);
  const { start, end, ...other } = f;
  const url =
    '/school-courses/reports/overview?' + new URLSearchParams(other) + '&' + period(start, end);
  function update(fields: Partial<typeof defaults>) {
    filter({ ...f, ...fields });
    change(1);
  }
  function preset(days: number) {
    const now = new Date(),
      first = new Date();
    first.setDate(now.getDate() - days + 1);
    const date = (d: Date) => d.toLocaleDateString('sv-SE');
    update({ start: days ? date(first) : '', end: days ? date(now) : '' });
  }
  useEffect(() => {
    let live = true;
    fail('');
    set(undefined);
    const timer = setTimeout(async () => {
      try {
        const result = await overview(url, page, () => live);
        if (live) set(result);
      } catch (e) {
        if (live) fail((e as Error).message);
      }
    }, 180);
    return () => {
      live = false;
      clearTimeout(timer);
    };
  }, [url, page, refresh, version]);
  async function exportAll() {
    wait(true);
    fail('');
    try {
      const rows = data?.legacyRows ?? (await collect<Row>(url, 'items'));
      csv('全校课程统计', [
        [
          '课程',
          '版本',
          '学科',
          '状态',
          '当前选课人数',
          '活跃人数',
          '完成人数',
          '完成率',
          '班级引用次数',
          '活跃与引用开始日',
          '结束日',
        ],
        ...rows.map((x) => [
          x.title,
          x.number,
          x.subject,
          x.status === 'archived' ? '归档' : x.selectable ? '在招' : '停招',
          x.enrolled,
          x.started,
          x.completed,
          x.rate === null ? '—' : x.rate + '%',
          x.adoptions,
          start,
          end,
        ]),
      ]);
    } catch (e) {
      fail((e as Error).message);
    } finally {
      wait(false);
    }
  }
  if (selected)
    return (
      <Report
        course={{ ...selected, mode: 'school_optional', class_name: null }}
        start={start}
        end={end}
        back={() => {
          show(undefined);
          reload(version + 1);
        }}
      />
    );
  return (
    <div className="lr">
      <div className="lr-row">
        <h2>全校课程学习统计</h2>
        <button onClick={() => reload(version + 1)}>刷新统计</button>
        <button disabled={busy || !data?.total} onClick={exportAll}>
          导出统计 CSV
        </button>
      </div>
      <div className="lr-row">
        <input
          placeholder="搜索课程"
          aria-label="统计课程名称"
          value={f.q}
          onChange={(e) => update({ q: e.target.value })}
        />
        <input
          placeholder="学科分类"
          aria-label="统计学科"
          value={f.subject}
          onChange={(e) => update({ subject: e.target.value })}
        />
        <select
          aria-label="统计开放状态"
          value={f.status}
          onChange={(e) => update({ status: e.target.value })}
        >
          <option value="">全部已发布</option>
          <option value="open">在招</option>
          <option value="paused">停招</option>
          <option value="archived">已归档</option>
        </select>
        <select
          aria-label="课程排序"
          value={f.sort}
          onChange={(e) => update({ sort: e.target.value })}
        >
          <option value="enrolled">选课人数</option>
          <option value="started">活跃人数</option>
          <option value="rate">完成率</option>
          <option value="adoptions">班级引用</option>
        </select>
        <button onClick={() => update({ direction: f.direction === 'desc' ? 'asc' : 'desc' })}>
          {f.direction === 'desc' ? '从高到低 ↓' : '从低到高 ↑'}
        </button>
      </div>
      <div className="lr-row">
        活跃与引用日期
        <input
          type="date"
          aria-label="开始日期"
          value={start}
          onChange={(e) => update({ start: e.target.value })}
        />{' '}
        至
        <input
          type="date"
          aria-label="结束日期"
          value={end}
          onChange={(e) => update({ end: e.target.value })}
        />
        {[7, 30, 0].map((d) => (
          <button key={d} onClick={() => preset(d)}>
            {d ? '近 ' + d + ' 天' : '全部日期'}
          </button>
        ))}
      </div>
      <small>
        日期仅影响活跃和引用。活跃按课时或视频进度最近更新时间统计。下方为筛选结果总计，课程各版本分开统计。
      </small>
      {error && (
        <p role="alert">
          {error} <button onClick={() => reload(version + 1)}>重试</button>
        </p>
      )}
      {data ? (
        <>
          <div className="lr-cards">
            {[
              f.status === 'archived' ? '归档课程' : '已发布课程',
              '当前选课人次',
              '课程完成人次',
              '班级引用次数',
            ].map((label, i) => (
              <div className="card" key={label}>
                {label}
                <strong>
                  {
                    [
                      data.total,
                      data.totals.enrolled,
                      data.totals.completed,
                      data.totals.adoptions,
                    ][i]
                  }
                </strong>
              </div>
            ))}
          </div>
          {!data.total && <p>没有符合条件的课程</p>}
          {data.items.map((x) => (
            <div key={x.id} className="lr-course">
              <div>
                <b>{x.title}</b>
                <small>
                  第 {x.number} 版 · {x.subject || '未分类'} ·{' '}
                  {x.status === 'archived' ? '已归档' : x.selectable ? '在招' : '停招'}
                </small>
              </div>
              <span>
                选课 {x.enrolled} 人 · 活跃 {x.started} 人
              </span>
              <div>
                <small>完成 {x.completed} 人</small>
                <Bar value={x.completed} total={x.enrolled} />
              </div>
              <span>班级引用 {x.adoptions} 次</span>
              <button onClick={() => show(x)}>查看学情</button>
            </div>
          ))}
          <Pages total={data.total} page={page} change={change} />
        </>
      ) : (
        !error && <p>正在汇总…</p>
      )}
    </div>
  );
}
