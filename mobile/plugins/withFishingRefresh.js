const fs=require('node:fs');
const path=require('node:path');
const {withMainApplication,withDangerousMod}=require('expo/config-plugins');
const marker='add(com.mtunz.web.FishingRefreshPackage())';
function registerPackage(source){
 if(source.includes(marker))return source;
 const anchor=/PackageList\(this\)\.packages\.apply\s*\{/;
 if(!anchor.test(source))throw Error('Fishing refresh: unexpected Expo MainApplication template');
 return source.replace(anchor,m=>m+'\n          '+marker);
}
module.exports=function withFishingRefresh(config){
 config=withMainApplication(config,c=>{if(c.modResults.language!=='kt')throw Error('Fishing refresh requires Kotlin Expo MainApplication');c.modResults.contents=registerPackage(c.modResults.contents);return c;});
 return withDangerousMod(config,['android',async c=>{
  if(c.android?.package!=='com.mtunz.web')throw Error('Fishing refresh package mismatch');
  const dir=path.join(c.modRequest.platformProjectRoot,'app/src/main/java/com/mtunz/web');
  fs.mkdirSync(dir,{recursive:true});
  for(const name of ['FishingRefreshModule.java','FishingRefreshPackage.java'])
   fs.copyFileSync(path.join(__dirname,name),path.join(dir,name));
  return c;
 }]);
};
module.exports.registerPackage=registerPackage;
