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
  await p.locator('#samples').check();
  await p.getByRole('button',{name:'创建管理员并进入登录'}).click();
  await p.waitForURL(base+'/');
  await p.locator('input[name=username]').first().fill(creds.username);
  await p.locator('input[name=password]').first().fill(creds.password);
  await p.locator('input[name=password]').first().press('Enter');
  await p.waitForURL(base+'/#settings',{timeout:12000});
  await p.locator('.quick').getByText('选择 AI 服务').waitFor({timeout:12000});
  await p.goto(base+'/#deployment');
  await p.reload();
  const ops=p.locator('.ops');
  await ops.getByText('已有同名课程').first().waitFor({timeout:12000});
  const url=base+'/api/v1/admin/deployment';
  const summary=await (await p.request.get(url)).json();
  assert.equal(summary.courses.length,2);
  assert.equal(summary.samples.reduce((n,x)=>n+x.videos,0),25);
  assert.ok(summary.models.every(m=>m.ready));
  for(const name of ['模型资源','备份与恢复','运行检查']){
    await ops.getByText(name,{exact:true}).click();
    await p.setViewportSize({width:390,height:850});
    assert.ok(await ops.evaluate(n=>n.scrollWidth<=n.clientWidth+1),name);
  }
  await ops.getByText('本机自检',{exact:true}).click();
  await ops.getByText(/^Python 3/).waitFor({timeout:10000});
  await p.setViewportSize({width:1280,height:850});
  await ops.getByText('备份与恢复',{exact:true}).click();
  await ops.getByText('立即备份').click();
  await ops.getByText('备份已保存。').waitFor({timeout:10000});
  const backup=(await (await p.request.get(url)).json()).backups[0];
  assert.ok((await p.request.post(url+'/backups/'+backup.id+'/verify')).ok());
  console.log('PASS 2 samples, 25 videos, model status, diagnostics, mobile tabs, backup and verification');
  await p.goto(base+'/#settings');
  await p.reload();
  const quick=p.locator('.quick');
  await quick.getByText('紧急暂停云端请求').click();
  await quick.getByText('恢复云端请求').click();
  await quick.getByText('紧急暂停云端请求').waitFor();
  await quick.getByRole('button',{name:/本地 AI/}).click();
  started=true;
  await quick.getByText('启动并测试本地 AI').click();
  await quick.getByText(/回答和出题测试通过/).waitFor({timeout:80000});
  await p.setViewportSize({width:390,height:850});
  assert.ok(await quick.evaluate(n=>n.scrollWidth<=n.clientWidth+1),'quick mobile');
  await p.setViewportSize({width:1280,height:850});
  console.log('PASS first-login guide, pause/resume, real local quick registration, review gate, mobile');
  await p.reload();
  await p.locator('.quick-advanced>summary').click();
  const panel=p.locator('.ai-deploy');
  await panel.getByRole('button',{name:/本机 Ollama/}).click();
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
  assert.ok(state.usage[0].requests>=4);
  const model=url+'/models/whisper-tiny';
  const zip=await p.request.get(model+'/export');
  assert.ok(zip.ok());
  assert.ok((await p.request.delete(model)).ok());
  const imported=await p.request.post(model+'/import',{multipart:{file:{
    name:'speech.zip',mimeType:'application/zip',buffer:await zip.body()
  }}});
  assert.ok(imported.ok(),String(imported.status()));
  assert.equal((await imported.json()).ready,true);
  assert.ok((await p.request.post(url+'/backups/'+backup.id+'/restore')).ok());
  assert.equal((await (await p.request.get(url)).json()).pending,true);
  console.log('PASS Whisper ZIP roundtrip and staged restore');
  assert.deepEqual(errors,[]);
  console.log('PASS first-run, login, local AI, evaluation, quality gate, policy, mobile');
} catch(e) {
  console.log('page',p.url().split('#')[0],(await p.locator('.quick [role=alert],.ai-deploy [role=status],#message').allTextContents()).slice(0,2),errors);
  throw e;
} finally {
  if(started)await p.request.post(base+'/api/v1/admin/ai/local/stop').catch(()=>{});
  await browser.close();
}
