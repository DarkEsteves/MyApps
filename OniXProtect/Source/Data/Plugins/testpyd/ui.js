// TEST PYD — plugin de teste para validar .pyd / .py loading
async function openTestpydModal(){
  document.getElementById('testpyd-modal').classList.add('show');
  // Carrega a versão ao abrir
  await testpydVersion();
}
function closeTestpydModal(){document.getElementById('testpyd-modal').classList.remove('show')}

async function testpydPing(){
  try{
    const r = await api('/api/testpyd/ping');
    document.getElementById('testpyd-result').textContent = JSON.stringify(r, null, 2);
    if(r.backend) document.getElementById('testpyd-backend').textContent = r.backend;
  }catch(e){document.getElementById('testpyd-result').textContent = 'ERRO: '+e.message}
}

async function testpydVersion(){
  try{
    const r = await api('/api/testpyd/version');
    document.getElementById('testpyd-result').textContent = JSON.stringify(r, null, 2);
    if(r.backend) document.getElementById('testpyd-backend').textContent = r.backend;
    if(r.version) document.getElementById('testpyd-version').textContent = r.version;
  }catch(e){document.getElementById('testpyd-result').textContent = 'ERRO: '+e.message}
}

async function testpydEcho(){
  try{
    const r = await api('/api/testpyd/echo', {foo: 'bar', n: 42, when: new Date().toISOString()});
    document.getElementById('testpyd-result').textContent = JSON.stringify(r, null, 2);
  }catch(e){document.getElementById('testpyd-result').textContent = 'ERRO: '+e.message}
}

// Auto-load no arranque
(async function(){
  try{
    const r = await api('/api/testpyd/version');
    if(r.backend) document.getElementById('testpyd-backend').textContent = r.backend;
    if(r.version) document.getElementById('testpyd-version').textContent = r.version;
  }catch(e){}
})();