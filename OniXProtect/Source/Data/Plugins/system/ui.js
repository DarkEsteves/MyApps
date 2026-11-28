// SISTEMA plugin — extraido do onixprotect_gui.py (Fase 1: Sistema de plugins)
async function loadHardwareSpecs(){
 try{
  const hw=await api('/api/hardware');
  document.getElementById('hw-user').textContent=(hw.user||'—')+(hw.computer?' ('+hw.computer+')':'');
  document.getElementById('hw-windows').textContent=hw.windows||'—';
  document.getElementById('hw-cpu').textContent=hw.cpu||'—';
  document.getElementById('hw-cores').textContent=hw.cpu_cores||'—';
  document.getElementById('hw-ram').textContent=hw.ram||'—';
  const gpuWrap=document.getElementById('hw-gpus');
  gpuWrap.innerHTML='';
  let vramTotalTxt='—';
  (hw.gpus||[]).forEach((g,i)=>{
   const row=document.createElement('div');row.className='hw-row-icon';
   row.innerHTML='<svg class="hw-icon" viewBox="0 0 26 26"><rect x="2" y="6" width="22" height="14" rx="2" fill="var(--warn)"/><circle cx="13" cy="13" r="5" fill="none" stroke="var(--bg)" stroke-width="2"/><circle cx="13" cy="13" r="1.5" fill="var(--bg)"/></svg><div class="hw-row-text"></div>';
   const textWrap=row.querySelector('.hw-row-text');
   const k=document.createElement('span');k.className='hw-key';k.textContent=_t('hw_gpu');
   const v=document.createElement('span');v.className='hw-val';v.title=g.name;v.textContent=g.name;
   textWrap.appendChild(k);textWrap.appendChild(v);
   if(i===0){
    const live=document.createElement('span');live.className='hw-val-live';live.id='stat-gpu';
    textWrap.appendChild(live);
   }
   gpuWrap.appendChild(row);
   if(g.vram&&g.vram!=='?')vramTotalTxt=g.vram;
  });
  document.getElementById('hw-vram-total').textContent=vramTotalTxt;
 }catch(ex){}
}
const HISTORY_MAX=12; // ~30s a 2.5s/amostra, como no grafico de rede do Windows
const statsHistory={cpu:[],ram:[],gpu:[],vram:[],down:[],up:[]};
function _pushHist(key,val){
 const arr=statsHistory[key];
 arr.push(val);
 if(arr.length>HISTORY_MAX)arr.shift();
}
async function loadRealtimeStats(){
 try{
  const s=await api('/api/stats');
  const na=_t('stats_unavailable');
  const setLive=(id,txt)=>{const el=document.getElementById(id);if(el)el.textContent=txt;};
  setLive('stat-cpu',(s.cpu_percent!=null)?s.cpu_percent.toFixed(0)+'%':na);
  setLive('stat-ram',(s.ram_percent!=null)?s.ram_percent.toFixed(0)+'% em uso':na);
  setLive('stat-gpu',(s.gpu_percent!=null)?s.gpu_percent.toFixed(0)+'%':na);
  setLive('stat-vram',(s.vram_used_gb!=null)?s.vram_used_gb.toFixed(1)+' GB em uso':na);
  document.getElementById('stat-down').textContent=(s.net_down_kbps!=null)?_fmtKbps(s.net_down_kbps):na;
  document.getElementById('stat-up').textContent=(s.net_up_kbps!=null)?_fmtKbps(s.net_up_kbps):na;

  const vramPct=(s.vram_used_gb!=null && s.vram_total_gb)?(s.vram_used_gb/s.vram_total_gb*100):null;
  _pushHist('cpu',s.cpu_percent);
  _pushHist('ram',s.ram_percent);
  _pushHist('gpu',s.gpu_percent);
  _pushHist('vram',vramPct);
  _pushHist('down',s.net_down_kbps);
  _pushHist('up',s.net_up_kbps);

  _drawChart('chart-usage',[
   {data:statsHistory.cpu,color:'var(--accent)'},
   {data:statsHistory.ram,color:'var(--blue)'},
   {data:statsHistory.gpu,color:'var(--warn)'},
   {data:statsHistory.vram,color:'var(--danger)'},
  ],100);
  _drawStatsLine('chart-usage-stats',[].concat(statsHistory.cpu,statsHistory.ram,statsHistory.gpu,statsHistory.vram),'%');

  const netAll=[].concat(statsHistory.down,statsHistory.up).filter(v=>v!=null);
  const netMax=netAll.length?Math.max(100,...netAll):100;
  _drawChart('chart-net',[
   {data:statsHistory.down,color:'var(--blue)'},
   {data:statsHistory.up,color:'var(--accent)'},
  ],netMax);
  _drawNetStatsLine('chart-net-stats',netAll);
 }catch(ex){}
}
function _fmtKbps(k){
 return k>=1024?(k/1024).toFixed(1)+' MB/s':k.toFixed(0)+' KB/s';
}
function _drawChart(svgId,series,maxY){
 const svg=document.getElementById(svgId);
 if(!svg)return;
 const w=220,h=60;
 svg.innerHTML='';
 const n=HISTORY_MAX;
 series.forEach(s=>{
  const vals=s.data;
  if(!vals.some(v=>v!=null))return; // nada para desenhar (metrica indisponivel)
  const pad=n-vals.length; // amostras ainda por preencher no arranque
  const pts=[];
  vals.forEach((v,i)=>{
   if(v==null)return;
   const idx=pad+i;
   const x=(idx/(n-1))*w;
   const y=h-(Math.min(v,maxY)/maxY)*h;
   pts.push(x.toFixed(1)+','+y.toFixed(1));
  });
  if(pts.length<2)return;
  const poly=document.createElementNS('http://www.w3.org/2000/svg','polyline');
  poly.setAttribute('points',pts.join(' '));
  poly.setAttribute('fill','none');
  poly.setAttribute('stroke',s.color);
  poly.setAttribute('stroke-width','1.6');
  poly.setAttribute('stroke-linejoin','round');
  poly.setAttribute('stroke-linecap','round');
  svg.appendChild(poly);
 });
}
function _drawStatsLine(elId,vals){
 const el=document.getElementById(elId);
 if(!el)return;
 const nums=vals.filter(v=>v!=null);
 if(!nums.length){el.textContent='';return;}
 const max=Math.max(...nums),min=Math.min(...nums),avg=nums.reduce((a,b)=>a+b,0)/nums.length;
 el.textContent=_t('chart_max')+' '+max.toFixed(0)+'%  '+_t('chart_min')+' '+min.toFixed(0)+'%  '+_t('chart_avg')+' '+avg.toFixed(0)+'%';
}
function _drawNetStatsLine(elId,nums){
 const el=document.getElementById(elId);
 if(!el)return;
 if(!nums.length){el.textContent='';return;}
 const max=Math.max(...nums),min=Math.min(...nums),avg=nums.reduce((a,b)=>a+b,0)/nums.length;
 el.textContent=_t('chart_max')+' '+_fmtKbps(max)+'  '+_t('chart_min')+' '+_fmtKbps(min)+'  '+_t('chart_avg')+' '+_fmtKbps(avg);
}
function onChartTransparentChange(checked){
 toggleSetting('chart_transparent_bg',checked);
 document.getElementById('chart-usage').classList.toggle('transparent-bg',checked);
 document.getElementById('chart-net').classList.toggle('transparent-bg',checked);
}
function openSistemaSettings(){
 document.getElementById('sistema-settings-modal').classList.add('show');
 document.getElementById('opt-chart-transparent').checked=document.getElementById('chart-usage').classList.contains('transparent-bg');
}
function closeSistemaSettings(){document.getElementById('sistema-settings-modal').classList.remove('show')}
(async function(){
 try{
  const s=await api('/api/settings');
  const t=document.getElementById('opt-chart-transparent');
  if(t)t.checked=!!s.chart_transparent_bg;
  if(s.chart_transparent_bg){
   document.getElementById('chart-usage').classList.add('transparent-bg');
   document.getElementById('chart-net').classList.add('transparent-bg');
  }
 }catch(ex){}
 await loadHardwareSpecs();
 loadRealtimeStats();
 setInterval(loadRealtimeStats,2500);
})();
