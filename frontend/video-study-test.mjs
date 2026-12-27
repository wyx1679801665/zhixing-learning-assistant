import {build} from 'vite';
import {chromium} from 'playwright';
import assert from 'node:assert/strict';

const entry=process.cwd().replaceAll('\\','/')+'/online-test-entry.tsx';
const source=`
import {createRoot} from 'react-dom/client';
import {VideoStudy} from './src/VideoStudy';
const root=createRoot(document.body.appendChild(document.createElement('div')));
window.show=id=>root.render(<VideoStudy key={id} courseId={id} links={[]} name="C语言" student ready
 chapters={[{id:'a',title:'A',skill_ids:['x']},{id:'b',title:'B',skill_ids:['y']}]}
 skills={[{id:'x',name:'X'},{id:'y',name:'Y'}]} available={[{id:'x'}]} onPractice={ids=>window.chosen=ids}/>);
window.show('public-C01');`;
const js=await build({plugins:[{name:'test-entry',resolveId:id=>id===entry?entry:null,load:id=>id===entry?source:null}],
 build:{write:false,rollupOptions:{input:entry}}});
const browser=await chromium.launch({channel:'msedge',headless:true});
try{
 const page=await browser.newPage();
 page.setDefaultTimeout(4000);
 let user='test-one';
 const unexpected=[];
 const chunks=[];
 await page.route('**/*',r=>{
   const url=r.request().url();
   if(url.startsWith('https://www.icourse163.org/course/'))return r.fulfill({contentType:'text/html',body:'<body>Mock</body>'});
   if(url==='http://localhost/')return r.fulfill({contentType:'text/html',body:'<body><script type="module" src="/'+js.output.find(x=>x.isEntry).fileName+'"></script></body>'});
   const chunk=js.output.find(x=>x.type==='chunk'&&url==='http://localhost/'+x.fileName);
   if(chunk){chunks.push(chunk.fileName);return r.fulfill({contentType:'text/javascript',body:chunk.code})}
   if(url==='http://localhost/api/v1/auth/me')return r.fulfill({json:{id:user}});
   unexpected.push(url);return r.abort();
 });
 await page.goto('http://localhost/');
 await page.locator('summary').waitFor();
 assert.equal(chunks.length,1);

 await page.locator('summary').click();
 assert.equal(await page.locator('iframe').count(),0);
 await page.getByText('用本节知识点',{exact:false}).click();
 assert.deepEqual(await page.evaluate(()=>window.chosen),['x']);
 await page.locator('select').selectOption('b');
 assert.ok(await page.getByText('用本节知识点').isDisabled());
 await page.getByRole('button',{name:/在本页打开/}).first().click();
 await page.locator('iframe').waitFor();
 assert.ok((await page.locator('iframe').getAttribute('src')).startsWith('https://www.icourse163.org/course/'));
 await page.getByText('关闭课程窗口').click();
 for(const id of ['project-python-foundations',...Array.from({length:36},(_,i)=>'public-C'+String(i+1).padStart(2,'0'))]){
   await page.evaluate(id=>window.show(id),id);
   {
     await page.locator('details:not([open])').waitFor();
     await page.locator('summary').click();
   }
   await page.getByRole('button',{name:/在本页打开/}).first().waitFor();
   assert.equal(await page.locator('iframe').count(),0);
 }
 await page.evaluate(()=>window.show('unmapped'));
 await page.locator('details:not([open])').waitFor();
 await page.locator('summary').click();
 await page.getByText('在中国大学 MOOC 搜索本课程').waitFor();
 console.log('PASS video opt-in, chapter practice availability, MOOC search');
}finally{await browser.close()}
