import { VideoDesk, Video } from './VideoDesk';
import { PublicLinks } from './PublicLinks';
import { useEffect, useRef, useState } from 'react';
import { StudyGuide } from './StudyGuide';
import { api } from '../api';
import { Course, Lesson, Progress, root, duration } from './model';

export function Player({ course, student }: { course: Course; student: boolean }) {
  const lessons = course.chapters.flatMap((c) => c.lessons);
  const canStudy = student && course.enrolled;
  const [index, setIndex] = useState(
    Math.max(
      0,
      lessons.findIndex((x) => x.id === course.last_lesson_id),
    ),
  );
  const [records, setRecords] = useState<Record<string, Progress>>(
    Object.fromEntries(lessons.filter((l) => l.progress).map((l) => [l.id, l.progress])),
  );
  const latest = useRef(records),
    queue = useRef(Promise.resolve(true));
  const [retry, refresh] = useState(0);
  const [text, read] = useState(''),
    [error, fail] = useState(''),
    [status, msg] = useState(''),
    [busy, wait] = useState(false);
  const quizDirty = useRef(false);

  const lesson = lessons[index];
  const [point, context] = useState('');
  const [states, patch] = useState<Record<string, Video['progress']>>({});
  const videos = (lesson?.videos || []).map((v) => ({ ...v, progress: states[v.id!] || v.progress }));
  const primary =
    lesson?.resources.find(
      (r) => r.kind === 'text' && r.mime !== 'text/vtt' && !r.title.endsWith('.vtt') && !r.unavailable,
    ) || lesson?.resources[0];
  const usable = (l: Lesson) =>
    !!l?.resources.some((r) => !r.unavailable) || !!l?.videos?.some((v) => v.source_type !== 'local');
  const agenda = lessons
    .flatMap((l) =>
      (l.videos || []).map((v) => ({ ...v, progress: states[v.id!] || v.progress, lid: l.id! })),
    )
    .filter((v) => v.progress?.planned_date)
    .sort((a, b) => a.progress!.planned_date!.localeCompare(b.progress!.planned_date!));

  const url = (l: Lesson) => root + '/' + course.id + '/lessons/' + l.id;
  const asset = (v: string) => url(lesson) + '/assets/' + v;
  const done = lessons.filter((l) => l.required && records[l.id!]?.completed).length;
  const total = lessons.filter((l) => l.required).length;

  // Serialize pause, timer and manual writes so each uses the last acknowledged revision.
  function save(l: Lesson, seconds?: number, completed = false, opened = false) {
    if (!canStudy || !usable(l)) return Promise.resolve(true);
    const id = l.id!;
    queue.current = queue.current.then(async () => {
      const old = latest.current[id];
      if (!opened && old && !completed && (seconds === undefined || old.position_seconds === seconds))
        return true;
      try {
        const next = await api<Progress>(url(l) + '/progress', 'PUT', {
          revision: old?.revision || 0,
          position_seconds: seconds,
          completed,
        });
        latest.current = { ...latest.current, [id]: next };
        setRecords(latest.current);
        msg('进度已同步');
        fail('');
        return true;
      } catch (e) {
        fail((e as Error).message);
        msg('进度未同步');
        return false;
      }
    });
    return queue.current;
  }
  useEffect(() => {
    if (!lesson?.videos?.length) context('');
    read('');
    fail('');
    msg('');
    if (!primary || primary.unavailable) {
      if (usable(lesson)) void save(lesson, undefined, false, true);
      return;
    }
    let live = true;
    if (primary.kind === 'text') {
      api(asset(primary.version_id) + '?read=true')
        .then((r) => {
          if (live) {
            read(r.body || '暂无正文，请下载原文件查看');
            void save(lesson, undefined, false, true);
          }
        })
        .catch((e) => {
          if (live) fail(e.message);
        });
    }
    return () => {
      live = false;
    };
  }, [index, retry]);
  async function move(to: number, complete = false) {
    if (
      to !== index &&
      to < lessons.length &&
      quizDirty.current &&
      !confirm('当前测验答案未暂存，确定切换课时？')
    )
      return;
    wait(true);
    const ok = await save(lesson, undefined, complete);
    if (ok) {
      if (to < lessons.length && to !== index) {
        quizDirty.current = false;
        setIndex(to);
      } else if (to >= lessons.length) msg('已到最后一节');
    }
    wait(false);
  }
  if (!lesson) return <p>尚未编排课时</p>;
  return (
    <div className="oc-split">
      <section className="card oc-outline">
        <h3>章节目录</h3>
        {canStudy && (
          <>
            <progress max={total} value={done} />
            <p>
              {done === total ? '全部必学课时已完成' : '必学进度'} · {done}/{total}
            </p>
          </>
        )}
        {course.chapters.map((ch, i) => (
          <div key={ch.id}>
            <h4>
              {i + 1}. {ch.title}
            </h4>
            {ch.lessons.map((l, j) => (
              <button
                key={l.id}
                className="oc-line"
                aria-pressed={l === lesson}
                disabled={busy || (student && !course.enrolled)}
                onClick={() => move(lessons.indexOf(l))}
              >
                {records[l.id!]?.completed ? '✓ ' : ''}
                {i + 1}.{j + 1} {l.title}
                {!!l.videos?.length && (
                  <small>
                    {' '}
                    · ▶ {l.videos.length}{' '}
                    {l.videos.every((v) => v.duration_seconds)
                      ? duration(l.videos.reduce((a, v) => a + v.duration_seconds, 0))
                      : ''}
                  </small>
                )}
                {!l.required && ' · 选学'}
              </button>
            ))}
          </div>
        ))}
      </section>
      <section className="card">
        <h2>{lesson.title}</h2>
        {student && !canStudy ? (
          <p>加入学习后可观看视频和阅读讲义。</p>
        ) : (
          <>
            {error && (
              <p className="error" role="alert">
                {error}{' '}
                {status === '进度未同步' ? (
                  <button onClick={() => save(lesson, undefined, false, true)}>重试同步</button>
                ) : (
                  <button onClick={() => refresh(retry + 1)}>重新加载</button>
                )}
              </p>
            )}
            {videos.length > 0 && (
              <VideoDesk
                key={'video-' + lesson.id}
                videos={videos}
                path={url(lesson)}
                student={canStudy}
                change={(v, p) => patch((prev) => ({ ...prev, [v.id!]: p }))}
                context={context}
                opened={() => void save(lesson, undefined, false, true)}
              />
            )}
            {videos.length > 0 && (!primary || primary.kind === 'video') ? null : !primary ||
              primary.unavailable ? (
              <p role="alert">主资料不可用，请联系教师。</p>
            ) : (
              <div className="oc-reading">{text || '正在加载讲义…'}</div>
            )}
            <div className="oc-row oc-controls">
              <button disabled={busy || !index} onClick={() => move(index - 1)}>
                上一节
              </button>
              {canStudy && (
                <button
                  className="primary"
                  disabled={busy || !usable(lesson)}
                  onClick={() => move(index + 1, true)}
                >
                  {records[lesson.id!]?.completed
                    ? '已学 ✓'
                    : index === lessons.length - 1
                      ? '标记已学'
                      : '标记已学并继续'}
                </button>
              )}
              <button disabled={busy || index === lessons.length - 1} onClick={() => move(index + 1)}>
                下一节
              </button>
              <small role="status">{status}</small>
            </div>
            <PublicLinks
              key={lesson.id}
              links={lesson.public_links || []}
              path={url(lesson)}
              student={canStudy}
            />
            {!!lesson.resources.length && <h3>课时资料</h3>}
            {lesson.resources.map((r, i) => (
              <p key={r.version_id}>
                {i ? '配套资料' : '主资料'} ·{' '}
                {r.unavailable ? (
                  r.title
                ) : (
                  <a target="_blank" rel="noreferrer" href={'/api/v1' + asset(r.version_id)}>
                    {r.title} ↗
                  </a>
                )}
              </p>
            ))}
          </>
        )}
      </section>
      {canStudy && lesson.id && (
        <StudyGuide
          key={lesson.id}
          oid={course.id}
          lid={lesson.id}
          videoPoint={point}
          agenda={agenda}
          title={lesson.title}
          completed={Object.values(records).filter((p) => p.completed).length}
          markDirty={(dirty) => {
            quizDirty.current = dirty;
          }}
          onMove={(id) => {
            const to = lessons.findIndex((l) => l.id === id);
            if (to >= 0) void move(to);
          }}
        />
      )}
    </div>
  );
}
