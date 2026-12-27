import { chromium } from 'playwright';
import { strict as assert } from 'node:assert';
const base = process.argv[2];
assert.match(base, /^http:\/\/127\.0\.0\.1:\d+$/);
const browser = await chromium.launch({
  channel: process.env.OFFERINGS_BROWSER || (process.platform === 'win32' ? 'msedge' : undefined),
  headless: true,
});
const s = await browser.newPage({ viewport: { width: 1366, height: 900 } });
const errors = [];
s.on('pageerror', (e) => errors.push(e.message));
s.on('dialog', (d) => d.accept());
s.setDefaultTimeout(9500);
const button = (name) => s.getByRole('button', { name, exact: typeof name === 'string' });
const click = (name) => button(name).click();
const text = (value) => s.getByText(value, { exact: false }).first().waitFor();
async function account(role) {
  const context = await browser.newContext();
  const post = async (path, data, form = false) => {
    const r = await context.request.post(
      base + '/api/v1/' + path,
      form ? { multipart: data } : { data },
    );
    assert.ok(r.ok(), await r.text());
    return r.json();
  };
  await post('auth/login', { username: role, password: 'TestPassword123!' });
  return post;
}
try {
  const admin = await account('admin');
  const [resource] = await admin(
    'resources',
    {
      description: '编程基础',
      tags: '示例',
      source_license: '合成示例',
      cloud_allowed: 'false',
      files: {
        name: 'guide.txt',
        mimeType: 'text/plain',
        buffer: Buffer.from('变量用于保存数据，赋值语句把右侧的值存入变量。'),
      },
    },
    true,
  );
  await admin('resources/' + resource.id + '/publish', {});
  await admin('learning/courses/project-python-foundations/materials', {
    skill_id: 'study-demo-variable',
    resource_id: resource.id,
    locator: '示例正文',
  });
  const draft = await admin('course-offerings', {
    mode: 'school_optional',
    course_id: 'project-python-foundations',
    title: '变量自学课',
    chapters: [
      {
        title: '编程',
        lessons: [
          {
            extensions:['h0'], title: '变量赋值',
            videos: [{ source_type:'external', title:'变量讲解', source_url:'https://example.org/lesson', source_license:'测试' }],
            skill_ids: ['study-demo-variable'],
            resources: [{ resource_id: resource.id, version_id: resource.version_id }],
          },
        ],
      },
    ],
  });
  await admin('course-offerings/' + draft.id + '/publish', { revision: draft.revision });
  const auth = await s.request.post(base + '/api/v1/auth/login', {
    data: { username: 'student', password: 'TestPassword123!' },
  });
  assert.ok(auth.ok());
  await s.goto(base + '/#offerings');
  await click('选课中心');
  await click('加入学习');
  {
    const panel = s.locator('details').filter({hasText:'拓展学习 · 中国大学 MOOC'}).last();
    await panel.locator('summary').first().click();
    assert.equal(await panel.locator('a').first().getAttribute('href'),'https://www.icourse163.org/course/BIT-268001');
    assert.equal(await panel.locator('iframe').count(),0);
    await panel.locator('summary').first().click();
  }
  await s.getByText('拓展阅读（1）',{exact:true}).click();
  await text('时间复杂度');
  await s.getByText('拓展阅读（1）',{exact:true}).click();
  await click('学习规划');
  await click('制定学习计划 · 先做初测');
  await s.getByText('自定义练习',{exact:true}).click();
  assert.equal(await s.getByLabel('测验类型').inputValue(),'diagnostic');
  await click('课时资料');
  await click('随堂测验');
  await s.getByText('自定义练习',{exact:true}).click();
  await s.getByLabel('测验类型').selectOption('diagnostic');
  await click('开始初测（1 题）');
  await s.getByLabel('未定义').check();
  await text('尚未暂存');
  await click('课时资料');
  await click('随堂测验');
  assert.ok(await s.getByLabel('未定义').isChecked());
  await click('暂存答案');
  await text('答案已同步');
  await s.reload();
  await click('继续学习');
  await click('随堂测验');
  await click(/恢复初测/);
  assert.ok(await s.getByLabel('未定义').isChecked());
  await click('AI 答疑');
  await text('暂无可辅导知识点');
  await click('随堂测验');
  await click('提交测验');
  await text('得分 0.0');
  await click('请 AI 讲解这道题');
  await click('获取学习辅导');
  await text('未调用大模型');
  await text('来源：guide.txt');
  await click('返回知识点提问');
  await click('总结本节重点');
  assert.match(await s.getByLabel('我的学习问题').inputValue(),/总结本节重点/);
  await s.getByLabel('关联视频时间').fill('08:35');
  await click('引用视频时间点');
  assert.match(await s.getByLabel('我的学习问题').inputValue(),/变量讲解 · 08:35/);
  await click('学习规划');
  await text('最近有错题');
  await s.getByLabel('截止日期').fill(new Date(Date.now() + 28 * 86400000).toISOString().slice(0, 10));
  await click('创建目标并生成本地候选路径');
  await click(/第 1 次规划的学习路径/);
  await click('保存学习路径');
  await text('当前学习路径');
  await click('随堂测验');
  await s.getByText('自定义练习',{exact:true}).click();
  await s.getByLabel('测验类型').selectOption('practice');
  await click('开始练习（1 题）');
  await text('练习 · 作答中');
  await s.getByLabel('未定义').check();
  await s.getByLabel('交卷后使用本地规划器').selectOption({ index: 1 });
  await click('提交测验');
  await text('第 2 次规划的学习路径');
  await text('当前学习路径');
  await s.setViewportSize({ width: 390, height: 844 });
  assert.ok(
    await s.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1),
    '规划页移动布局溢出',
  );
  assert.deepEqual(errors, []);
  console.log(
    'PASS diagnostic draft / tutor lock / cited explanation / initial candidate / accept / replan without replacing active path / narrow screen',
  );
} catch (e) {
  console.log((await s.locator('body').innerText()).slice(-1000), errors);
  throw e;
} finally {
  await browser.close();
}
