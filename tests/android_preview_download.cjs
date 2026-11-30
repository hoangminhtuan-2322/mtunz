'use strict';
const fs=require('node:fs');
const assert=require('node:assert/strict');
const vm=require('node:vm');
const src=fs.readFileSync('static/app.js','utf8');
const floor=JSON.parse(fs.readFileSync('static/android-release-floor.json','utf8'));
const start=src.indexOf('function validAndroidRelease(');
const end=src.indexOf('// ==== Centralized interactions',start);
assert(start>=0&&end>start);
assert(!src.slice(start,end).includes('android-preview-v1.1.0'));
function release(code){
 const tag='android-v1.0.0-code'+code,name='mtunz-android-v1.0.0-code'+code+'.apk';
 return {tag_name:tag,draft:false,prerelease:false,published_at:'2026-11-25T00:00:00Z',assets:[{name,state:'uploaded',size:12345,browser_download_url:'https://github.com/hoangminhtuan-2322/mtunz/releases/download/'+tag+'/'+name}]};
}
async function check(server,rows,expected,stale=false,local=floor){
 let shown,download;
 const ctx={api:async path=>{
   const result=path==='/api/mobile/release'?server:local;
   if(result instanceof Error)throw result;
   return result;
  },
  fetch:async()=>{if(rows instanceof Error)throw rows;return {ok:true,json:async()=>rows};},
  AbortController,setTimeout,clearTimeout,modal:v=>{shown=v;},esc:String,window:{location:{assign:u=>{download=u;}}}};
 vm.createContext(ctx);
 await vm.runInContext(src.slice(start,end)+'\nshowAndroidDownload()',ctx);
 assert.equal(shown.confirm,expected.version_code?'Tải APK':'Mở trang phát hành');
 if(expected.version_code)assert(shown.content.includes('Build '+expected.version_code));
 shown.handler();assert.equal(download,expected.download_url);
 if(stale)assert(shown.content.includes('chưa kiểm tra được bản mới hơn'));
}
(async()=>{
 await check(new Error('offline'),new Error('rate limited'),floor,true);
 await check({available:false},[],floor,true);
 const current=floor.version_code;
 assert(Number.isSafeInteger(current)&&current>2&&current<2099999990);
 const newer=release(current+1);
 const old=release(current-1);
 const oldServer={...floor,stale:true,version_code:current-1,download_url:old.assets[0].browser_download_url};
 await check(oldServer,[newer,release(current)],{version_code:current+1,download_url:newer.assets[0].browser_download_url});
 await check(floor,[old,release(current-2)],floor);
 await check(floor,[{...release(current+2),prerelease:true},{...release(current+3),draft:true}],floor);
 const invalid=release(current+4);invalid.assets[0].browser_download_url='https://example.com/evil.apk';
 await check({available:false},[invalid],floor,true);
 await check(new Error('offline'),[],{download_url:'https://github.com/hoangminhtuan-2322/mtunz/releases'},false,new Error('static unavailable'));
 console.log('Verified stable fallback, direct public catalog, monotonic build and hostile URL tests: PASS');
})().catch(e=>{console.error(e);process.exitCode=1;});
