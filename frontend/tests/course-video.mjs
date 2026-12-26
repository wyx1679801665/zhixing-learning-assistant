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
  await t.getByRole('button',{name:/创建新课程/}).click();
  await t.getByLabel('课程名称', { exact: true }).fill('程序设计入门');
  await t.getByRole('button',{name:/班级选修/}).click();
  await click(t,'下一步：添加内容');

  await t.getByLabel('课时名称').fill('环境配置');
  for (const page of [6, 7]) {
    await click(t,'＋ 添加视频');
    const panel=t.locator('.te-video');
    await panel.getByLabel('视频名称').fill('王卓 · 算法分析 ' + page);
    await panel.getByLabel('视频地址').fill('https://www.bilibili.com/video/BV1nJ411V7bd/?p=' + page);
    await panel.getByLabel('视频来源与许可').fill('B 站公开播放器');
    await click(t, '添加到课时');
    await visible(t, '王卓 · 算法分析 ' + page);
  }
  await click(t,'＋ 添加资料');await click(t,'上传新文件');
  await t
    .locator('input[type=file]')
    .setInputFiles({
      name: 'outline.txt',
      mimeType: 'text/plain',
      buffer: Buffer.from('算法分析同步讲义'),
    });
  await t.getByLabel('来源及使用许可').fill('测试');
  await click(t, '上传并发布资料');
  await t.locator('dialog').waitFor({state:'detached'});await visible(t,'outline.txt');
  await click(t, '学生预览');
  await t.locator('iframe').waitFor();
  await click(t, '← 返回编辑');
  await click(t, '发布课程');await click(t,'确认发布');
  await visible(t, '查看学情');
  await s.goto(base + '/#offerings');
  await click(s, '选课中心');
  await visible(s, '2 个视频');
  await click(s, '查看课程');
  assert.equal(await s.locator('iframe').count(), 0);
  await click(s, '加入学习');
  await s.getByText('阅读本节讲义',{exact:true}).click();
  await visible(s, '算法分析同步讲义');
  for (const page of [6, 7]) {
    if (page === 7) await s.getByRole('button', { name: /算法分析 7/ }).click();
    await s.locator('iframe[src*="page=' + page + '"]').waitFor();
    const v = s.frameLocator('iframe').locator('video').first();
    await v.evaluate(async el=>{
      el.muted=true;
      if(!el.videoWidth)await new Promise(resolve=>el.addEventListener('loadedmetadata',resolve,{once:true}))
    },null,{timeout:20000})
    const width=await s.locator('.study-stage').evaluate(el=>el.clientWidth);
    assert(width > 2*await s.locator('.oc-outline').evaluate(el=>el.clientWidth));
    await s.locator('iframe').hover();
    await s.frameLocator('iframe').locator('.bpx-player-ctrl-play').first().click({timeout:10000});
    const result = await v.evaluate(async (el) => {
      for (let i = 0; i < 40 && el.currentTime < 2; i++) await new Promise((r) => setTimeout(r, 400));
      el.pause();
      return [el.videoWidth, el.duration, el.currentTime];
    });
    if (process.env.STUDY_PREVIEW && page===6) await s.locator('.study-space').screenshot({path:process.env.STUDY_PREVIEW});
    console.log('Bilibili', page, result);
    assert.ok(result[0] > 0 && result[2] >= 2);
  }
  await click(s, '视频已看完');
  await visible(s, '手动完成');
  await click(s,'学习规划');
  await s.getByText('设置本节学习日期',{exact:true}).click();
  await s.getByLabel('计划观看日期').fill('2027-01-15');
  await visible(s, '2027-01-15');
  await s.reload();
  await click(s, '继续学习');
  await click(s,'学习规划');
  await visible(s, '2027-01-15');
  await s.setViewportSize({ width: 390, height: 844 });
  assert.ok(await s.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1));
  await click(t, '查看学情');
  await t.getByText(/视频学情/).click();
  await visible(t, '学生手动标记完成 1 人');
  assert.deepEqual(errors, []);
  console.log('PASS dual public player / notes / plan / manual / mobile / teacher');
} finally {
  await browser.close();
}
