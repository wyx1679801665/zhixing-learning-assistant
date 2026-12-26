import { api } from '../api';
export type Stats = {
  report_version?: number;
  legacyRows?: Student[];
  school?: { number: number; subject: string; selectable: number; reusable: number };
  videos: {
    source_type: string;
    duration_seconds: number;
    lesson: string;
    title: string;
    started: number;
    completed: number;
    manual: number;
    seconds: number;
  }[];
  learner_count: number;
  completed_count: number;
  not_started_count: number;
  required_count: number;
  total: number;
  lessons: {
    id: string;
    chapter: string;
    title: string;
    completed_count: number;
    required: boolean;
  }[];
  students: {
    id: string;
    name: string;
    username: string;
    started: boolean;
    completed_required_count: number;
  }[];
};
export type Student = Stats['students'][number];
export type SchoolCounts = {
  enrolled: number;
  started: number;
  completed: number;
  adoptions: number;
  rate: number | null;
  manual: number;
  coverage: number;
  visits: number;
  self_reports: number;
};
export const percent = (a: number, n: number) =>
  n ? Number(((a / n) * 100).toFixed(1)) + '%' : '—';
export const statuses = { done: '已完成', learning: '学习中', idle: '未开始', pending: '未完成' };
export const stateOf = (s: Student, n: number) =>
  s.completed_required_count === n ? 'done' : s.started ? 'learning' : 'idle';
export function elapsed(seconds: number) {
  const n = Math.round(seconds);
  return (
    [Math.floor(n / 3600), Math.floor(n / 60) % 60, n % 60]
      .map((v, i) => (v ? v + [' 小时 ', ' 分 ', ' 秒'][i] : ''))
      .join('') || '0 秒'
  );
}
export function download(name: string, data: Blob) {
  const a = document.createElement('a');
  a.href = URL.createObjectURL(data);
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 3000);
}
export function csv(name: string, rows: (string | number)[][]) {
  const quote = (v: string | number) => {
    let s = String(v);
    if (/^[\s]*[=+@-]/.test(s)) s = "'" + s;
    return '"' + s.replace(/"/g, '""') + '"';
  };
  download(
    name + '.csv',
    new Blob(['\uFEFF', rows.map((row) => row.map(quote).join(',')).join('\r\n')], {
      type: 'text/csv;charset=utf-8',
    }),
  );
}
export async function collect<T extends { id: string }>(url: string, key: 'students' | 'items') {
  const result: T[] = [];
  let total = 0;
  for (let page = 1; page === 1 || result.length < total; page++) {
    const data = await api(url + '&page=' + page);
    if (page > 1 && total !== data.total) throw Error('数据已更新，请重新导出');
    total = data.total;
    result.push(...data[key]);
    if (!data[key].length && result.length < total) throw Error('数据已更新，请重新导出');
  }
  if (new Set(result.map((r) => r.id)).size !== total) throw Error('数据已更新，请重新导出');
  return result;
}
export function period(start: string, end: string) {
  return new URLSearchParams({ ...(start && { start }), ...(end && { end }) }).toString();
}
