import { api } from '../api';
import { Draft, Lesson, Named, Asset, root } from './model';

export type Issue = { chapter: number; lesson: number; text: string; tip?: boolean };
export type Skill = Named & { practice?: number; diagnostic?: number; materials?: boolean };
export type Support = { skills: Skill[]; project?: boolean; cloud?: string; known: boolean };
export type FileInfo = Asset & {
  id: string;
  current_version: string;
  status: string;
  scope: string;
  class_id: string;
  parse_status: string;
  filename: string;
};
export const emptyLesson = (): Lesson => ({
  title: '新课时',
  required: true,
  skill_ids: [],
  resources: [],
  videos: [],
  extensions: [],
});
export function duplicate(l: Lesson) {
  const copy = structuredClone(l);
  delete copy.id;
  delete copy.progress;
  copy.title = l.title.slice(0, 144) + '（副本）';
  copy.videos?.forEach((v) => {
    delete v.id;
    delete v.progress;
  });
  return copy;
}
export const isCaption = (r: Asset) => r.mime === 'text/vtt' || /\.vtt$/i.test(r.title);
export const mainMaterial = (r: Asset) => !isCaption(r) && ['text', 'video'].includes(r.kind);
export const download = (r: Asset) =>
  '/api/v1/resources/' +
  encodeURIComponent(r.resource_id) +
  '/versions/' +
  encodeURIComponent(r.version_id) +
  '/download';
export function problem(l: Lesson) {
  if (!l.title.trim()) return '请填写课时名称';
  if (l.resources.some((r) => r.unavailable)) return '有资料失效，请替换或移除';
  if (l.resources.length && !mainMaterial(l.resources[0]))
    return '首份资料须为视频或讲义，请调整顺序';
  if (!l.resources.length && !l.videos?.length) return '请添加视频或讲义';
  if (l.resources.length > 20 || (l.videos?.length || 0) > 20) return '资料和视频各最多 20 项';
  if (l.skill_ids.length > 50) return '最多关联 50 个知识点';
  return '';
}
export function inspect(d: Draft, classes: Named[]) {
  const items: Issue[] = [];
  const add = (text: string, chapter = -1, lesson = -1, tip = false) =>
    items.push({ text, chapter, lesson, tip });
  if (!d.title.trim()) add('请填写课程名称');
  if (d.mode !== 'school_optional' && !classes.some((c) => c.id === d.class_id))
    add('请选择有效的授课班级');
  if (!d.chapters.length) add('请添加章节', 0);
  if (!d.chapters.some((c) => c.lessons.some((l) => l.required))) add('请至少设置一节必学课', 0, 0);
  d.chapters.forEach((c, i) => {
    if (!c.title.trim()) add('请填写章节名称', i);
    if (!c.lessons.length) add('请添加课时', i);
    c.lessons.forEach((l, j) => {
      const error = problem(l);
      if (error) add(error, i, j);
      if (!l.skill_ids.length) add('尚未关联知识点，可选', i, j, true);
    });
  });
  return items;
}
export async function checkFiles(d: Draft) {
  const cache = new Map<string, Promise<FileInfo | null>>();
  const items: Issue[] = [];
  for (const c of d.chapters)
    for (const l of c.lessons)
      for (const r of l.resources)
        if (!cache.has(r.resource_id)) cache.set(r.resource_id, Promise.resolve(null));
  const ids = [...cache.keys()];
  for (let i = 0; i < ids.length; i += 5) {
    await Promise.all(
      ids.slice(i, i + 5).map(async (id) => {
        const req = api<FileInfo>('/resources/' + id).catch(() => null);
        cache.set(id, req);
        await req;
      }),
    );
  }
  for (const [chapter, c] of d.chapters.entries())
    for (const [lesson, l] of c.lessons.entries())
      for (const [n, r] of l.resources.entries()) {
        const file = await cache.get(r.resource_id);
        if (
          !file ||
          file.status !== 'published' ||
          file.current_version !== r.version_id ||
          !(
            file.scope === 'school' ||
            (d.mode !== 'school_optional' && file.scope === 'class' && file.class_id === d.class_id)
          ) ||
          (!n && file.kind === 'text' && file.parse_status !== 'ready')
        )
          items.push({
            chapter,
            lesson,
            text: r.title + ' 无法确认可用，请检查版本、访问权限或解析状态',
          });
      }
  return items;
}
export async function supportFor(cid: string): Promise<Support> {
  const skills = await api<Named[]>(root + '/catalog?course_id=' + encodeURIComponent(cid));
  const path = '/learning/courses/' + encodeURIComponent(cid);
  try {
    const [detail, bank, health] = await Promise.all([
      api<{ skills: { id: string; materials: (FileInfo & { index_status: string })[] }[] }>(path),
      api<{ assessment_mode: string; questions: { skill_id: string; phase: string }[] }>(
        path + '/question-bank',
      ),
      api('/health').catch(() => null),
    ]);
    const project = bank.assessment_mode === 'project_rubric';
    return {
      known: true,
      project,
      cloud: health?.checks?.model,
      skills: skills.map((s) => {
        const qs = bank.questions.filter((q) => q.skill_id === s.id);
        return {
          ...s,
          practice: qs.filter((q) => q.phase === 'practice').length,
          diagnostic: project ? 0 : qs.filter((q) => q.phase === 'diagnostic').length,
          materials:
            detail.skills
              .find((k) => k.id === s.id)
              ?.materials?.some(
                (m) =>
                  m.scope === 'school' &&
                  m.status === 'published' &&
                  m.parse_status === 'ready' &&
                  m.index_status === 'indexed',
              ) || false,
        };
      }),
    };
  } catch {
    return { skills, known: false };
  }
}
export function parseClock(input: string) {
  if (!input.trim()) return 0;
  if (!/^\d+(?::[0-5]\d){0,2}$/.test(input)) throw Error('请填写秒数、分:秒或时:分:秒，例如 15:30');
  const value = input.split(':').reduce((n, x) => 60 * n + Number(x), 0);
  if (value > 604800) throw Error('时长不能超过 7 天');
  return value;
}
export function identify(value: string) {
  try {
    const url = new URL(value);
    if (
      /^(www\.|m\.)?bilibili\.com$/i.test(url.hostname) &&
      /^\/video\/BV[\w]+\/?$/.test(url.pathname)
    )
      return 'bilibili';
    if (/\.(mp4|mov|webm)$/i.test(url.pathname)) return 'direct';
  } catch {}
  return 'external';
}
