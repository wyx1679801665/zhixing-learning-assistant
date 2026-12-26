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
  const { p: t, post } = await session('teacher');
  const { p: a, post: admin } = await session('admin');
  const { p: s } = await session('student');
  const c = await post('classes', { name: '引用班级' });
  await post('course-offerings', {
    title: '校级算法',
    class_id: c.id,
    mode: 'class_required',
    chapters: [
      {
        title: '第一章',
        lessons: [
          {
            title: '排序',
            videos: [
              {
                title: '算法示例',
                source_type: 'bilibili',
                source_license: '公开分享',
                source_url: 'https://www.bilibili.com/video/BV1nJ411V7bd/?p=6',
              },
            ],
          },
        ],
      },
    ],
  });
  await t.goto(base + '/#offerings');
  await t.locator('.oc-card summary').first().click();
  await t.keyboard.press('Escape');
  assert.equal(await t.locator('.oc-more[open]').count(), 0);
  await t.locator('.oc-card summary').first().click();
  await click(t, '提交入库');
  await t.getByRole('button', { name: /我的申请.*1/ }).waitFor();
  await a.goto(base + '/#offerings');
  await click(a, '＋ 创建课程');
  await a.getByRole('button', { name: /从教师申请入库/ }).click();
  await a.getByRole('button', { name: /入库审核.*1/ }).waitFor();
  await click(a, '查看快照');
  await visible(a, '算法示例');
  await click(a, '关闭预览');
  await click(a, '通过入库');
  await a.locator('.te-editor').waitFor();
  await click(a, '← 返回');
  await a.getByRole('button', { name: /入库审核.*0/ }).waitFor();
  await a.locator('.school-library').getByRole('button', { name: '全校课程', exact: true }).click();
  await a.getByText('设置开放范围', { exact: true }).click();
  await a.getByLabel('开放选课').check();
  await a.getByLabel('教师可引用').check();
  await click(a, '保存范围');
  await visible(a, '全校选修');
  const list = await (await a.request.get(base + '/api/v1/school-courses')).json();
  const obj = list.items[0];
  assert.equal(obj.reusable, 1);
  await admin('course-offerings/' + obj.id + '/publish', { revision: obj.revision });
  await click(t, '全校课程');
  await click(t, '引用到班级');
  await visible(t, '已引用 V1');
  await s.goto(base + '/#offerings');
  await click(s, '选课中心');
  await visible(s, '校级算法');
  const enrollment = await s.request.put(
    base + '/api/v1/course-offerings/' + obj.id + '/enrollment',
  );
  assert.ok(enrollment.ok(), await enrollment.text());
  await a.reload();
  await click(a, '学习统计');
  await visible(a, '班级引用 1');
  if (process.env.REPORT_DIR)
    await a.locator('.lr').screenshot({ path: process.env.REPORT_DIR + '/school-overview.png' });
  const dl = a.waitForEvent('download');
  await click(a, '导出统计 CSV');
  assert.match((await dl).suggestedFilename(), /csv$/);
  await click(a.locator('.lr'), '查看学情');
  await a.locator('.lr').getByText('资源使用').waitFor();
  await visible(a, '学习状态分布');
  const json = a.waitForEvent('download');
  await click(a, '导出汇总');
  assert.match((await json).suggestedFilename(), /json$/);
  assert.equal(await a.locator('.lr').getByLabel('搜索学生').count(), 0);
  if (process.env.REPORT_DIR)
    await a.locator('.lr').screenshot({ path: process.env.REPORT_DIR + '/school-report.png' });
  await click(a.locator('.lr'), '← 返回');
  await click(a, '近 7 天');
  await visible(a, '班级引用 1');
  await a.setViewportSize({ width: 390, height: 840 });
  assert(await a.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 2));
  await a.setViewportSize({ width: 390, height: 840 });
  await click(a, '资源检查');
  await visible(a, '标记失效');
  assert(await a.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 2));
  assert.deepEqual(errors, []);
  console.log(
    'PASS teacher submission, review, sharing, adoption, student catalog, stats and mobile checks',
  );
} finally {
  await browser.close();
}
