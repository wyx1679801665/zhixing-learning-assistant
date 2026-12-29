import { api } from '../api';
import { Draft, Course, Lesson, root } from './model';
import { inspect, FileInfo, supportFor } from './teacherTools';
import type { PublicLink } from './PublicLinks';

export const base = '/school-courses';
export type Check = {
  chapter?:string; materials?:string[]; has_extensions?:boolean; missing_duration?:boolean;
  has_video?: boolean; pending_video?: boolean;
  id: string;
  title: string;
  issues: string[];
  links: string[];
  state: string | null;
  note: string;
};
export type Version = {
  description?: string; course_id?: string;
  id: string;
  title: string;
  number: number;
  series: string;
  revision: number;
  mine: boolean;
  teacher_name: string;
  updated_at: string;
  subject: string;
  status: 'draft' | 'published' | 'archived';
  selectable: number;
  reusable: number;
  enrolled_count: number;
  checks: Check[];
};
export type RequestRow = {
  id: string;
  title: string;
  created: string;
  author: string;
  class_name: string;
  note: string;
  comment: string;
  revision: number;
  state: 'pending' | 'approve' | 'return' | 'withdraw';
  result?: string;
};
export const labels = {
  pending: '待审核',
  approve: '已通过',
  return: '已退回',
  withdraw: '已撤回',
};
export const states = { published: '已发布', draft: '草稿', archived: '已归档' };
export const files = (c: Check) =>
  c.issues.filter((x) => x !== '未关联知识点' && x !== '链接待修复');
export const broken = (c: Check) => c.state === 'broken' || files(c).length > 0;
export const flagged = (v: Version) => v.checks.some(broken);
export const dateText = (s: string) =>
  s
    ? new Date(s).toLocaleString('zh-CN', {
        year: 'numeric',
        month: '2-digit',
        day: '2-digit',
        hour: '2-digit',
        minute: '2-digit',
      })
    : '';
export const lessons = (d: Draft) =>
  d.chapters.flatMap((ch, ci) =>
    ch.lessons.map((lesson, li) => ({ lesson, ci, li, chapter: ch.title })),
  );
export function overview(d: Draft) {
  const rows = lessons(d);
  return [
    d.chapters.length + ' 章',
    rows.length + ' 课时',
    rows.filter(({lesson:l}) => l.companion?.video || l.videos?.length).length + ' 节有视频入口',
    rows.reduce(
      (n, { lesson: l }) =>
        n + l.resources.filter((r) => !l.videos?.some((v) => v.version_id === r.version_id)).length,
      0,
    ) + ' 份资料',
  ].join(' · ');
}
export async function library(live: () => boolean) {
  const all: Version[] = [];
  for (let page = 1; live(); page++) {
    const data = await api<{ items: Version[]; total: number }>(base + '?page=' + page);
    all.push(...data.items);
    if (all.length >= data.total || !data.items.length) {
      if (all.length !== data.total || new Set(all.map((v) => v.id)).size !== data.total)
        throw Error('课程列表已变化，请刷新后重试');
      break;
    }
  }
  return all;
}
export function group(rows: Version[]) {
  const map = new Map<string, Version[]>();
  for (const v of rows) {
    const list = map.get(v.series) || [];
    list.push(v);
    map.set(v.series, list);
  }
  for (const versions of map.values()) versions.sort((a, b) => b.number - a.number);
  return map;
}
export const primary = (list: Version[]) =>
  list.find((x) => x.status === 'published') || list.find((x) => x.status === 'draft') || list[0];
export type Snapshot = { snapshot: Draft; changes?: string[]; previous?: number };
export type Checked = Snapshot & { practice?: Record<string, number>; blocking: string[]; tips: string[] };
export async function inspectSnapshot(data: Snapshot): Promise<Checked> {
  const d = data.snapshot;
  const rows = lessons(d);
  const ids = Array.from(
    new Set(rows.flatMap(({ lesson }) => lesson.resources.map((r) => r.resource_id))),
  );
  const byId = new Map<string, FileInfo>();
  for (let i = 0; i < ids.length; i += 5)
    await Promise.all(
      ids.slice(i, i + 5).map(async (id) => {
        try {
          byId.set(id, await api('/resources/' + id));
        } catch {
          /* recheck required before approval */
        }
      }),
    );
  const catalog = await api<Record<string, PublicLink>>(root + '/public/catalog').catch(
    () => ({}) as Record<string, PublicLink>,
  );
  const support =
    d.course_id && rows.some(({ lesson }) => lesson.skill_ids.length)
      ? await supportFor(d.course_id).catch(() => null)
      : null;
  const tips: string[] = [],
    blocking: string[] = [];
  if (!d.description.trim()) tips.push('建议填写课程简介');
  for (const { lesson: l } of rows) {
    l.public_links = (l.extensions || []).map((key) => catalog[key]).filter(Boolean);
    l.resources = l.resources.map((r) => {
      const file = byId.get(r.resource_id);
      const why = !file
        ? '无法读取资料'
        : file.status !== 'published'
          ? '资料未发布或已撤回'
          : file.current_version !== r.version_id
            ? '资料已换版'
            : file.scope !== 'school'
              ? '非全校资料'
              : file.kind === 'text' && file.parse_status !== 'ready'
                ? '讲义解析未完成'
                : '';
      if (why) blocking.push(l.title + ' · ' + (file?.title || '附件') + ' · ' + why);
      return {
        ...r,
        title: file?.title || '资料不可用',
        kind: file?.kind || '',
        mime: file?.mime || '',
        unavailable: !!why,
      };
    });
    if (l.videos?.some((v) => !v.duration_seconds)) tips.push(l.title + ' · 视频时长待补充');
    if (!l.extensions?.length) tips.push(l.title + ' · 可补充拓展阅读');
    if (support?.known && support.skills.some((s) => l.skill_ids.includes(s.id) && !s.practice))
      tips.push(l.title + ' · 部分知识点缺少练习题');
    if (
      l.videos?.some((v) =>
        v.source_type === 'local'
          ? !l.resources.some((r) => r.version_id === v.version_id)
          : !safe(v.source_url),
      )
    )
      blocking.push(l.title + ' · 请核对视频来源');
  }
  for (const issue of inspect(d, [])) {
    const title = d.chapters[issue.chapter]?.lessons[issue.lesson]?.title;
    if (issue.text.includes('有资料失效')) continue;
    (issue.tip ? tips : blocking).push((title ? title + ' · ' : '') + issue.text);
  }
  const practice = support?.known ? Object.fromEntries(support.skills.map(s=>[s.id,s.practice || 0])) : undefined;
  return { ...data, blocking, tips, practice };
}
export function safe(url: string) {
  try {
    const u = new URL(url);
    return u.protocol === 'https:' && !u.username && !u.password ? u.href : '';
  } catch {
    return '';
  }
}
export async function locate(d: Course, source?: { title: string; index: number; id: string }) {
  if (!source) return;
  const rows = lessons(d);
  const exact = rows.find((x) => x.lesson.id === source.id);
  const matches = rows.filter((x) => x.lesson.title === source.title);
  const hit = exact || (matches.length === 1 ? matches[0] : undefined);
  if (hit) return { ci: hit.ci, li: hit.li };
  return {
    ci: 0,
    li: 0,
    message: '新版目录已变动或有同名课时，请在目录确认「' + source.title + '」的位置。',
  };
}
