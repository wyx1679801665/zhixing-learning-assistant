import { api } from '../api';
export const phases = { practice: '练习', diagnostic: '初测', retest: '重测' };
export type Phase = keyof typeof phases;
export type Skill = {
  id: string;
  name: string;
  pending: boolean;
  local: boolean;
  cloud: boolean;
  latest: null | {
    correct_count: number;
    total_count: number;
    probability: number;
    phase: Phase;
  };
};
export type Goal = {
  id: string;
  title: string;
  assessment_id: string;
  auto_enabled: boolean;
  status: string;
  weekly_minutes: number;
  due_date: string;
  skill_ids: string[];
};
export type Guide = {
  course_id: string | null;
  lesson_id: string;
  project_mode: boolean;
  skills: Skill[];
  goals: Goal[];
  history: {
    id: string;
    phase: Phase;
    score: number | null;
    status: string;
    valid: boolean;
    created_at: string;
    skill_ids: string[];
  }[];
  suggestions: {
    lesson_id: string;
    title: string;
    chapter: string;
    action: 'study' | 'verify' | 'review';
    weak: string[];
    required: boolean;
  }[];
};
export type Question = {
  id: string;
  skill_id: string;
  prompt: string;
  options: string[];
  kind: 'choice' | 'fill';
  accepted_answers?: string[];
  answer?: number;
  explanation?: string;
};
export type Answers = Record<string, string | number>;
export type Paper = {
  id: string;
  course_id: string;
  phase: Phase;
  status: 'open' | 'submitted';
  questions: Question[];
  draft_answers: Answers;
  evaluation?: { score: number; correct_count: number; total_count: number };
};
export const papers = '/learning/assessments';
export async function suggestPath(goalId: string) {
  const base = '/goals/' + goalId;
  const state = await api<{
    paths: { status: string }[];
    runs: { status: string }[];
    diagnosed: boolean;
    auto?: { enabled: boolean };
  }>(base + '/learning-plans');
  if (state.runs.some((x) => ['queued', 'running'].includes(x.status)))
    return '已有规划正在生成，请在下方查看。';
  const active = state.paths.some((p) => p.status === 'active');
  if (active && state.auto?.enabled) return '已开启自动重规划，新证据由后台检查，不重复申请。';
  if (!active && !state.diagnosed) return '请补齐当前目标的诊断后再规划。';
  await api(base + (active ? '/replan-previews' : '/planning-runs') + '?engine=local', 'POST', {});
  return '已请求生成本地候选路径，请在学习规划中核对后再保存。';
}
