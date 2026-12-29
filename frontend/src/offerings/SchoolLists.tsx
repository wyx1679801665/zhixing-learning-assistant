import { useEffect, useState } from 'react';
import { api } from '../api';
import { root, Course } from './model';
import { problem } from './teacherTools';
import {
  base,
  Version,
  Check,
  states,
  primary,
  lessons,
  flagged,
  broken,
  files,
  dateText,

} from './schoolTools';

export type Action =
  | '预览'
  | '版本记录'
  | '设置开放范围'
  | '创建新版'
  | '复制课程'
  | '接管课程'
  | '归档课程'
  | '查看学情'
  | '继续编辑'
  | '处理资源'
  | '复核资源'
  | '修复课时';
export type Command = (a: Action, v: Version, i?: number) => void;
export const filters = {
  origin: '',
  q: '',
  subject: '',
  status: '',
  open: '',
  reuse: '',
  risk: '',
  sort: '',
  page: 1,
};
export type Filters = typeof filters;
export type Groups = Map<string, Version[]>;
export function Pager({ n, page, set, size=9 }: { size?:number; n: number; page: number; set: (p: number) => void }) {
  return n > size ? (
    <div className="sg-row">
      <button disabled={page === 1} onClick={() => set(page - 1)}>
        上一页
      </button>
      {page} / {Math.ceil(n / size)}
      <button disabled={page * size >= n} onClick={() => set(page + 1)}>
        下一页
      </button>
    </div>
  ) : null;
}
export function CourseList({
  groups, refresh, busy, wait,
  f,
  set,
  copy,
  act,
}: {
  groups: Groups; refresh:()=>void; busy:boolean; wait:(value:boolean)=>void;
  f: Filters;
  set: (f: Filters) => void;
  copy: boolean;
  act: Command;
}) {
  const update = (patch: Partial<Filters>) => set({ ...f, page: 1, ...patch });
  const choices = [
    ['', '全部课程'],
    ['mine', '我负责的'],
    ['draft', '草稿'],
    ['published', '已发布'],
    ['archived', '已归档'],
  ];
  const rows = Array.from(groups.values())
    .map((list) => {
      const matches = list.filter(
        (x) =>
          (!copy || x.mine) &&
          (!f.origin || (x.series.startsWith('professional-')?'built':'other')===f.origin) &&
          (!f.status || (f.status === 'mine' ? x.mine : x.status === f.status)) &&
          (!f.open || (x.status === 'published' && String(Number(x.selectable)) === f.open)) &&
          (!f.reuse || (x.status === 'published' && String(Number(x.reusable)) === f.reuse)) &&
          (!f.risk || Number(flagged(x)).toString() === f.risk) &&
          [x.title, x.teacher_name].some((v) =>
            v.toLowerCase().includes(f.q.trim().toLowerCase()),
          ) &&
          x.subject.toLowerCase().includes(f.subject.trim().toLowerCase()),
      );
      return primary(matches);
    })
    .filter(Boolean)
    .sort((a, b) =>
      f.sort === 'title'
        ? a.title.localeCompare(b.title, 'zh')
        : f.sort === 'enrolled'
          ? b.enrolled_count - a.enrolled_count
          : b.updated_at.localeCompare(a.updated_at),
    );
  const page = Math.min(f.page, Math.ceil(rows.length / 12) || 1);
  const current=rows.slice((page-1)*12,page*12)
  const [ids,pick]=useState<string[]>([]), [result,message]=useState('')
  const [mode,modeSet]=useState(''), [student,S]=useState(false), [teacher,T]=useState(false)
  useEffect(()=>{pick([])},[JSON.stringify({...f,page:0}),mode,copy,Array.from(groups.values()).map(g=>g.map(v=>v.id+'@'+v.revision).join(',')).join('|')])
  const valid=(v:Version,m=mode)=>v.mine && !!m && v.status===(m==='发布'?'draft':'published') &&
    (m!=='发布'||!flagged(v)) && (m==='发布'||groups.get(v.series)?.find(x=>x.status!=='draft')?.id===v.id)
  const selected=rows.filter(v=>valid(v)&&ids.includes(v.id))
  async function apply(m:string,items:Version[]){
    if(busy || !items.length)return
    const hint=m==='归档'?'学生将无法继续学习，已有记录保留。':m==='发布'?
      '沿用各草稿的开放设置。学生可选 '+items.filter(x=>x.selectable).length+' 门，教师可引用 '+items.filter(x=>x.reusable).length+' 门。新版发布会关闭旧版新增选课和引用。':
      '覆盖所选课程的开放设置。学生自选'+(student?'开启':'关闭')+'，教师引用'+(teacher?'开启':'关闭')+'。'
    if(!confirm('确认'+m+' '+items.length+' 门课程？'+hint+'\n'+items.map(x=>x.title).join('、')))return
    wait(true)
    let n=0
    try{
      for(const x of items){
        message('正在'+m+' '+(n+1)+' / '+items.length)
        const revision=x.revision
        if(m==='设置权限')await api(base+'/'+x.id+'/availability','PUT',{revision,subject:x.subject,selectable:student,reusable:teacher})
        else await api(root+'/'+x.id+(m==='归档'?'/archive':'/publish'),'POST',{revision})
        n++
      }
      message('已完成'+m+' '+n+' 门')
    }catch(e){
      message('已确认成功 '+n+' 门，在《'+items[n].title+'》处停止。'+(e as Error).message+'。其余 '+(items.length-n-1)+' 门未执行，请核对最新状态。')
    }finally{pick([]);wait(false);refresh()}
  }
  return (
    <>
      <div className="sg-row">
        <input
          aria-label="课程或负责人"
          placeholder="搜索课程名称或负责人"
          value={f.q}
          onChange={(e) => update({ q: e.target.value })}
        />
        <input
          aria-label="筛选学科"
          placeholder="学科分类"
          value={f.subject}
          onChange={(e) => update({ subject: e.target.value })}
        />
        <button onClick={() => set(filters)}>重置</button>
      </div>
      <details>
        <summary>更多筛选 {f.open || f.reuse || f.risk || f.origin || f.sort ? '· 已设置' : ''}</summary>
        <div className="sg-row">
          {(
            [
              ['open', '学生选课', '开放选课', '停止选课'],
              ['reuse', '教师引用', '允许引用', '禁止引用'],
              ['risk', '资源状态', '有异常', '无异常'],
            ] as const
          ).map(([k, label, on, off]) => (
            <select
              key={k}
              aria-label={label}
              value={f[k]}
              onChange={(e) => update({ [k]: e.target.value })}
            >
              <option value="">{label} · 全部</option>
              <option value="1">{on}</option>
              <option value="0">{off}</option>
            </select>
          ))}
          <select aria-label="课程来源" value={f.origin} onChange={e=>update({origin:e.target.value})}>
            <option value="">全部来源</option><option value="built">内置课程</option><option value="other">其他课程</option>
          </select>
          <select
            aria-label="课程排序"
            value={f.sort}
            onChange={(e) => update({ sort: e.target.value })}
          >
            <option value="">最近更新</option>
            <option value="title">课程名称</option>
            <option value="enrolled">选课人数</option>
          </select>
        </div>
      </details>
      <div className="sg-row">
        {choices.map(([key, label]) => (
          <button key={key} aria-pressed={key === f.status} onClick={() => update({ status: key })}>
            {label}
          </button>
        ))}
        <small>共 {rows.length} 门 · 同一课程合并展示</small>
      </div>
      {!copy && <div className="sg-row sg-batch">
        <select aria-label="课程批量操作" value={mode} onChange={e=>{modeSet(e.target.value);pick([]);message('')}}>
          <option value="">批量操作</option><option value="发布">发布草稿</option><option value="设置权限">设置已发布课程权限</option><option value="归档">归档已发布课程</option>
        </select>
        {mode && <>
          <button onClick={()=>pick([...new Set([...ids,...current.filter(x=>valid(x)).map(x=>x.id)])])}>全选本页</button>
          <button onClick={()=>pick(rows.filter(x=>valid(x)).map(x=>x.id))}>全选筛选结果（{rows.filter(x=>valid(x)).length}）</button>
          <button onClick={()=>pick([])}>清空选择</button>
          {mode==='设置权限'&&<>
            <label><input type="checkbox" checked={student} onChange={e=>S(e.target.checked)}/>学生可选</label>
            <label><input type="checkbox" checked={teacher} onChange={e=>T(e.target.checked)}/>教师可引用</label>
          </>}
          <button className="primary" disabled={!selected.length} onClick={()=>apply(mode,selected)}>{mode}（{selected.length}）</button>
          <small>仅限我负责且状态允许的课程。{mode==='发布'?'沿用草稿权限，跳过资源异常。请先筛选草稿以包含新版。':'仅限最新发布且未归档的课程。'}</small>
        </>}
        {result&&<span role="status">{result}</span>}
      </div>}
      {!rows.length && <p>没有符合条件的课程</p>}
      <div className="sg-grid">
        {current.map((v) => (
          <CourseCard controls={<>
            {mode&&!copy&&<input type="checkbox" aria-label={'选择'+v.title} disabled={!valid(v)} checked={ids.includes(v.id)} onChange={e=>pick(e.target.checked?[...ids,v.id]:ids.filter(id=>id!==v.id))}/>}
          </>} publish={!copy&&valid(v,'发布')?<button onClick={()=>apply('发布',[v])}>发布</button>:null} key={v.id} v={v} versions={groups.get(v.series)!} act={act} copy={copy} />
        ))}
      </div>
      <Pager size={12} page={page} n={rows.length} set={(page) => update({ page })} />
    </>
  );
}
function CourseCard({ controls,publish,
  v,
  versions,
  act,
  copy,
}: {
  controls:React.ReactNode;publish:React.ReactNode;v: Version;
  versions: Version[];
  act: Command;
  copy: boolean;
}) {
  const draft = versions.find((x) => x.status === 'draft');
  const [metric, show] = useState('');
  const [done, progress] = useState<number>();
  useEffect(() => {
    let live = true;
    show('');
    progress(undefined);
    if (v.status === 'draft' && v.mine)
      api<Course>(root + '/' + v.id)
        .then((c) => {
          const rows = lessons(c),
            n = rows.filter((x) => !problem(x.lesson)).length;
          if (live) progress(n);
          if (live) show('已完善 ' + n + ' / ' + rows.length + ' 课时');
        })
        .catch(() => {
          if (live) show('完善情况暂不可用');
        });
    if (v.status === 'published')
      api(base + '/' + v.id + '/statistics')
        .then((x) => {
          if (live) show(v.enrolled_count + ' 人选课 · ' + x.adoptions + ' 次引用');
        })
        .catch(() => {
          if (live) show(v.enrolled_count + ' 人选课');
        });
    return () => {
      live = false;
    };
  }, [v]);
  const main: Action = copy
    ? '复制课程'
    : flagged(v) && v.status !== 'archived'
      ? '处理资源'
      : v.status === 'draft'
        ? v.mine
          ? '继续编辑'
          : '接管课程'
        : '查看学情';
  const actions: Action[] = ['版本记录', '处理资源'];
  if (v.status !== 'draft') actions.push('查看学情');
  if (!v.mine) actions.push('接管课程');
  else {
    if (v.status === 'draft') actions.push('继续编辑');
    if (v.status === 'draft') actions.push('设置开放范围');
    if (v.status === 'published' && versions[0].id === v.id) actions.push('创建新版');
    actions.push('复制课程');
    if (v.status === 'published') actions.push('归档课程');
  }
  return (
    <article className="sg-box sg-course">
      <div className="sg-row">
        {controls}<span className="sg-tag">{states[v.status]}</span>
        {versions[0].number > v.number && <small>{draft ? '有新版草稿' : '历史版本'}</small>}
      </div>
      <h3>{v.title}</h3>
      <div className="sg-desc" title={v.description}>{v.description||'暂无课程简介'}</div>
      <small>视频入口覆盖 {v.checks.filter(x=>x.has_video).length} / {v.checks.length} 节
      </small>
      <small>
        {v.subject || '未分类'} · {v.checks.length} 课时 · {v.mine ? '我负责' : v.teacher_name}
      </small>
      {metric && <div>{metric}</div>}
      {done !== undefined && (
        <progress aria-label="课时完善进度" value={done} max={v.checks.length || 1} />
      )}
      {v.status !== 'archived' && (
        <small>{v.status==='draft'?'发布后 · ':''}
          {v.selectable ? '学生可选课' : '停止选课'} · {v.reusable ? '教师可引用' : '未开放引用'}
        </small>
      )}
      {flagged(v) && <span className="sg-warn">{v.checks.filter(broken).length} 节待处理</span>}
      <div className="sg-row">
        <button className="primary" onClick={() => act(main, v)}>
          {main}
        </button>
        {publish}<button onClick={() => act('预览', v)}>预览</button>
        {v.mine && v.status === 'published' && (
          <button onClick={() => act('设置开放范围', v)}>设置开放范围</button>
        )}
        <details className="sg-more" name="sg-more">
          <summary>更多</summary>
          {draft && draft.id !== v.id && draft.mine && (
            <button onClick={() => act('继续编辑', draft)}>继续编辑新版</button>
          )}
          {actions
            .filter((x) => x !== main)
            .map((a) => (
              <button
                key={a}
                onClick={(e) => {
                  e.currentTarget.closest('details')!.open = false;
                  act(a, v);
                }}
              >
                {a === '处理资源' ? '查看资源' : a}
              </button>
            ))}
        </details>
      </div>
    </article>
  );
}

