'use strict';
function fishingPhase(data,now){
  if(!data?.cast||now>data.cast.expires_at)return 'idle';
  if(data.cast.stage==='fight')return now<data.cast.bite_at?'fight_wait':'fight_pull';
  return now<data.cast.bite_at?'wait':'bite';
}
function fishingMoveAllowed(cast,phase,move){
  if(cast?.stage!=='fight')return false;
  if(move==='power')return phase==='fight_pull'&&cast.can_power===true;
  if(move==='slack')return (phase==='fight_wait'||phase==='fight_pull')&&cast.can_slacken===true;
  return false;
}
module.exports={fishingPhase,fishingMoveAllowed};
