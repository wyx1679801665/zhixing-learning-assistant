import { chromium } from 'playwright';
import { strict as assert } from 'node:assert';
const base = process.argv[2];
assert.match(base, /^http:\/\/127\.0\.0\.1:\d+$/);
const browser = await chromium.launch({
  channel: process.env.OFFERINGS_BROWSER || (process.platform === 'win32' ? 'msedge' : undefined),
  headless: true,
});
const errors = [];
async function session(name) {
  const p = await browser.newPage({ viewport: { width: 1366, height: 900 } });
  p.setDefaultTimeout(20000);
  p.on('pageerror', (e) => errors.push(e.message));
  p.on('dialog', (d) => d.accept());
  p.on('response', async (r) => {
    if (r.status() >= 400 && r.url().includes('/api/'))
      console.log(r.status(), r.url(), await r.text().catch(() => ''));
  });
  const post = async (path, data) => {
    const r = await p.request.post(base + '/api/v1/' + path, { data });
    assert.ok(r.ok(), await r.text());
    return r.json();
  };
  await post('auth/login', { username: name, password: 'TestPassword123!' });
  return { p, post };
}
const click = (p, name) => p.getByRole('button', { name, exact: true }).click();
const visible = (p, text) => p.getByText(text, { exact: false }).first().waitFor();
try {
  const { p: a, post: admin } = await session('admin'),
    { p: b, post: other } = await session('admin2'),
    { post } = await session('teacher');
  const classroom = await post('classes', { name: '计算机一班' });
  const body = {
    mode: 'school_optional',
    chapters: [
      {
        title: '第一章',
        lessons: ['导论', '案例实践'].map((title) => ({
          title,
          videos: [
            {
              title: '示范视频',
              source_type: 'bilibili',
              source_license: '公开分享',
              source_url: 'https://www.bilibili.com/video/BV1nJ411V7bd/?p=6',
            },
          ],
        })),
      },
    ],
  };
  const create = async (fn, title) => fn('course-offerings', { ...body, title });
  const target = await create(other, '数据结构与算法');
  await other('course-offerings/' + target.id + '/publish', { revision: 1 });
  for (const title of ['基础编程', '课程设计', '空间几何']) {
    const x = await post('course-offerings', {
      ...body,
      title,
      mode: 'class_required',
      class_id: classroom.id,
    });
    await post('school-courses/submissions', {
      offering_id: x.id,
      revision: x.revision,
      note: '面向新生的基础课程',
    });
  }
  await a.goto(base + '/#offerings');
  await a.getByRole('button', { name: /待审核申请.*3/ }).click();
  await a.getByRole('button', { name: '查看并审核' }).first().click();
  await click(a, '退回修改');
  assert.ok(await a.getByRole('button', { name: '确认退回' }).isDisabled());
  await a.getByLabel('课程内容不完整').check();
  await click(a, '确认退回');
  await click(a, '继续审核下一份');
  await click(a, '通过入库');
  await click(a, '确认通过');
  await click(a, '继续审核下一份');
  await click(a, '通过入库');
  const pending = (
    await (await b.request.get(base + '/api/v1/school-courses/submissions')).json()
  ).find((x) => x.state === 'pending');
  await other('school-courses/submissions/' + pending.id + '/review', {
    revision: pending.revision,
    decision: 'return',
    comment: '请完善课程',
  });
  await click(a, '确认通过');
  await visible(a, '申请已处理');
  await click(a, '刷新列表');
  await visible(a, '当前没有符合条件的申请');
  await click(a, '课程管理');
  await a.getByLabel('课程或负责人').fill('管理同事');
  await a.locator('.sg-more summary').click();
  await click(a, '接管课程');
  assert.ok(await a.getByRole('button', { name: '确认接管' }).isDisabled());
  await a.getByLabel('接管原因').fill('课程交接');
  await click(a, '确认接管');
  await visible(a, '课程已转交给你管理');
  assert.equal((await b.request.get(base + '/api/v1/course-offerings/' + target.id)).status(), 404);
  await click(a, '重置');
  await a.getByLabel('课程或负责人').fill('数据结构与算法');
  await a.locator('.sg-more summary').click();
  await click(a, '查看资源');
  await a
    .locator('.sg-box')
    .filter({ hasText: '案例实践' })
    .getByRole('button', { name: '处理问题' })
    .click();
  await click(a, '确认创建');
  await a.getByLabel('课时名称').waitFor();
  assert.equal(await a.getByLabel('课时名称').inputValue(), '案例实践');
  await click(a, '← 返回');
  await click(a, '课程管理');
  await a.locator('.sg-more summary').click();
  await click(a, '归档课程');
  await click(a, '确认归档');
  await visible(a, '课程已归档');
  await click(a, '已归档');
  await visible(a, '数据结构与算法');
  for (let n = 0; n < 31; n++) await create(admin, '通识基础 ' + n);
  const pub = await create(admin, '人工智能导论');
  await admin('course-offerings/' + pub.id + '/publish', { revision: 1 });
  await a.reload();
  await a.locator('.sg-overview button').first().getByText('34', { exact: true }).waitFor();
  await a.getByLabel('课程或负责人').fill('通识基础 0');
  await visible(a, '通识基础 0');
  await click(a, '重置');
  await create(admin, '人工智能实践');
  const dat = await create(admin, '人工智能与算法');
  await admin('course-offerings/' + dat.id + '/publish', { revision: 1 });
  const revision = await (await a.request.get(base + '/api/v1/course-offerings/' + dat.id)).json();
  await a.request.put(
    base + '/api/v1/school-courses/' + dat.id + '/checks/' + revision.chapters[0].lessons[0].id,
    { data: { revision: revision.revision, state: 'broken', note: '外部链接需检查' } },
  );
  await a.reload();
  await a.getByLabel('课程或负责人').fill('人工智能');
  await visible(a, '已完善 2 / 2');
  await visible(a, '1 节待处理');
  await a.getByLabel('课程或负责人').blur();
  await visible(a, '人工智能导论');
  if (process.env.SG_DIR)
    await a.locator('.sg').screenshot({ path: process.env.SG_DIR + '/management59.png' });
  const upload = await a.request.post(base + '/api/v1/resources', {
    multipart: {
      files: { name: '全校讲义.txt', mimeType: 'text/plain', buffer: Buffer.from('课堂示例') },
      title: '全校讲义',
      tags: '学习',
      description: '课程',
      source_license: '原创',
    },
  });
  assert.ok(upload.ok(), await upload.text());
  const rid = (await upload.json())[0].id;
  await admin('resources/' + rid + '/publish', {});
  const file = await (await a.request.get(base + '/api/v1/resources/' + rid)).json();
  const source = await post('course-offerings', {
    title: '资料核验课程',
    class_id: classroom.id,
    mode: 'class_required',
    chapters: [
      {
        title: '导读',
        lessons: [
          { title: '开课', resources: [{ resource_id: rid, version_id: file.current_version }] },
        ],
      },
    ],
  });
  await post('school-courses/submissions', {
    offering_id: source.id,
    revision: source.revision,
    note: '申请检查',
  });
  await admin('resources/' + rid + '/withdraw', {});
  await a.reload();
  await a.getByRole('button', { name: /待审核申请.*1/ }).click();
  await click(a, '查看并审核');
  await a.locator('dialog .sg-warn').first().waitFor();
  assert.ok(await a.getByRole('button', { name: '通过入库' }).isDisabled());
  await a.setViewportSize({ width: 390, height: 840 });
  assert.ok(await a.locator('dialog').evaluate((el) => el.scrollWidth <= el.clientWidth + 1));
  await a.keyboard.press('Escape');
  await a.locator('dialog').waitFor({ state: 'detached' });
  assert.deepEqual(errors, []);
  console.log(
    'PASS 34 series, cross-page filters, handover, archive, continuous review, conflict, chapter location',
  );
} finally {
  await browser.close();
}
