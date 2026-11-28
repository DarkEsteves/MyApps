// WatCher plugin — extraido do onixprotect_gui.py (Fase 2: Sistema de plugins)
async function watcherOn(){const iv=document.getElementById('interval').value;await api('/api/watcher/start','POST',{interval:parseInt(iv)});setTimeout(pollStatus,300)}
async function watcherOff(){await api('/api/watcher/stop','POST');updateStatus(false,'watcher')}
async function updateInterval(){
 const iv=parseInt(document.getElementById('interval').value);
 await api('/api/interval','POST',{interval:iv});
 if(watcherRunning){
  addLine('SYSTEM',_t('sys_reiniciar_intervalo'),_now());
  await api('/api/watcher/stop','POST');
  await api('/api/watcher/start','POST',{interval:iv});
  setTimeout(pollStatus,300);
 }
}
function openLogs(){api('/api/open-logs','POST')}
async function openReports(){const r=await api('/api/open-reports','POST');if(r&&r.ok===false)alert('Erro: '+r.error)}
async function onAutokillChange(checked){
 if(checked && !confirm('Tens a certeza?\n\nO WatCher vai poder terminar processos automaticamente sem perguntar, quando confirmar uma ligação a webhook Discord.\n\nHá risco de falso positivo — pode fechar um processo legítimo por engano.')){
  document.getElementById('opt-autokill').checked=false;
  return;
 }
 await toggleSetting('watcher_autokill',checked);
 if(watcherRunning){
  addLine('SYSTEM',_t('sys_reiniciar_definicao'),_now());
  const iv=parseInt(document.getElementById('interval').value);
  await api('/api/watcher/stop','POST');
  await api('/api/watcher/start','POST',{interval:iv});
  setTimeout(pollStatus,300);
 }
}
async function onContinuousChange(checked){
 await toggleSetting('watcher_continuous',checked);
 _applyContinuousUI(checked);
 if(watcherRunning){
  addLine('SYSTEM',_t('sys_reiniciar_modo'),_now());
  const iv=parseInt(document.getElementById('interval').value);
  await api('/api/watcher/stop','POST');
  await api('/api/watcher/start','POST',{interval:iv});
  setTimeout(pollStatus,300);
 }
}
function _applyContinuousUI(checked){
 const el=document.getElementById('interval');
 if(el){
  el.disabled=checked;
  const row=el.closest('.setting-row');
  if(row)row.classList.toggle('row-disabled',checked);
 }
}
const REPORT_SUB_TOGGLES=['opt-save-report','opt-report-summary','opt-report-top','opt-report-only-alerts','opt-report-details','opt-report-all-reasons'];
function _applySaveEverythingUI(checked){
 REPORT_SUB_TOGGLES.forEach(id=>{
  const el=document.getElementById(id);
  if(!el)return;
  el.disabled=checked;
  const row=el.closest('.setting-row');
  if(row)row.classList.toggle('row-disabled',checked);
 });
}
async function onSaveEverythingChange(checked){
 await toggleSetting('report_save_everything',checked);
 _applySaveEverythingUI(checked);
 if(watcherRunning){
  addLine('SYSTEM',_t('sys_reiniciar_definicao'),_now());
  const iv=parseInt(document.getElementById('interval').value);
  await api('/api/watcher/stop','POST');
  await api('/api/watcher/start','POST',{interval:iv});
  setTimeout(pollStatus,300);
 }
}
async function onSaveReportChange(checked){
 await toggleSetting('watcher_save_report',checked);
 if(watcherRunning){
  addLine('SYSTEM',_t('sys_reiniciar_definicao'),_now());
  const iv=parseInt(document.getElementById('interval').value);
  await api('/api/watcher/stop','POST');
  await api('/api/watcher/start','POST',{interval:iv});
  setTimeout(pollStatus,300);
 }
}
async function openWatcherSettings(){
 document.getElementById('watcher-settings-modal').classList.add('show');
 const s=await api('/api/settings');
 document.getElementById('opt-auto-watcher').checked=s.auto_watcher;
 document.getElementById('opt-continuous').checked=s.watcher_continuous;
 document.getElementById('opt-autokill').checked=s.watcher_autokill;
 if(s.watcher_interval)document.getElementById('interval').value=s.watcher_interval;
 document.getElementById('opt-save-everything').checked=s.report_save_everything;
 document.getElementById('opt-save-report').checked=s.watcher_save_report;
 document.getElementById('opt-report-summary').checked=s.report_include_summary;
 document.getElementById('opt-report-top').checked=s.report_include_top;
 document.getElementById('opt-report-only-alerts').checked=s.report_only_if_alerts;
 document.getElementById('opt-report-details').checked=s.report_include_details;
 document.getElementById('opt-report-all-reasons').checked=s.report_all_reasons;
 document.getElementById('opt-tray-ignore-watcher').checked=s.tray_ignore_watcher;
 _applySaveEverythingUI(s.report_save_everything);
 _applyContinuousUI(s.watcher_continuous);
}
function closeWatcherSettings(){document.getElementById('watcher-settings-modal').classList.remove('show')}
document.getElementById('watcher-settings-modal').addEventListener('click',function(e){if(e.target===this)closeWatcherSettings()});
(async function(){
 try{ const s=await api('/api/settings'); if(s.watcher_interval)document.getElementById('interval').value=s.watcher_interval; }catch(e){}
})();
