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
  await click(a, '查看并审核');
  await visible(a, '算法示例');
  await click(a, '预览视频');
  await a.locator('dialog iframe').waitFor();
  await click(a, '收起视频');
  await click(a, '通过入库');
  if (process.env.SG_DIR)
    await a.locator('dialog').screenshot({ path: process.env.SG_DIR + '/review59.png' });
  await click(a, '确认通过');
  await click(a, '前往编辑课程');
  await a.locator('.te-editor').waitFor();
  await click(a, '← 返回');
  await a.getByRole('button', { name: /入库审核.*0/ }).waitFor();
  await click(a, '课程管理');
  await a.locator('.sg-more summary').click();
  await click(a, '设置开放范围');
  await a.getByLabel('允许学生自主选课').check();
  assert.equal(await a.getByLabel('允许教师引用到班级').isChecked(), false);
  await click(a, '保存设置');
  await visible(a, '开放范围已更新');
  const list = await (await a.request.get(base + '/api/v1/school-courses')).json();
  const obj = list.items[0];
  assert.equal(obj.reusable, 0);
  await admin('course-offerings/' + obj.id + '/publish', { revision: obj.revision });
  await click(t, '全校课程');
  await visible(t, '仅可预览');
  assert.equal(await t.getByRole('button', { name: '引用到班级' }).count(), 0);
  await t.getByLabel('引用范围').selectOption('reusable');
  await visible(t, '暂无可引用的全校课程');
  await a.reload();
  await click(a, '设置开放范围');
  await a.getByLabel('允许教师引用到班级').check();
  await click(a, '保存设置');
  await visible(a, '开放范围已更新');
  await t.getByLabel('引用范围').selectOption('');
  await click(t, '预览课程');
  await click(t, '关闭预览');
  assert.equal(await t.getByLabel('引用班级').count(), 0);
  await click(t, '引用到班级');
  await t.setViewportSize({ width: 390, height: 844 });
  assert.ok(await t.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1));
  await t.getByLabel('班级类型').selectOption('class_optional');
  await click(t, '确认引用');
  await visible(t, '引用班级 已引用');
  const versionLabel = /\b[vV]\s*\d+|第\s*\d+\s*版/;
  assert.doesNotMatch(await t.locator('.school-catalog').innerText(), versionLabel);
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
  await a.getByRole('button', { name: /资源检查/ }).click();
  await visible(a, '没有待处理的资源问题');
  await a.getByRole('button', { name: /全部课时/ }).click();
  await click(a, '复核资源');
  await click(a, '存在失效链接');
  await a.getByLabel('复核说明').fill('原站需复查');
  await click(a, '保存复核结果');
  await visible(a, '原站需复查');
  await a.getByRole('button', { name: /^待处理 1/ }).click();
  await a.locator('.sg-box .sg-warn').filter({ hasText: '链接待修复' }).first().waitFor();
  if (process.env.SG_DIR)
    await a.locator('.sg').screenshot({ path: process.env.SG_DIR + '/resource59.png' });
  await click(a, '复核资源');
  await click(a, '复核通过');
  await click(a, '保存复核结果');
  await visible(a, '没有待处理的资源问题');
  assert(await a.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 2));
  await a.setViewportSize({ width: 1366, height: 900 });
  await a.getByRole('button', { name: /全部课时/ }).click();
  await click(a, '处理问题');
  await click(a, '确认创建');
  await a.getByLabel('课时名称').waitFor();
  assert.equal(await a.getByLabel('课时名称').inputValue(), '排序');
  await click(a, '← 返回');
  await click(a, '课程管理');
  assert.equal(await a.locator('.sg-course').count(), 1);
  assert.doesNotMatch(await a.locator('.sg-course').innerText(), versionLabel);
  await a.locator('.sg-more summary').click();
  await click(a, '版本记录');
  await visible(a, '第 2 版');
  await a.locator('dialog').getByRole('button', { name: '预览与版本差异' }).first().click();
  await visible(a, '相比第 1 版');
  await click(a, '关闭');
  assert.deepEqual(errors, []);
  console.log(
    'PASS teacher submission, review, sharing, adoption, student catalog, stats and mobile checks',
  );
} finally {
  await browser.close();
}
