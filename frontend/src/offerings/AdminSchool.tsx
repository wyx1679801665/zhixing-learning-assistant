import { useState, useEffect, useRef } from 'react';
import {LessonPreview} from './LessonPreview';
import {Quality} from "./Companion";
import { Professional } from "./Professional";
import { api, ApiError } from '../api';
import { Course, Draft, root, copyDraft } from './model';
import { SchoolDraft, SchoolCourseSettings, Access } from './SchoolCourseSettings';
import { TeacherEditor } from './TeacherEditor';
import { Modal } from './TeachingContent';
import { SchoolStatistics } from './SchoolStatistics';
import { Report } from './Report';
import { Player } from './Player';
import {
  Version,
  RequestRow,
  group,
  base,
  library,
  flagged,
  states,
  Checked,
  inspectSnapshot,
  lessons,
  locate,
  dateText,
  broken,
} from './schoolTools';
import { Action, CourseList, Resources, resourceDefault, filters } from './SchoolLists';
import {
  Outline,
  Materials,
  ReviewList,
  ReviewPanel,
  reviewDefault,
  filteredRequests,
} from './SchoolReview';
import './school-management.css';

type Panel = {
  title: Action | '创建课程' | '申请审核' | '审核完成';
  v?: Version;
  i?: number;
  request?: RequestRow;
  result?: string;
};
const tabs = ['课程管理', '入库审核', '资源检查', '学习统计'];
export function AdminSchool() {
  const [tab, go] = useState(0),
    [rows, list] = useState<Version[]>([]),
    [requests, queue] = useState<RequestRow[]>([]);
  const [f, filter] = useState(filters),
    [review, screen] = useState(reviewDefault),
    [resource, scope] = useState(resourceDefault);
  const [panel, open] = useState<Panel>(),
    [data, show] = useState<Checked>(),
    [note, write] = useState(''),
    [choice, choose] = useState(''),
    [access, configure] = useState<Access>();
  const [draft, edit] = useState<Draft>(),
    [position, focus] = useState<Awaited<ReturnType<typeof locate>>>(),
    [report, stats] = useState<Version>(),
    [preview, play] = useState<Course>();
  const [error, fail] = useState(''),
    [loading, load] = useState(true),
    [busy, wait] = useState(false),
    [refresh, reload] = useState(0),
    [copy, copyMode] = useState(false),
    [msg, notify] = useState(''),
    [stale, conflict] = useState(false);
  const scroll = useRef(0),
    lock = useRef(false);
  const v = panel?.v,
    i = panel?.i,
    title = panel?.title;
  const [built, toggleBuilt] = useState(false);
  const [extra, toggleExtra] = useState(false);
  const [catalog, setCatalog] = useState<string[]>([]);
  const groups = group(rows),
    pending = requests.filter((r) => r.state === 'pending');
  const count = (test: (v: Version) => boolean) =>
    Array.from(groups.values()).filter((g) => g.some(test)).length;
  const counts = [
    groups.size,
    count((v) => v.status === 'published' ),
    count(v=>v.status==='draft'),
    pending.length,
    count(flagged),
  ];
  useEffect(() => {
    let live = true;
    load(true);
    api<{oid:string}[]>('/professional').then(items=>{if(live)setCatalog(items.map(x=>x.oid))}).catch(()=>{if(live)setCatalog([])});
    Promise.all([library(() => live), api<RequestRow[]>(base + '/submissions')])
      .then(([r, q]) => {
        if (!live) return;
        list(r);
        queue(q);
      })
      .catch((e) => {
        if (live) fail(e.message);
      })
      .finally(() => {
        if (live) load(false);
      });
    return () => {
      live = false;
    };
  }, [refresh]);
  useEffect(() => {
    if (msg) {
      const id = setTimeout(() => notify(''), 4200);
      return () => clearTimeout(id);
    }
  }, [msg]);
  useEffect(() => {
    let live = true;
    show(undefined);
    if (panel && (title === '预览' || title === '复核资源' || title === '申请审核')) {
      const path = panel.request ? '/submissions/' + panel.request.id : '/' + v!.id + '/preview';
      api(base + path)
        .then(inspectSnapshot)
        .then((result) => {
          if (live) show(result);
        })
        .catch((e) => {
          if (live) fail(e.message);
        });
    }
    return () => {
      live = false;
    };
  }, [panel]);
  function modal(p?: Panel) {
    fail('');
    conflict(false);
    write('');
    choose('');
    show(undefined);
    open(p);
    if (p?.v)
      configure({
        number: p.v.number,
        subject: p.v.subject,
        selectable: !!p.v.selectable,
        reusable: !!p.v.reusable,
      });
  }
  function refreshAll() {
    modal();
    reload((n) => n + 1);
  }
  function back() {
    edit(undefined);
    focus(undefined);
    stats(undefined);
    play(undefined);
    refreshAll();
    requestAnimationFrame(() => window.scrollTo(0, scroll.current));
  }
  function leave() {
    scroll.current = window.scrollY;
    modal();
    copyMode(false);
    window.scrollTo(0, 0);
  }
  async function run(fn: () => Promise<void>) {
    if (lock.current) return;
    lock.current = true;
    wait(true);
    fail('');
    try {
      await fn();
    } catch (e) {
      const changed = e instanceof ApiError && e.status === 409;
      conflict(changed);
      fail((e as Error).message + (changed ? '。请刷新后核对最新状态。' : ''));
    } finally {
      wait(false);
      lock.current = false;
    }
  }
  async function start(id: string, source?: Version, index?: number, duplicate = false) {
    const course = await api<Course>(root + '/' + id);
    const check = index === undefined ? undefined : source?.checks[index];
    const target = await locate(
      course,
      check && { id: check.id, title: check.title, index: index! },
    );
    leave();
    focus(target);
    edit(duplicate ? copyDraft(course) : course);
  }
  const [statisticsVisited, visited] = useState(false);
  function change(n: number) {
    if (n === 3) visited(true);
    toggleBuilt(false);
    go(n);
    copyMode(false);
    modal();
  }
  function action(a: Action, x: Version, index?: number) {
    if (a === '查看学情') {
      leave();
      stats(x);
      return;
    }
    if (a === '继续编辑' || a === '复制课程') {
      void run(() => start(x.id, undefined, undefined, a === '复制课程'));
      return;
    }
    if (a === '处理资源') {
      toggleExtra(!flagged(x) && !!x.course_id && x.series.startsWith('professional-'));
      scope({ ...resourceDefault, id: x.id, type: flagged(x) ? '待处理' : '全部课时' });
      change(2);
      window.scrollTo(0, 0);
      return;
    }
    if (a === '修复课时') {
      const series = groups.get(x.series)!;
      const target = series.find((r) => r.status === 'draft');
      if (target) {
        if (!target.mine) modal({ title: '接管课程', v: target });
        else void run(() => start(target.id, x, index));
        return;
      }
      if (series[0].id !== x.id) {
        modal({ title: '版本记录', v: x });
        fail('这是历史版本，请检查最新版本。旧版问题仍需单独复核。');
        return;
      }
      a = '创建新版';
    }
    modal({ title: a, v: x, i: index });
  }
  function reviewRequest(request: RequestRow) {
    modal({ title: '申请审核', request });
  }
  function decide(decision: 'approve' | 'return', comment: string) {
    const request = panel!.request!;
    void run(async () => {
      const result = await api(base + '/submissions/' + request.id + '/review', 'POST', {
        revision: request.revision,
        decision,
        comment,
      });
      queue((q) =>
        q.map((x) =>
          x.id === request.id ? { ...x, state: decision, comment, result: result.id } : x,
        ),
      );
      modal({ title: '审核完成', result: result.id });
      reload((n) => n + 1);
    });
  }
  function save() {
    if (!v) return;
    void run(async () => {
      const path = base + '/' + v.id,
        revision = v.revision;
      if (title === '创建新版') {
        const result = await api(path + '/versions', 'POST', { revision });
        refreshAll();
        await start(result.id, v, i);
        return;
      }
      if (title === '设置开放范围' && access) {
        const { subject, selectable, reusable } = access;
        await api(path + '/availability', 'PUT', { revision, subject, selectable, reusable });
      } else if (title === '接管课程')
        await api(path + '/transfer', 'POST', { revision, reason: note.trim() });
      else if (title === '归档课程')
        await api(root + '/' + v.id + '/archive', 'POST', { revision });
      else if (title === '复核资源')
        await api(path + '/checks/' + v.checks[i!].id, 'PUT', {
          revision,
          state: choice,
          note: note.trim(),
        });
      else return;
      notify(
        (
          {
            设置开放范围: '开放范围已更新',
            接管课程: '课程已转交给你管理',
            归档课程: '课程已归档',
            复核资源: '复核结果已保存',
          } as Record<string, string>
        )[title],
      );
      refreshAll();
    });
  }
  if (draft)
    return (
      <SchoolDraft back={back} draft={draft}>
        {(a) => (
          <TeacherEditor initial={draft} classes={[]} back={back} access={a} position={position} />
        )}
      </SchoolDraft>
    );
  if (report)
    return <Report course={{ ...report, mode: 'school_optional', class_name: null }} back={back} />;
  if (preview)
    return (
      <>
        <button onClick={back}>← 返回课程库</button>
        <Player student={false} course={preview} />
      </>
    );
  const next = filteredRequests(requests, review).find((x) => x.state === 'pending') || pending[0];
  const feedback = error && (
    <p role="alert" className="error">
      {error} <button onClick={refreshAll}>刷新列表</button>
    </p>
  );
  const ready =
    title === '设置开放范围' ||
    title === '创建新版' ||
    title === '接管课程' ||
    title === '归档课程' ||
    title === '复核资源';
  return (
    <section
      className="sg"
      onKeyDown={(e) => {
        if (e.key === 'Escape' && !panel) {
          const menu = e.currentTarget.querySelector<HTMLDetailsElement>('.sg-more[open]');
          if (menu) {
            menu.open = false;
            menu.querySelector('summary')?.focus();
          }
        }
      }}
    >
      <fieldset disabled={busy || loading}>
        <div className="sg-row">
          <h2 className="sg-fill">全校课程库</h2>
          <button aria-expanded={built} onClick={()=>toggleBuilt(!built)}>{built?"收起内置课程":"内置课程"}</button>
          <button onClick={refreshAll}>刷新</button>
          <button className="primary" onClick={() => modal({ title: '创建课程' })}>
            ＋ 创建课程
          </button>
        </div>
        <div className="sg-overview">
          {['全部课程', '已发布', '草稿', '待审核申请', '链接或资料异常'].map((name, k) => (
            <button
              key={k}
              className={k > 2 && counts[k] ? 'sg-attention' : ''}
              onClick={() => {
                change([0, 0, 0, 1, 2][k]);
                if (k < 3) filter({ ...filters, status: ['', 'published','draft'][k] });
                if (k === 3) screen(reviewDefault);
                if (k === 4) {toggleExtra(false);scope(resourceDefault);}
              }}
            >
              <span>{name}</span>
              <strong>{loading ? '…' : counts[k]}</strong>
              <small>{k === 3 ? '份' : '门'}　↗</small>
            </button>
          ))}
        </div>
        {!loading && !built && tab===0 && (catalog.some(id=>!rows.some(x=>x.id===id)) ?
          <button onClick={()=>toggleBuilt(true)}>有内置课程尚未导入，查看准备清单 →</button> :
          counts[2]>0 && !f.status && <button onClick={()=>filter({...filters,status:'draft'})}>还有 {counts[2]} 门草稿，核对后可批量发布 →</button>)}
        {built && <Professional refresh={refreshAll} />}
        <nav className="sg-row">
          {tabs.map((t, k) => (
            <button key={t} aria-pressed={k === tab} onClick={() => change(k)}>
              {t}
              {k === 1 ? ' · ' + counts[3] : k === 2 ? ' · ' + counts[4] : ''}
            </button>
          ))}
        </nav>
        {loading && <p role="status">正在更新课程库…</p>}
        {!panel && feedback}
        {msg && (
          <p role="status" className="sg-success">
            {msg}
          </p>
        )}
        {tab === 0 && (
          <>
            {copy && (
              <p>
                选择本人负责的课程，创建独立副本。
                <button onClick={() => copyMode(false)}>取消复制</button>
              </p>
            )}
            <CourseList refresh={refreshAll} busy={busy} wait={wait} groups={groups} f={f} set={filter} act={action} copy={copy} />
          </>
        )}
        {tab === 1 && <ReviewList rows={requests} f={review} set={screen} open={reviewRequest} />}
        {tab === 2 && <>
          <div className="sg-row">
            <button aria-pressed={!extra} onClick={()=>toggleExtra(false)}>链接与资料</button>
            <button aria-pressed={extra} onClick={()=>{toggleExtra(true)}}>课时讲义、视频与反馈</button>
            {resource.id && <button onClick={()=>scope(resourceDefault)}>查看所有课程</button>}
          </div>
          {extra ? <Quality key={resource.id} cid={rows.find(r=>r.id===resource.id)?.course_id} refresh={refreshAll}/> :
            <Resources rows={rows} f={resource} set={scope} act={action} />}
        </>}
        <div hidden={tab !== 3}>{statisticsVisited && <SchoolStatistics refresh={refresh} />}</div>
      </fieldset>
      {panel && (
        <Modal
          key={title + String(v?.id || panel.request?.id)}
          title={panel.title}
          close={() => modal()}
          locked={busy}
        >
          {feedback}
          <fieldset disabled={busy || stale}>
            {title === '创建课程' && (
              <div className="sg-create">
                <button
                  onClick={() => {
                    leave();
                    edit({
                      title: '',
                      description: '',
                      prerequisites: '',
                      mode: 'school_optional',
                      class_id: null,
                      course_id: null,
                      chapters: [],
                    });
                  }}
                >
                  创建新课程<small>从空白章节开始</small>
                </button>
                <button
                  onClick={() => {
                    change(0);
                    filter(filters);
                    copyMode(true);
                  }}
                >
                  复制已有课程<small>沿用教学内容，创建独立副本</small>
                </button>
                <button
                  onClick={() => {
                    change(1);
                    screen(reviewDefault);
                  }}
                >
                  从教师申请入库<small>查看并审核教师提交的课程</small>
                </button>
              </div>
            )}
            {title === '审核完成' && (
              <>
                <p>
                  {panel.result
                    ? '已通过审核，全校草稿尚未开放。'
                    : '已退回，教师可以查看修改意见。'}
                </p>
                <div className="sg-row">
                  {next && (
                    <button disabled={loading} onClick={() => reviewRequest(next)}>
                      继续审核下一份
                    </button>
                  )}
                  {panel.result && (
                    <button className="primary" onClick={() => run(() => start(panel.result!))}>
                      前往编辑课程
                    </button>
                  )}
                  <button onClick={() => modal()}>返回列表</button>
                </div>
              </>
            )}
            {['申请审核', '复核资源', '预览'].includes(title!) && !data && !error && (
              <p>正在核对课程内容…</p>
            )}
            {title === '申请审核' && panel.request && data && (
              <ReviewPanel x={panel.request} data={data} decide={decide} />
            )}
            {v && (
              <>
                {title !== '预览' && (
                  <p>
                    <b>{v.title}</b> · 第 {v.number} 版 · {v.teacher_name}
                  </p>
                )}
                {title === '预览' && data && (
                  <>
                    {i !== undefined && <p>{v.checks[i]?.title}</p>}
                    <LessonPreview data={data} initial={i}/>
                    <details><summary>完整大纲与修改记录</summary><Outline data={data} focus={i} /></details>
                    {v.status!=='draft' && <button onClick={()=>action('查看学情',v)}>查看学情</button>}
                    {data.blocking.map((t, k) => (
                      <p key={k} className="sg-warn">
                        {t}
                      </p>
                    ))}
                    {v.mine && (
                      <button
                        onClick={() =>
                          run(async () => {
                            const d = await api<Course>(root + '/' + v.id);
                            leave();
                            play(d);
                          })
                        }
                      >
                        学生视角预览
                      </button>
                    )}
                  </>
                )}
                {title === '版本记录' &&
                  groups.get(v.series)?.map((x, n, g) => (
                    <article key={x.id} className="sg-box">
                      <b>
                        第 {x.number} 版 · {states[x.status]}{' '}
                        {x.status === 'published' &&
                        g.find((y) => y.status === 'published')?.id !== x.id
                          ? '（历史版本）'
                          : ''}
                      </b>
                      <p>
                        {x.title} · {x.enrolled_count} 人选课 · {dateText(x.updated_at)}
                      </p>
                      <div className="sg-row">
                        <button onClick={() => action('预览', x)}>预览与版本差异</button>
                        {x.status !== 'draft' && (
                          <button onClick={() => action('查看学情', x)}>查看学情</button>
                        )}
                        {x.status === 'draft' && x.mine && (
                          <button onClick={() => action('继续编辑', x)}>继续编辑</button>
                        )}
                        {x.status === 'published' && n === 0 && x.mine && (
                          <button onClick={() => action('创建新版', x)}>创建新版</button>
                        )}
                        <button onClick={() => action('处理资源', x)}>查看资源</button>
                      </div>
                    </article>
                  ))}
                {title === '设置开放范围' && access && (
                  <>
                    <label>
                      学科分类
                      <input
                        value={access.subject}
                        maxLength={60}
                        onChange={(e) => configure({ ...access, subject: e.target.value })}
                      />
                    </label>
                    <SchoolCourseSettings
                      value={access}
                      onChange={configure}
                      draft={v.status === 'draft'}
                    />
                    <p>
                      {v.status === 'draft'
                        ? '设置在正式发布后生效。'
                        : '关闭新选课后，已有学生仍可以继续学习。'}
                    </p>
                  </>
                )}
                {title === '接管课程' && (
                  <>
                    <p>接管后你将负责此版本，原负责人失去编辑权限。已有学习记录保留。</p>
                    <label>
                      接管原因（必填）
                      <textarea
                        maxLength={500}
                        value={note}
                        onChange={(e) => write(e.target.value)}
                      />
                    </label>
                  </>
                )}
                {title === '创建新版' && (
                  <p>
                    复制当前内容并移除不可用附件。新版发布前原版照常使用，发布后原版停止新选课和引用，原有学生继续使用旧版。旧版资源问题仍需复核。
                  </p>
                )}
                {title === '归档课程' && (
                  <>
                    <p className="sg-warn">
                      已有 {v.enrolled_count} 人选课。归档后学生无法继续学习，已有记录保留。
                    </p>
                    <p>若只想暂停新选课，请调整开放范围。</p>
                    <button onClick={() => action('设置开放范围', v)}>设置开放范围</button>
                  </>
                )}
                {title === '复核资源' && data && i !== undefined && (
                  <>
                    <h3>{v.checks[i].title}</h3>
                    {lessons(data.snapshot)[i] && (
                      <Materials lesson={lessons(data.snapshot)[i].lesson} />
                    )}
                    <p>复核结果按整个课时保存。请在说明中注明具体链接，复核不会解除资料异常。</p>
                    {v.checks[i].note && <p>上次记录 · {v.checks[i].note}</p>}
                    <div className="sg-row">
                      {[
                        ['broken', '存在失效链接'],
                        ['verified', '复核通过'],
                      ].map(([k, t]) => (
                        <button key={k} aria-pressed={k === choice} onClick={() => choose(k)}>
                          {t}
                        </button>
                      ))}
                    </div>
                    <label>
                      复核说明
                      <textarea
                        value={note}
                        maxLength={500}
                        onChange={(e) => write(e.target.value)}
                      />
                    </label>
                  </>
                )}
                {ready && (
                  <div className="sg-row">
                    <button onClick={() => modal()}>取消</button>
                    <button
                      className="primary"
                      disabled={
                        (title === '接管课程' && !note.trim()) ||
                        (title === '复核资源' && (!choice || !data))
                      }
                      onClick={save}
                    >
                      {title === '归档课程'
                        ? '确认归档'
                        : title === '复核资源'
                          ? '保存复核结果'
                          : title === '设置开放范围'
                            ? '保存设置'
                            : title === '创建新版'
                              ? '确认创建'
                              : '确认接管'}
                    </button>
                  </div>
                )}
              </>
            )}
          </fieldset>
        </Modal>
      )}
    </section>
  );
}