export const resourceDefault = { q: '', type: '待处理', id: '', page: 1 };
export type ResourceFilter = typeof resourceDefault;
export function Resources({
  rows,
  f,
  set,
  act,
}: {
  rows: Version[];
  f: ResourceFilter;
  set: (f: ResourceFilter) => void;
  act: Command;
}) {
  const update = (patch: Partial<ResourceFilter>) => set({ ...f, page: 1, ...patch });
  const all = rows
    .filter((v) => !f.id || f.id === v.id)
    .flatMap((v) => {
      return v.checks.map((c, i) => {
        const tips = [
          c.issues.includes('未关联知识点') ? '可关联知识点' : '',
          c.has_extensions===false ? '可补充拓展阅读' : '',
          c.missing_duration ? '可填写视频时长' : '',
        ].filter(Boolean);
        return { v, c, i, tips };
      });
    });
  const tests: Record<string, (c: Check, d: (typeof all)[number]) => boolean> = {
    待处理: broken,
    资料不可用: (c) => !!files(c).length,
    链接待修复: (c) => c.state === 'broken',
    链接与资料: (c, d) =>
      !!c.links.length || !!files(c).length || !!c.materials?.length || !!c.has_video,
    优化建议: (_, d) => !!d.tips.length,
    全部课时: () => true,
  };
  const list = all.filter(
    (entry) =>
      tests[f.type](entry.c, entry) &&
      [entry.c.title, entry.v.title, entry.c.chapter || ''].some((t) =>
        t.toLowerCase().includes(f.q.trim().toLowerCase()),
      ),
  );
  const page = Math.min(f.page, Math.ceil(list.length / 9) || 1);
  return (
    <>
      <div className="sg-row">
        <input
          aria-label="搜索资源"
          placeholder="搜索课程或课时名称"
          value={f.q}
          onChange={(e) => update({ q: e.target.value })}
        />
        {f.id && <b>{rows.find((v) => v.id === f.id)?.title}</b>}
        <button onClick={() => set(resourceDefault)}>重置范围</button>
      </div>
      <div className="sg-row">
        {Object.keys(tests).map((k) => (
          <button key={k} aria-pressed={f.type === k} onClick={() => update({ type: k })}>
            {k} {all.filter((x) => tests[k](x.c, x)).length}
          </button>
        ))}
      </div>
      <small>按课时计数，包含历史版本。链接需人工复核，未关联知识点不影响学习。</small>

      {!list.length && (
        <p>{f.type === '待处理' ? '当前范围内没有待处理的资源问题。' : '没有符合条件的课时'}</p>
      )}
      {list.slice((page - 1) * 9, page * 9).map(({ v, c, i, tips }) => (
        <article className="sg-box" key={v.id + c.id}>
          <small>
            {v.title} · {states[v.status]} · {v.teacher_name}
          </small>
          <h3>
            {c.chapter && c.chapter + ' / '}
            {c.title}
          </h3>
          <small>{c.materials?.join(' · ')}</small>
          {files(c).length > 0 && (
            <p className="sg-warn">{files(c).length} 份资料已撤回、换版或不可用</p>
          )}
          {c.state === 'broken' && <p className="sg-warn">链接待修复</p>}
          {c.state === 'verified' && <p>链接已复核</p>}
          {c.note && <p>复核记录 · {c.note}</p>}
          {!!tips.length && <small>建议 · {tips.join('、')}</small>}
          <div className="sg-row">
            <button onClick={() => act('预览', v, i)}>查看课时</button>
            {v.status !== 'archived' &&
              (v.mine ? (
                <>
                  {!!(c.links.length || c.state) && (
                    <button onClick={() => act('复核资源', v, i)}>复核资源</button>
                  )}
                  <button className="primary" onClick={() => act('修复课时', v, i)}>
                    处理问题
                  </button>
                </>
              ) : (
                <button onClick={() => act('接管课程', v)}>接管课程</button>
              ))}
          </div>
        </article>
      ))}
      <Pager n={list.length} page={page} set={(page) => update({ page })} />
    </>
  );
}
