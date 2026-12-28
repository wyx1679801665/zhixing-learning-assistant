export const root = '/course-offerings';
export const modes = {
  class_required: '班级必修',
  class_optional: '班级选修',
  school_optional: '校级自选',
};
export const states = { draft: '草稿', published: '已发布', archived: '已归档' };
export type Named = { id: string; name: string; status?: string };
export type Asset = {
  resource_id: string;
  version_id: string;
  title: string;
  kind: string;
  mime?: string;
  unavailable?: boolean;
};
export type Progress = { revision: number; completed: boolean; position_seconds: number };
export type Lesson = {
  videos?: import('./VideoDesk').Video[];
  extensions?: string[];
  public_links?: import('./PublicLinks').PublicLink[];
  id?: string;
  title: string;
  resources: Asset[];
  required: boolean;
  skill_ids: string[];
  companion?: import('./Companion').Notes;
  progress?: Progress;
};
export type Chapter = { id?: string; title: string; lessons: Lesson[] };
export type Draft = {
  id?: string;
  revision?: number;
  title: string;
  description: string;
  prerequisites: string;
  class_id: string | null;
  course_id: string | null;
  mode: keyof typeof modes;
  chapters: Chapter[];
};
export type Course = Draft & {
  id: string;
  revision: number;
  status: keyof typeof states;
  class_name: string | null;
  teacher_name: string;
  enrolled: boolean;
  required_count: number;
  completed_required_count: number;
  video_count: number;
  video_seconds: number;
  timed_count: number;
  external_count: number;
  lesson_count: number;
  last_lesson_id?: string;
  last_title?: string;
  last_seconds?: number;
};
export function duration(n = 0) {
  const t = Math.floor(n);
  return Math.floor(t / 60) + ':' + String(t % 60).padStart(2, '0');
}
export function copyDraft(c: Course): Draft {
  return {
    title: c.title + '（副本）',
    course_id: c.course_id,
    description: c.description,
    prerequisites: c.prerequisites,
    mode: c.mode,
    class_id: c.class_id,
    chapters: c.chapters.map((ch) => ({
      title: ch.title,
      lessons: ch.lessons.map(({ id, progress, ...l }) => l),
    })),
  };
}
