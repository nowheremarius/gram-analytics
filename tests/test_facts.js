'use strict';
const fs=require('node:fs'), vm=require('node:vm'), assert=require('node:assert/strict');
const src=fs.readFileSync('src/web/beta4facts.js','utf8');
vm.runInNewContext(src+`
assert.equal(factPairs.length*2,50);
for(let lang of ['ru','en']){
 globalThis.T=(ru,en)=>lang==='ru'?ru:en;
 const all=new Set();
 for(const r of factPairs) {
   const test=(n,v)=>factSelect({[r.id]:{n,v}}).map(x=>x.text);
   assert.equal(test(r.min-1,r.high).length,0);
   const high=test(r.min,r.high),low=test(r.min,r.low);
   assert.equal(high.length,1);assert.equal(low.length,1);
   assert.equal(test(r.min,(r.high+r.low)/2).length,0);
   all.add(high[0]);all.add(low[0]);
 }
 assert.equal(all.size,50);
}
globalThis.fmt=x=>String(x);
const daily={};
for(let i=0;i<60;i++){const d=new Date(Date.UTC(2024,0,1+i)).toISOString().slice(0,10);daily[d]=i>=30?[2,6]:[1,2]}
const data={hi:'2024-03-01',lo:'2024-01-01',days:61,daily,total:330,sent:240,types:{},rows:[],streak:60,hours:Array(24).fill(1)};
assert.equal(factMetrics(data,{}).volume.v,8/3);
assert.equal(factMetrics({...data,lo:'2024-01-02',days:60},{}).volume,undefined);
const previous={first:'2023-12-01',last:'2023-12-30',messages:120,texts:90,chars:900,voices:20,media:30,late:20,weekend:30,starts:[10,10],replyCount:15,replySeconds:150,returns:2};
const current={...previous,first:'2023-12-31',last:'2024-01-29',chars:1800,voices:50,media:60,late:40,weekend:60,starts:[4,16],replySeconds:300,returns:4};
assert.equal(comparisonFacts([previous,current]).length,8);
assert.ok(comparisonFacts([previous,current]).every(x=>x.id.endsWith('-high')));
assert.ok(comparisonFacts([current,previous]).every(x=>x.id.endsWith('-low')));
assert.deepEqual(comparisonFacts([previous,previous]),[]);
assert.deepEqual(comparisonFacts([previous]),[]);
`,{assert});
