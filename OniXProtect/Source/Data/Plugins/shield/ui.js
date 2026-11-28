// ShielD plugin — extraido do onixprotect_gui.py (Fase 2: Sistema de plugins)
async function shieldOn(){await api('/api/shield/start','POST');setTimeout(pollStatus,300)}
async function shieldOff(){await api('/api/shield/stop','POST');updateStatus(false,'shield')}
function updateLockdownStatus(active){
 const s=document.getElementById('lockdown-status'),l=document.getElementById('lockdown-label');
 if(active){s.className='status on';l.textContent=_t('status_on')}
 else{s.className='status off';l.textContent=_t('status_off')}
 document.getElementById('opt-lockdown').checked=active;
}
async function onLockdownChange(checked){
 if(checked && !confirm('ATENÇÃO: isto vai bloquear o acesso aos ficheiros de tokens do Discord a TUDO, incluindo o próprio Discord — o Discord pode deixar de funcionar corretamente enquanto isto estiver ativo.\n\nUsa isto só como bloqueio de emergência.\n\nTens a certeza que queres ativar?')){
  document.getElementById('opt-lockdown').checked=false;
  return;
 }
 const r=await api('/api/lockdown','POST',{enable:checked});
 if(!r.ok){
  alert('Falha: '+(r.output||'erro desconhecido'));
  updateLockdownStatus(!checked);
  return;
 }
 updateLockdownStatus(checked);
}
async function openShieldSettings(){
 document.getElementById('shield-settings-modal').classList.add('show');
 const s=await api('/api/settings');
 document.getElementById('opt-auto-shield').checked=s.auto_shield;
 const lk=await api('/api/lockdown');
 updateLockdownStatus(lk.active);
}
function closeShieldSettings(){document.getElementById('shield-settings-modal').classList.remove('show')}
document.getElementById('shield-settings-modal').addEventListener('click',function(e){if(e.target===this)closeShieldSettings()});
(async function(){
 try{ const r=await api('/api/lockdown'); updateLockdownStatus(r.active); }catch(e){}
})();
