const fs = require('node:fs');
const wrap = require('../assets/js/markets-brief.js');
const lang = process.argv[2];
async function capture() {
  const response = await fetch('https://www.mahayanacap.com/api/brief?lang=' + lang + '&fresh=1', {signal: AbortSignal.timeout(60000)});
  if (!response.ok) throw Error(response.status);
  const data = await response.json();
  const date = new Date(Date.now()+8*3600000).toISOString().slice(0,10);
  if (data.edition.date !== date || data.lang !== lang || !data.quotes.some(q=>q.symbol==='^GSPC')) throw Error('Missing or stale brief');
  data.article = wrap(Object.fromEntries(data.quotes.map(q=>[q.symbol,q])));
  const dir = 'issues/' + date.slice(0,7);
  fs.mkdirSync(dir,{recursive:true});
  fs.writeFileSync(dir+'/'+date+'-'+lang+'.json',JSON.stringify(data)+'\n');
  console.log(date,lang,data.article.headline);
}
capture().catch(error=>{ console.error(error); process.exitCode=1; });
