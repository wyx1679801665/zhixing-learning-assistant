import { chromium } from 'playwright';
import fs from 'node:fs';
const videos = JSON.parse(
  fs.readFileSync(new URL('../../scripts/course_videos.json', import.meta.url), 'utf8'),
);
const b = await chromium.launch({ channel: process.env.OFFERINGS_BROWSER || 'msedge' });
const p = await b.newPage();
const seen = new Set();
let failed = 0;
try {
  await p.route('http://127.0.0.1:9891/', (r) =>
    r.fulfill({ contentType: 'text/html', body: '<main></main>' }),
  );
  await p.goto('http://127.0.0.1:9891/');
  for (const v of Object.values(videos).flat(2)) {
    if (seen.has(v.source_url)) continue;
    seen.add(v.source_url);
    const u = new URL(v.source_url);
    const url =
      'https://player.bilibili.com/player.html?bvid=' +
      u.pathname.split('/')[2] +
      '&page=' +
      u.searchParams.get('p') +
      '&autoplay=0';
    await p.evaluate((url) => {
      const f = document.createElement('iframe');
      f.width = '800';
      f.height = '480';
      f.src = url;
      document.querySelector('main').replaceChildren(f);
    }, url);
    try {
      const el = p.frameLocator('iframe').locator('video').first();
      await el.evaluate(
        (v) => {
          v.muted = true;
          void v.play();
        },
        {},
        { timeout: 12000 },
      );
      let info = [];
      for (let i = 0; i < 20; i++) {
        await p.waitForTimeout(500);
        info = await el.evaluate(
          (v) => [v.videoWidth, v.duration, v.currentTime],
          {},
          { timeout: 4000 },
        );
        if (info[0] > 0 && info[2] > 1) break;
      }
      if (!(info[0] > 0 && info[2] > 1 && Math.abs(info[1] - v.duration_seconds) < 3))
        throw Error(JSON.stringify(info));
      console.log('PASS', v.source_url, ...info);
    } catch (e) {
      failed++;
      console.log('FAIL', v.source_url, e.message.slice(0, 100));
    }
  }
} finally {
  await b.close();
}
console.log('total', seen.size, 'failed', failed);
process.exitCode = failed ? 1 : 0;
