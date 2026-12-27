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
  p.setDefaultTimeout(7000);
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
  const { p: t, post } = await session('teacher'),
    { p: s, post: student } = await session('student');
  const c = await post('classes', { name: '示范班' });
  const invite = await post('classes/' + c.id + '/invites', { max_uses: 1 });
  await student('class-invites/' + invite.code + '/join', {});
  await t.goto(base + '/#offerings');
  await click(t, '＋ 创建课程');
  await t.getByRole('button', { name: /创建新课程/ }).click();
  await t.getByLabel('课程名称', { exact: true }).fill('程序设计入门');
  await click(t, '下一步：添加内容');
  await click(t, '发布课程');
  await visible(t, '需要处理');
  await click(t, '去完善');
  await click(t, '关联知识点');
  await t.locator('dialog select').selectOption({ label: '编程基础' });
  {
    const panel = t.locator('dialog').locator('details').filter({hasText:'拓展学习 · 中国大学 MOOC'}).last();
    await panel.locator('summary').first().click();
    assert.equal(await panel.locator('a').first().getAttribute('href'),'https://www.icourse163.org/course/BIT-268001');
    assert.equal(await panel.locator('iframe').count(),0);
    await panel.locator('summary').first().click();
  }
  await t.locator('dialog').getByText('变量', { exact: false }).first().click();
  await click(t, '完成设置');
  await visible(t, '已发布练习');
  const title = t.getByLabel('课时名称');
  await title.fill('变量入门');
  await visible(t, '草稿已保存 ·');
  if (process.env.TEACHER_PREVIEW)
    await t.locator('.te-editor').screenshot({ path: process.env.TEACHER_PREVIEW });
  const menu = t.locator('.te-lesson summary');
  await menu.first().click();
  await click(t, '复制课时');
  assert.equal(await menu.count(), 2);
  await menu.last().click();
  await t.locator('.te-lesson').last().getByText('删除课时').click();
  assert.equal(await menu.count(), 1);
  await click(t, '撤销删除');
  assert.equal(await menu.count(), 2);
  await t.setViewportSize({ width: 390, height: 844 });
  assert.ok(await t.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1));
  await t.setViewportSize({ width: 1366, height: 900 });
  let release;
  const hold = new Promise((r) => (release = r));
  await t.route('**/course-offerings/*', async (r) => {
    if (r.request().method() !== 'PUT') return r.continue();
    const response = await r.fetch();
    await hold;
    await r.fulfill({ response });
  });
  const put = t.waitForRequest((r) => r.method() === 'PUT');
  await title.fill('保存前');
  const request = await put;
  await title.fill('保存中继续输入');
  release();
  await visible(t, '草稿已保存 ·');
  assert.equal(await title.inputValue(), '保存中继续输入');
  await t.unroute('**/course-offerings/*');
  const saved = await (await t.request.get(request.url())).json();
  const data = saved.data || saved;
  const other = await t.request.put(request.url(), { data: { ...data, title: '其他窗口修改' } });
  assert.ok(other.ok(), await other.text());
  await title.fill('本地修改');
  await click(t, '保存草稿');
  await visible(t, '课程已被更新');
  assert.equal(await title.inputValue(), '本地修改');
  assert.deepEqual(errors, []);
  console.log('PASS editor publish guard, skills, autosave race, undo, mobile and conflict');
} finally {
  await browser.close();
}
