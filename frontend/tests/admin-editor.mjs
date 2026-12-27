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
  const { p: a } = await session('admin');
  const { p: s } = await session('student');
  const { p: t } = await session('teacher');
  const get = async (p, path) => {
    const r = await p.request.get(base + '/api/v1/' + path);
    assert.ok(r.ok(), await r.text());
    return r.json();
  };
  const list = async () => (await get(a, 'school-courses')).items;
  await a.goto(base + '/#offerings');
  await click(a, '＋ 创建课程');
  await a.getByRole('button', { name: /创建新课程/ }).click();
  assert.equal(await a.getByLabel('授课班级').count(), 0);
  await a.getByLabel('课程名称', { exact: true }).fill('智能检索入门');
  await a.getByLabel('学科分类', { exact: true }).fill('人工智能');
  await click(a, '下一步：添加内容');
  await click(a, '发布课程');
  await click(a, '去完善');
  await a.getByLabel('课时名称').fill('向量检索');
  await click(a, '＋ 添加资料');
  await click(a, '上传新文件');
  await a.locator('input[type=file]').setInputFiles({
    name: '向量讲义.txt',
    mimeType: 'text/plain',
    buffer: Buffer.from('向量检索示例'),
  });
  await a.getByLabel('来源及使用许可').fill('原创，授权全校');
  await click(a, '上传并发布资料');
  await a.locator('dialog').waitFor({ state: 'detached' });
  await visible(a, '向量讲义.txt');
  await click(a, '关联知识点');
  await a.locator('dialog select').selectOption({ label: '编程基础' });
  {
    const panel = a.locator('dialog').locator('details').filter({hasText:'拓展学习 · 中国大学 MOOC'}).last();
    await panel.locator('summary').first().click();
    assert.equal(await panel.locator('a').first().getAttribute('href'),'https://www.icourse163.org/course/BIT-268001');
    assert.equal(await panel.locator('iframe').count(),0);
    await panel.locator('summary').first().click();
  }
  await a.locator('dialog').getByText('变量', { exact: false }).first().click();
  await click(a, '完成设置');
  await visible(a, '已发布练习');
  await click(a, '＋ 添加视频');
  await a.getByLabel('视频地址').fill('https://www.bilibili.com/video/BV1nJ411V7bd/?p=6');
  await a.getByLabel('视频名称').fill('算法分析');
  await a.getByLabel('视频来源与许可').fill('B 站公开播放器');
  await click(a, '添加到课时');
  await visible(a, '算法分析');
  await visible(a, '草稿已保存 ·');
  let [first] = await list();
  assert.equal(first.subject, '人工智能');
  assert.equal(first.selectable + first.reusable, 2);
  assert.equal(first.class_id, null);
  const lesson = (await get(a, 'course-offerings/' + first.id)).chapters[0].lessons[0];
  assert.equal((await get(a, 'resources/' + lesson.resources[0].resource_id)).scope, 'school');
  await click(a, '← 返回');
  await click(a, '继续编辑');
  await visible(a, '人工智能');
  await click(a, '学生预览');
  await visible(a, '学生视角预览');
  await a.locator('iframe').waitFor();
  await click(a, '← 返回编辑');
  await a.setViewportSize({ width: 390, height: 850 });
  assert.ok(await a.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1));
  await click(a, '发布课程');
  await a.getByLabel('允许学生自主选课').waitFor();
  assert.ok(await a.locator('dialog').evaluate((d) => d.scrollWidth <= d.clientWidth + 1));
  await click(a, '关闭');
  await a.setViewportSize({ width: 1366, height: 930 });
  if (process.env.ADMIN_PREVIEW)
    await a.locator('.te-editor').screenshot({ path: process.env.ADMIN_PREVIEW });
  for (const [student, teacher] of [
    [true, false],
    [false, true],
    [true, true],
  ]) {
    await click(a, '发布课程');
    await a.getByLabel('允许学生自主选课').setChecked(student);
    await a.getByLabel('允许教师引用到班级').setChecked(teacher);
    if (student && teacher && process.env.ADMIN_PREVIEW)
      await a
        .locator('dialog')
        .screenshot({ path: process.env.ADMIN_PREVIEW.replace('admin-preview', 'admin-publish') });
    if (student && teacher) {
      await a.route(
        '**/availability',
        (r) => r.fulfill({ status: 503, json: { message: '测试中断' } }),
        { times: 1 },
      );
      await click(a, '确认发布');
      await a
        .locator('dialog')
        .getByText(/开放范围未保存/)
        .waitFor();
      const before = await list();
      assert.equal(before.length, 1);
      assert.equal(before[0].status, 'draft');
      await click(a, '确认发布');
      await visible(a, '查看学情');
    } else {
      const response = a.waitForResponse((r) => r.url().endsWith('/availability'));
      await click(a, '仅保存草稿');
      await response;
      await visible(a, '草稿已保存 ·');
    }
    const [row] = await list();
    assert.equal(row.selectable, +student);
    assert.equal(row.reusable, +teacher);
  }
  const enrolled = await s.request.put(
    base + '/api/v1/course-offerings/' + first.id + '/enrollment',
  );
  assert.ok(enrolled.ok(), await enrolled.text());
  await a.locator('.sg-more summary').click();
  await click(a, '创建新版');
  await click(a, '确认创建');
  await visible(a, '第 2 版草稿');
  await click(a, '发布课程');
  assert.ok(await a.getByLabel('允许学生自主选课').isChecked());
  assert.ok(await a.getByLabel('允许教师引用到班级').isChecked());
  await click(a, '确认发布');
  await a.locator('.te-editor').waitFor({ state: 'detached' });
  const rows = await list();
  assert.equal(rows.length, 2);
  const old = rows.find((r) => r.number === 1);
  assert.equal(old.selectable + old.reusable, 0);
  await get(s, 'course-offerings/' + first.id);
  assert.equal((await get(t, 'school-courses')).items[0].number, 2);
  await click(a, '＋ 创建课程');
  await a.getByRole('button', { name: /复制已有课程/ }).click();
  await a.getByRole('button', { name: '复制课程', exact: true }).first().click();
  await a.getByLabel('课程名称', { exact: true }).waitFor();
  assert.match(await a.getByLabel('课程名称', { exact: true }).inputValue(), /副本/);
  assert.deepEqual(errors, []);
  console.log(
    'PASS admin create, school upload, autosave, preview, mobile, settings combinations, failed write retry, version and copy',
  );
} finally {
  await browser.close();
}
