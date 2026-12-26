import { useEffect, useState, type ReactNode } from 'react';
import { api } from '../api';
import { Draft } from './model';

export type Access = { subject: string; selectable: boolean; reusable: boolean; number: number };
const newCourseDefaults: Access = { subject: '', selectable: true, reusable: true, number: 1 };
type Row = Access & { id: string; revision: number; mine: boolean };

// The course detail endpoint doesn't include the library flags. Match by ID and revision.
async function loadAccess(d: Draft) {
  for (let page = 1; ; page++) {
    const query = new URLSearchParams({ q: d.title, status: 'draft', page: String(page) });
    const data = await api<{ items: Row[]; total: number }>('/school-courses?' + query);
    const row = data.items.find((r) => r.id === d.id);
    if (row) {
      if (!row.mine || row.revision !== d.revision)
        throw Error('课程已变更，请返回课程库重新打开。');
      return {
        number: row.number,
        subject: row.subject,
        selectable: !!row.selectable,
        reusable: !!row.reusable,
      };
    }
    if (!data.items.length || page * 30 >= data.total)
      throw Error('未找到可编辑的校级草稿，请返回课程库刷新。');
  }
}
export function SchoolDraft({
  draft,
  back,
  children,
}: {
  draft: Draft;
  back: () => void;
  children: (a: Access) => ReactNode;
}) {
  const [data, set] = useState<Access | undefined>(draft.id ? undefined : newCourseDefaults);
  const [error, fail] = useState('');
  useEffect(() => {
    let live = true;
    if (draft.id)
      loadAccess(draft)
        .then((r) => live && set(r))
        .catch((e) => live && fail(e.message));
    return () => {
      live = false;
    };
  }, [draft]);
  return data ? (
    children(data)
  ) : (
    <section className="card">
      <p role="status">{error || '正在读取课程开放范围…'}</p>
      <button onClick={back}>返回课程库</button>
    </section>
  );
}
export function SchoolCourseSettings({
  value,
  onChange,
  draft = true,
}: {
  draft?: boolean;
  value: Access;
  onChange: (v: Access) => void;
}) {
  return (
    <section className="te-smart">
      <strong>课程开放范围</strong>
      <small>发布后所有教师均可预览。关闭引用后，已复制的班级课程不受影响。</small>
      <label className="te-check">
        <input
          type="checkbox"
          checked={value.selectable}
          onChange={(e) => onChange({ ...value, selectable: e.target.checked })}
        />
        允许学生自主选课
      </label>
      <label className="te-check">
        <input
          type="checkbox"
          checked={value.reusable}
          onChange={(e) => onChange({ ...value, reusable: e.target.checked })}
        />
        允许教师引用到班级
      </label>
      <small>
        {value.selectable
          ? value.reusable
            ? '学生可选课，教师可引用。'
            : '仅向学生开放选课。'
          : value.reusable
            ? '仅供教师引用到班级。'
            : '暂不开放选课和引用，可在全校课程库调整。'}
      </small>
      {draft && value.number > 1 && (
        <p>发布第 {value.number} 版会停止旧版选课和引用，已选学生可继续学习旧版。</p>
      )}
    </section>
  );
}
