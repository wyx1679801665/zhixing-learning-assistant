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
  await t.getByLabel('课程名称', { exact: true }).fill('程序设计入门');
  await t.getByLabel('课程性质').selectOption('class_optional');
  await click(t, '＋ 添加章节');
  await click(t, '＋ 添加课时');
  await t.getByLabel('课时名称').fill('环境配置');
  // Browser-generated WebM exercises the actual decoder and time position.
  const data = await t.evaluate(async () => {
    const canvas = document.createElement('canvas'),
      ctx = canvas.getContext('2d');
    const stream = canvas.captureStream(10),
      rec = new MediaRecorder(stream, { mimeType: 'video/webm' });
    const bytes = new Promise(
      (resolve) =>
        (rec.ondataavailable = async (e) =>
          resolve(Array.from(new Uint8Array(await e.data.arrayBuffer())))),
    );
    rec.start();
    for (let i = 0; i < 35; i++) {
      ctx.fillStyle = 'rgb(18,' + (60 + i) + ',80)';
      ctx.fillRect(0, 0, 300, 150);
      ctx.fillStyle = 'white';
      ctx.fillText('Lesson 1 / ' + i, 100, 70);
      await new Promise((r) => setTimeout(r, 100));
    }
    rec.stop();
    return bytes;
  });
  async function upload(name, mimeType, buffer) {
    if(mimeType.startsWith('video/')){
      const chooser=t.waitForEvent('filechooser')
      await click(t,'上传课程视频')
      await (await chooser).setFiles({name,mimeType,buffer})
    }else{
      await t.getByText('上传并发布新资料', { exact: true }).click();
      await t.locator('input[type=file]').setInputFiles({ name, mimeType, buffer });
    }
    await t.getByLabel('来源及使用许可').fill('测试原创');
    await click(t, '上传并发布资料');
    await visible(t, '已发布并关联');
  }
  await upload('demo.webm', 'video/webm', Buffer.from(data));
  await click(t, '＋ 添加课时');
  await t.getByLabel('课时名称').fill('讲义阅读');
  await upload('notes.txt', 'text/plain', Buffer.from('课程讲义：示例正文'));
  await click(t, '保存草稿');
  await visible(t, '草稿已保存');
  await click(t, '保存并预览');
  await click(t, '← 返回编辑');
  await click(t, '发布课程');
  await visible(t, '查看学情');
  await s.goto(base + '/#offerings');
  await click(s, '选课中心');
  await click(s, '查看课程');
  await click(s, '加入学习');
  const v = s.locator('video');
  await v.evaluate((el) => el.play());
  await s.waitForFunction(() => document.querySelector('video')?.currentTime > 1);
  await v.evaluate((el) => el.pause());
  await visible(s, '已保存至 0:01');
  await s.reload();
  await click(s, '继续学习');
  await s.waitForFunction(() => document.querySelector('video')?.currentTime >= 1);
  await click(s, '完成本节，继续学习');
  await visible(s, '课程讲义：示例正文');
  await click(s, '完成本节');
  await visible(s, '全部必学课时已完成');
  await s.setViewportSize({ width: 390, height: 844 });
  assert.ok(await s.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1));
  await s.locator('.study-toggle').click();
  await visible(s, '1.1 环境配置');
  await s.locator('.study-list button').first().click();
  await s.locator('video').waitFor();
  assert.equal(await s.locator('.study-toggle').getAttribute('aria-expanded'),'false');
  await click(t, '查看学情');
  await visible(t, 'student · student');
  await visible(t, '2/2');
  await t.getByRole('button', { name: /环境配置.*100%/ }).click();
  await visible(t, '未完成名单（0）');
  assert.deepEqual(errors, []);
  console.log(
    'PASS teacher publish / student select / WebM play and resume / reading / mobile width / teacher report',
  );
} finally {
  await browser.close();
}
