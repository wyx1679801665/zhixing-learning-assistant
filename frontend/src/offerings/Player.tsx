import './student-study.css';
import {Companion} from './Companion';
import { RelatedMooc, matchedCourses } from '../VideoStudy';
import { VideoDesk, Video } from './VideoDesk';
import { PublicLinks } from './PublicLinks';
import { useEffect, useRef, useState } from 'react';
import { StudyGuide } from './StudyGuide';
import { api } from '../api';
import { Course, Lesson, Progress, root, duration } from './model';

export function Player({
  course,
  student,
  onDirty,
  previewIndex,
}: {
  course: Course;
  student: boolean;
  previewIndex?: number;
  onDirty?: (dirty: boolean) => void;
}) {
  const lessons = course.chapters.flatMap((c) => c.lessons);
  const preview = previewIndex !== undefined;
  const canStudy = student && course.enrolled;
  const [index, setIndex] = useState(
    previewIndex ??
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

  const [dateSlot, dateRef] = useState<HTMLDivElement | null>(null);
  const [timeSlot, timeRef] = useState<HTMLDivElement | null>(null);
  const [directory, toggle] = useState(false);
  const stage = useRef<HTMLElement>(null);
  const lesson = lessons[index];
  const [point, context] = useState('');
  const [states, patch] = useState<Record<string, Video['progress']>>({});
  const videos = (lesson?.videos || []).map((v) => ({
    ...v,
    progress: states[v.id!] || v.progress,
  }));
  const primary =
    lesson?.resources.find(
      (r) =>
        r.kind === 'text' && r.mime !== 'text/vtt' && !r.title.endsWith('.vtt') && !r.unavailable,
    ) || lesson?.resources[0];
  const usable = (l: Lesson) =>
    !!l?.resources.some((r) => !r.unavailable) ||
    !!l?.videos?.some((v) => v.source_type !== 'local');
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
      if (
        !opened &&
        old &&
        !completed &&
        (seconds === undefined || old.position_seconds === seconds)
      )
        return true;
      try {
        const next = await api<Progress>(url(l) + '/progress', 'PUT', {
          revision: old?.revision || 0,
          position_seconds: seconds,
          completed,
        });
        latest.current = { ...latest.current, [id]: next };
        setRecords(latest.current);
        msg('✓ 已保存');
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
        onDirty?.(false);
        toggle(false);
        setIndex(to);
        if (canStudy)
          requestAnimationFrame(() => stage.current?.scrollIntoView({ block: 'start' }));
      } else if (to >= lessons.length) msg('✓ 本节已完成');
    }
    wait(false);
  }
  if (!lesson) return <p>尚未编排课时</p>;
  const intro = course.description?.replace(/^【公开课试验 v1】/, '').trim();
  const minutes = Math.ceil(course.video_seconds / 60);
  const reading = primary?.kind === 'text' && !primary.unavailable && (
    <div className="oc-reading">{text || (error ? '讲义暂不可用' : '正在加载讲义…')}</div>
  );
  const materials = (
    <>
      {(canStudy || preview) && !!videos.length && reading && (
        <details className="study-notes">
          <summary>阅读本节讲义</summary>
          {reading}
        </details>
      )}
      {lesson.resources
        .filter((r) => r.kind !== 'video' && !r.title.endsWith('.vtt'))
        .map((r) => (
          <div className="study-file" key={r.version_id}>
            <span>{r.title.replace(/工程补充正文$/, '补充讲义')}</span>
            {r.unavailable ? (
              <small>暂不可用</small>
            ) : (
              <a target="_blank" rel="noreferrer" href={'/api/v1' + asset(r.version_id)}>
                {r.kind === 'text' ? '查看原文' : '打开资料'} ↗
              </a>
            )}
          </div>
        ))}
      {!lesson.resources.some((r) => r.kind !== 'video' && !r.title.endsWith('.vtt')) &&
        !lesson.public_links?.length && !matchedCourses(course.course_id || '').length && <p>本节暂无配套资料。</p>}
      <RelatedMooc key={lesson.id} courseId={course.course_id} existing={lesson.public_links} />
      <PublicLinks
        key={lesson.id}
        links={lesson.public_links || []}
        path={url(lesson)}
        student={canStudy}
      />
    </>
  );
  return (
    <div className={canStudy || preview ? 'oc-split study-space' : 'oc-split'}>
      {(canStudy || preview) && (
        <header className="card study-head">
          <div>
            <h2>{course.title}</h2>
            <small>
              {course.class_name || '全校选修'} · {lessons.length} 课时
              {minutes > 0 &&
                ' · 视频' +
                  (course.timed_count < course.video_count ? '已知时长 ' : '约 ') +
                  (minutes >= 60 ? Math.floor(minutes / 60) + ' 小时 ' : '') +
                  (minutes % 60 ? (minutes % 60) + ' 分钟' : '')}
            </small>
          </div>
          <div className="study-meter">
            <span>
              {done === total ? '全部必学课时已完成' : '必学进度'} · {done}/{total}
            </span>
            <progress aria-label="课程必学进度" value={done} max={total || 1} />
          </div>
          {intro && (
            <details>
              <summary>课程介绍</summary>
              <p>{intro}</p>
            </details>
          )}
          {course.prerequisites && course.prerequisites !== '无特殊要求' && (
            <small className="study-alert">先修要求 · {course.prerequisites}</small>
          )}
          {intro?.includes('待审核') && (
            <small className="study-alert">本课程含待审核资料，请仅用于试学。</small>
          )}
        </header>
      )}
      <section className="card oc-outline">
        {canStudy || preview ? (
          <>
            <h3>课程目录</h3>
            <button
              className="study-toggle"
              aria-expanded={directory}
              onClick={() => toggle(!directory)}
            >
              课程目录 · 第 {index + 1} 课 {directory ? '▴' : '▾'}
            </button>
          </>
        ) : (
          <h3>章节目录</h3>
        )}
        <div className={directory ? 'study-list expanded' : 'study-list'}>
          {course.chapters.map((ch, i) => (
            <div key={ch.id}>
              <h4>{ch.title}</h4>
              {ch.lessons.map((l, j) => (
                <button
                  key={l.id}
                  className="oc-line"
                  aria-pressed={l === lesson}
                  disabled={busy || (student && !course.enrolled)}
                  onClick={() => move(lessons.indexOf(l))}
                >
                  {records[l.id!]?.completed ? '✓ ' : canStudy && l === lesson ? '▶ ' : ''}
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
        </div>
      </section>
      <section className="card study-stage" ref={stage}>
        <h2>
          {canStudy && <small>第 {index + 1} 课</small>} {lesson.title}
        </h2>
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
            {lesson.companion && <Companion key={lesson.id} item={lesson.companion} oid={course.id} lid={lesson.id} feedback={canStudy || !!course.class_id}/>}
            {videos.length > 0 && (
              <VideoDesk
                key={'video-' + lesson.id}
                videos={videos}
                path={url(lesson)}
                student={canStudy}
                change={(v, p) => patch((prev) => ({ ...prev, [v.id!]: p }))}
                context={context}
                slots={{ dateSlot, timeSlot }}
                opened={() => void save(lesson, undefined, false, true)}
              />
            )}
            {((!canStudy && !preview) || !videos.length) && (lesson.companion ? <details><summary>原始导读</summary>{reading}</details> : reading)}
            {canStudy && !!videos.length && !usable(lesson) && (
              <p>视频已下架，请联系教师更新资料。</p>
            )}
            {!usable(lesson) && (!canStudy || !videos.length) && (
              <p role="alert">本节资料暂不可用，请联系教师。</p>
            )}
            <div className="oc-row oc-controls">
              <button disabled={busy || !index} onClick={() => move(index - 1)}>
                上一节
              </button>
              {canStudy && (
                <button
                  className="primary"
                  disabled={
                    busy ||
                    !usable(lesson) ||
                    (!!records[lesson.id!]?.completed && index === lessons.length - 1)
                  }
                  onClick={() => move(index + 1, true)}
                >
                  {records[lesson.id!]?.completed
                    ? index === lessons.length - 1
                      ? '本节已完成'
                      : '继续下一节'
                    : index === lessons.length - 1
                      ? '完成本节'
                      : '完成本节，继续学习'}
                </button>
              )}
              {(!canStudy || (!records[lesson.id!]?.completed && index < lessons.length - 1)) && (
                <button
                  disabled={busy || index === lessons.length - 1}
                  onClick={() => move(index + 1)}
                >
                  {canStudy ? '跳到下一节' : '下一节'}
                </button>
              )}
              <small role="status">{status}</small>
            </div>
            {!canStudy && !preview && materials}
          </>
        )}
      </section>
      {preview && (
        <section className="card og">
          <h3>课时资料</h3>
          {materials}
          <p>
            {lesson.skill_ids.length
              ? '已关联 ' + lesson.skill_ids.length + ' 个知识点。测验与答疑以学生实际权限为准。'
              : '未关联知识点，可按课时学习。'}
          </p>
        </section>
      )}
      {canStudy && lesson.id && (
        <StudyGuide
          key={lesson.id}
          oid={course.id}
          lid={lesson.id}
          videoPoint={point}
          agenda={agenda}
          materials={materials}
          dateRef={dateRef}
          timeRef={timeRef}
          total={total}
          done={done}
          title={lesson.title}
          completed={Object.values(records).filter((p) => p.completed).length}
          markDirty={(dirty) => {
            quizDirty.current = dirty;
            onDirty?.(dirty);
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
