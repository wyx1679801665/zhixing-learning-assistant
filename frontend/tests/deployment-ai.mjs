import {chromium} from 'playwright';
import assert from 'node:assert/strict';

const base=process.argv[2];
assert.match(base,/^http:\/\/127\.0\.0\.1:\d+$/);
const browser=await chromium.launch({channel:'msedge',headless:true});
const p=await browser.newPage();
const errors=[];
p.on('pageerror', e=>errors.push(e.message));
p.setDefaultTimeout(60000);
const creds={username:'admin63',password:'TestDeploy63!Pass'};
let started=false;
try {
  await p.goto(base+'/desktop-setup#'+process.env.ZHIXING_DESKTOP_SETUP_TOKEN);
  for (const [field,value] of Object.entries({...creds,name:'验收管理员',confirm_password:creds.password})){
    await p.locator('[name='+field+']').fill(value);
  }
  await p.getByRole('button',{name:'创建管理员并进入登录'}).click();
  await p.waitForURL(base+'/');
  const login=await p.request.post(base+'/api/v1/auth/login',{data:creds});
  assert.ok(login.ok(),String(login.status()));
  await p.goto(base+'/#settings');
  await p.reload();
  const panel=p.locator('.ai-deploy');
  await panel.getByRole('button',{name:/本机 Ollama/}).click();
  await panel.getByText('启动内置服务').click();
  started=true;
  await panel.getByText('停止内置服务').waitFor();
  await panel.getByText('测试连接与出题').click();
  await panel.getByText(/练习题通过/).waitFor();
  console.log(await panel.locator('[role=status]').innerText());
  const path=base+'/api/v1/admin/model-configs';
  const create=await p.request.post(path,{data:{model:'qwen3:0.6b',endpoint:'http://127.0.0.1:11434',timeout_seconds:60}});
  assert.ok(create.ok(),String(create.status()));
  const id=(await create.json()).id;
  const test=await p.request.post(path+'/'+id+'/evaluate',{timeout:70000});
  assert.equal((await test.json()).json_ok,true);
  assert.equal((await p.request.post(path+'/'+id+'/activate')).status(),409);
  await panel.getByText('停止内置服务').click();
  await panel.getByText('启动内置服务').waitFor();
  started=false;
  await panel.getByText('运行模式与每日云端限额').click();
  await panel.locator('[name=student]').fill('12');
  await panel.getByText('保存策略').click();
  await panel.getByText('运行策略已保存').waitFor();
  await p.setViewportSize({width:390,height:850});
  assert.ok(await panel.evaluate(n=>n.scrollWidth<=n.clientWidth+1));
  const state=await (await p.request.get(base+'/api/v1/admin/ai')).json();
  assert.equal(state.limits.student,12);
  assert.equal(state.usage[0].requests,2);
  assert.deepEqual(errors,[]);
  console.log('PASS first-run, login, local AI, evaluation, quality gate, policy, mobile');
} catch(e) {
  console.log('page',p.url().split('#')[0],(await p.locator('.ai-deploy [role=status],#message').allTextContents()).slice(0,2),errors);
  throw e;
} finally {
  if(started)await p.request.post(base+'/api/v1/admin/ai/local/stop').catch(()=>{});
  await browser.close();
}
