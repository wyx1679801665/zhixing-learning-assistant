// A running desktop server can outlive a frontend deployment. Use only APIs
// already authorized for the signed-in user until the server is restarted.
import { api, ApiError } from '../api';
import { Stats, Student, stateOf, collect, period } from './reportTools';
import type { Row, Result } from './SchoolStatistics';

function missing(e: unknown) {
  return e instanceof ApiError && e.status === 404;
}
export async function readReport(
  url: string,
  id: string,
  page: number,
  school: boolean,
): Promise<Stats> {
  let r: Stats;
  try {
    r = await api(url + '&page=' + page);
  } catch (e) {
    if (!school || !missing(e)) throw e;
    return api('/course-offerings/' + id + '/report');
  }
  if (school || r.report_version) return r;
  const f = new URLSearchParams(url.split('?')[1]);
  const term = f.get('q')?.trim().toLowerCase(),
    status = f.get('state'),
    order = f.get('sort');
  const all = (
    r.total <= 20 && page === 1 ? r.students : await collect<Student>(url, 'students')
  ).filter((s) => {
    const v = stateOf(s, r.required_count);
    return (
      (!term || s.name.toLowerCase().includes(term) || s.username.toLowerCase().includes(term)) &&
      (!status || status === v || (status === 'pending' && v !== 'done'))
    );
  });
  if (order)
    all.sort(
      (a, b) =>
        (a.completed_required_count - b.completed_required_count) * (order === 'asc' ? 1 : -1),
    );
  return {
    ...r,
    students: all.slice(20 * (page - 1), 20 * page),
    total: all.length,
    legacyRows: all,
  };
}
export async function studentDetail(id: string, s: Student, stats: Stats) {
  const path = '/course-offerings/' + id + '/report?';
  if (stats.report_version) return api(path + 'student_id=' + encodeURIComponent(s.id));
  const completed: string[] = [];
  for (const l of stats.lessons) {
    if (l.completed_count === 0) continue;
    if (
      l.completed_count === stats.learner_count ||
      !(await collect<Student>(path + 'lesson_id=' + encodeURIComponent(l.id), 'students')).some(
        (x) => x.id === s.id,
      )
    )
      completed.push(l.id);
  }
  return { student: s, completed };
}
export async function overview(url: string, page: number, live: () => boolean): Promise<Result> {
  try {
    return await api(url + '&page=' + page);
  } catch (e) {
    if (!missing(e)) throw e;
  }
  const f = new URLSearchParams(url.split('?')[1]);
  const sort = f.get('sort') as 'enrolled' | 'adoptions' | 'started' | 'rate';
  const asc = f.get('direction') === 'asc';
  const dates = period(f.get('start') || '', f.get('end') || '');
  const q = new URLSearchParams({
    q: f.get('q') || '',
    subject: f.get('subject') || '',
    status: f.get('status') || 'published',
  });
  const items: Row[] = [];
  for (let i = 1; live(); i++) {
    const group = await api('/school-courses?' + q + '&page=' + i);
    for (let j = 0; j < group.items.length && live(); j += 4) {
      items.push(
        ...(await Promise.all(
          group.items.slice(j, j + 4).map(async (x: Row) => {
            const values = await api('/school-courses/' + x.id + '/statistics?' + dates);
            return { ...x, ...values, rate: values.enrolled ? values.rate : null };
          }),
        )),
      );
    }
    if (i * 30 >= group.total) break;
  }
  items.sort((a, b) =>
    a[sort] === null
      ? b[sort] === null
        ? 0
        : 1
      : b[sort] === null
        ? -1
        : (Number(a[sort]) - Number(b[sort])) * (asc ? 1 : -1),
  );
  const totals = { enrolled: 0, adoptions: 0, completed: 0 };
  for (const x of items) {
    totals.enrolled += x.enrolled;
    totals.completed += x.completed;
    totals.adoptions += x.adoptions;
  }
  return {
    items: items.slice((page - 1) * 20, page * 20),
    total: items.length,
    totals,
    legacyRows: items,
  };
}
