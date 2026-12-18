/* Chinese workbench; raw field names and units are preserved in JSON exports. */
(() => {
  const $ = s => document.querySelector(s);
  const esc = v => String(v ?? '—').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const fmt = (v,d=3) => Number.isFinite(v) ? v.toFixed(d) : '—';
  const isNetwork = r => r?.model?.startsWith('stk-network-');
  const model=$('#model'), base={load,render,analysis,drawTrend};
  let defaults, support={}, chartMode='actual', lastAnalysis;
  const states={waiting:'等待接入',msg2:'等待接入响应',msg3:'发送接入请求',msg4:'等待竞争解决',connected:'已连接',handover:'切换中',penalty:'重试等待'};
  const events={SPATIAL_UPDATE:'更新卫星位置',SAT_SELECTED:'选择服务卫星',INITIAL_CONNECTED:'初始连接',SSB_SYNC:'同步成功',SSB_COLLISION:'同步受干扰',PREAMBLE_SUCCESS:'前导码成功',PREAMBLE_COLLISION:'前导码碰撞',ACCESS_RETRY_LIMIT:'达到重试上限',MSG2_RECEIVED:'收到接入响应',MSG3_SENT:'发送接入请求',ACCESS_COMPLETE:'随机接入完成',HANDOVER_START:'开始切换',HANDOVER_COMPLETE:'切换完成',HANDOVER_NO_COVERAGE:'切换失败：无覆盖',HANDOVER_NO_RESOURCE:'切换失败：资源不足',HANDOVER_ISL_FAILURE:'切换失败：星间信令',REACCESS_REQUEST_TIMEOUT:'恢复请求超时，300毫秒后重试',OFFLINE_QUEUE_DISCARDED:'按配置丢弃待发送数据',REACCESS_SELECTION_TIMEOUT:'选星超时，转普通接入',REACCESS_SELECTED:'掉线后重新选星',REACCESS_COMPLETE:'掉线后重新接入完成',RADIO_LINK_FAILURE:'无线链路掉线'};
  const groups=[
    ['01 · 仿真时间',true,[['time','仿真时长','s'],['step','卫星位置更新间隔','s'],['bhTime','跳波束周期','ms',1000],['UpdatePatternCycle','调度图案更新间隔','ms',1000]]],
    ['02 · 区域与终端',false,[['rangeOfInves.0.0','起始经度','°'],['rangeOfInves.0.1','结束经度','°'],['rangeOfInves.1.0','起始纬度','°'],['rangeOfInves.1.1','结束纬度','°'],['meanUserNum','人口密度 / 平方千米','人/km²'],['ifFixedUsrsNum','全球人数生成',[[1,'固定总量，随机分布'],[0,'泊松随机总量']]],['minElevation','最低可见仰角','°'],['SNRdB','接入与传输门限','dB'],['UserDistribution','用户分布',[['Uniform','区域均匀分布'],['Cluster','区域聚簇分布']]]]],
    ['03 · 调度与链路',false,[['BH_Method','跳波束调度',[[1,'随机调度'],[2,'需求优先'],[3,'空间分簇'],[4,'角度隔离'],[5,'PF 分级策略']]],['CapacitySimu','容量计算',[[1,'SNR · 不计干扰'],[2,'SINR · 计入干扰']]],['TSratio','业务 / 信号波位比',[[2,'2 倍'],[3,'3 倍'],[4,'4 倍']]],['ResourceReservation','预留调度位置','个'],['Isolation_Angle','波束隔离角','°'],['scenario','信道场景',[[0,'场景 0（原模型）'],[1,'场景 1（原模型）'],[2,'场景 2（原模型）']]]]],
    ['04 · 接入与切换',false,[['PCI_Allo','物理小区标识分配',[[0,'全部置零'],[1,'原方案 1'],[2,'原方案 2']]],['SSB_Allo','同步信号分组',[[0,'单组'],[1,'按轨道分组']]],['RA_Method','接入卫星选择',[[1,'距离优先'],[2,'剩余服务时间优先']]],['HO_Decide_Method','切换决策',[[1,'剩余服务时间优先'],[2,'距离优先'],[3,'原策略 3 · 部分移植']]],['IfGroupHandover','群组查询优化',[[0,'关闭'],[1,'开启']]],['IfHandoverOpt','切换时延优化',[[0,'关闭'],[1,'开启']]]]]
  ];
  const get=(o,p)=>p.split('.').reduce((v,k)=>v[k],o);
  const set=(o,p,v)=>{const ks=p.split('.'),k=ks.pop();ks.reduce((a,b)=>a[b],o)[k]=v;};
  const field=([key,label,unit,scale=1])=>`<label>${label}${Array.isArray(unit)?`<select data-key="${key}" aria-label="${label}">${unit.map(([v,t])=>`<option value="${v}">${t}</option>`).join('')}</select>`:`<div class="input-wrap"><input data-key="${key}" data-scale="${scale}" type="number" step="any" aria-label="${label}"><span>${unit}</span></div>`}</label>`;
  model.insertAdjacentHTML('afterbegin','<option value="network">Python 组网仿真 · 原工程迁移</option>');
  $('.preset').insertAdjacentHTML('beforeend',`<div id="network-settings" class="network-settings hidden">
    <p class="workflow-help">选场景 → 调参数 → 运行 → 查看结果与导出</p>
    <label>星历数据<select id="network-ephemeris" aria-label="星历数据"></select></label>
    <label>用户数量来源<select id="population-mode"><option value="explicit">指定区域人数</option><option value="density">按人口密度生成</option></select></label><p class="field-help">密度模式使用“区域与终端”中的人口密度。区域人数自动生成；超过500人会提示缩小区域，不会抽样替代。</p><div class="network-row"><label>区域用户数<div class="input-wrap"><input id="network-users" aria-label="区域用户数" type="number" min="1" max="500" value="30"><span>人</span></div></label><label>随机种子<div class="input-wrap"><input id="network-seed" aria-label="随机种子" type="number" min="0" max="999999" value="1"><span>复现</span></div></label></div>
    <label>初始连接方式<select id="network-access" aria-label="初始连接方式"><option value="scheduled">原初始化规则 · 调度覆盖后连接</option><option value="prach">冷启动示例 · 四步随机接入</option></select></label>
    <p class="field-help">原工程先连接初始图案覆盖的用户；冷启动用于观察同步、竞争和接入。</p>
    <div class="network-actions"><button id="network-sample" type="button" class="secondary" disabled>载入接入示例</button><button id="network-run" type="button" class="primary" disabled>运行仿真</button></div>
    <p id="network-estimate" class="field-help" aria-live="polite"></p><div id="network-error" role="alert" class="hidden"></div>
    ${groups.map(([title,open,fields])=>`<details ${open?'open':''}><summary>${title}<span>展开 / 收起</span></summary><div class="network-fields">${fields.map(field).join('')}</div></details>`).join('')}
    <label class="checkline"><input id="network-offline" type="checkbox"> 启用实验性掉线检测</label><details><summary>掉线恢复规则 · Python 修正版</summary><div class="network-fields"><label>选星等待上限 / ms<input id="recovery-selection" type="number" min="40" max="60000" value="500"></label><label>恢复请求上限 / ms<input id="recovery-request" type="number" min="40" max="60000" value="1000"></label><label>掉线时待发送数据<select id="recovery-queue"><option value="preserve">保留，恢复后继续发送</option><option value="discard">丢弃，单独统计损失</option></select></label></div><p>请求超时后等待300毫秒再按普通流程接入。超时以计算周期判断；实际处理时刻可能稍晚于截止时刻。</p></details>
    <details><summary>高级配置与生效范围</summary><p class="field-help">保留 72 个原字段。未接入的字段仅供追溯，修改后拒绝运行。星历间隔由文件确定。</p><textarea id="network-config" spellcheck="false" aria-label="原 MATLAB 配置 JSON"></textarea><button id="apply-json" class="secondary">应用 JSON 到表单</button><div id="config-support"></div></details></div>`);
  $('#trend').previousElementSibling.innerHTML='<h2>双向业务吞吐</h2><select id="network-chart" aria-label="趋势指标"><option value="actual">实际业务 · Mbps</option><option value="capacity">链路容量 · Mbps</option></select>';
  $('#network-chart').onchange=e=>{chartMode=e.target.value;drawTrend();};
  $('#heading').textContent='卫星通信仿真工作台';
  $('.heading p').textContent='配置区域与调度，运行 Python 计算，追溯每一次接入与传输。';
  function readJSON(){try{return JSON.parse($('#network-config').value);}catch{throw Error('高级配置 JSON 格式错误，请修正后应用。');}}
  function writeConfig(c){
    $('#network-config').value=JSON.stringify(c,null,2);
    document.querySelectorAll('[data-key]').forEach(el=>{const v=get(c,el.dataset.key);el.value=typeof v==='number'?v*Number(el.dataset.scale||1):v;});estimate();
  }
  function showError(message=''){$('#network-error').textContent=message;$('#network-error').classList.toggle('hidden',!message);}
  function estimate(){try{const c=readJSON(),count=Math.ceil(c.time/c.step)*Math.ceil(c.step/c.bhTime);$('#network-estimate').textContent=`${count} 个计算周期 · 按原循环取整，结束于 ${fmt(count*c.bhTime,2)} s。`;}catch{$('#network-estimate').textContent='配置尚未就绪';}}
  $('#network-settings').addEventListener('input',e=>{
    if(!e.target.dataset.key)return;
    try{const c=readJSON(),el=e.target,key=el.dataset.key;set(c,key,typeof get(defaults,key)==='string'?el.value:Number(el.value)/Number(el.dataset.scale||1));$('#network-config').value=JSON.stringify(c,null,2);estimate();}catch(err){showError(err.message);}
  });
  $('#apply-json').onclick=()=>{try{const c=readJSON();for(const k of Object.keys(defaults))if(!(k in c))throw Error('缺少原字段：'+k);writeConfig(c);showError();toast('高级配置已同步到表单');}catch(err){showError(err.message);}};
  function sync(){
    const active=model.value==='network';$('#network-settings').classList.toggle('hidden',!active);$('#config').classList.toggle('hidden',active);$('#sample').classList.toggle('hidden',active);$('#source-options').classList.toggle('hidden',active||model.value!=='stk-link');$('#preset').classList.toggle('hidden',active);$('#preset').previousElementSibling?.classList.toggle('hidden',active);$('#preset').disabled=active||model.value==='stk-link';
    if(!result&&active){
      $('.note').textContent='使用原 STK 星历和 Python 组网引擎。运行场景后查看容量、实际业务吞吐和协议事件。迁移进度可在左侧验收清单查询。';
      const cards=document.querySelectorAll('#metrics .metric');
      cards[1].querySelector('p').textContent='协议连接状态';
      cards[2].querySelector('label').textContent='实际下行业务吞吐';cards[2].querySelector('p').textContent='队列实际发送速率';
      cards[3].querySelector('label').textContent='实际上行业务吞吐';cards[3].querySelector('p').textContent='队列实际发送速率';cards[3].querySelector('strong').innerHTML='—<small>Mbps</small>';
      const captions=document.querySelectorAll('.visual-footer b');captions[0].textContent='STK 星历 / Python 几何';captions[1].textContent='跳波束调度 / 双向链路';
    }
  }
  model.addEventListener('change',sync);
  Promise.all([api('/api/network-defaults'),api('/api/catalog')]).then(([d,catalog])=>{
    defaults=d.config;support=d.configSupport||{};writeConfig(defaults);
    const usable=catalog.filter(x=>x.available&&x.interval_s!==null);$('#network-ephemeris').innerHTML=usable.map(x=>`<option value="${esc(x.file)}">${x.satellites} 星 · ${x.interval_s} s · ${esc(x.file)}</option>`).join('');$('#network-ephemeris').value=usable.find(x=>x.file==='168_1s_2h.mat')?.file||usable[0]?.file||'';
    $('#network-run').disabled=$('#network-sample').disabled=!usable.length;$('#config-support').innerHTML=table(['原字段','当前状态'],Object.entries(support).map(([k,v])=>[esc(k),esc(v.note)]));
  }).catch(err=>showError('配置加载失败：'+err.message));
  $('#network-sample').onclick=()=>{if(!defaults)return;writeConfig(defaults);$('#network-users').value=30;$('#population-mode').value='explicit';$('#network-seed').value=1;$('#network-access').value='prach';$('#network-offline').checked=false;$('#network-ephemeris').value='168_1s_2h.mat';showError();toast('已载入：168 星 / 30 用户 / 5 秒 / 四步接入。点击运行生成结果。');};
  $('#network-run').onclick=async()=>{
    stop();showError();$('#network-run').disabled=true;$('#network-run').textContent='正在计算…';$('#engine-status').textContent='计算中';
    try{const payload={config:readJSON(),ephemeris:$('#network-ephemeris').value,users:Number($('#network-users').value),populationMode:$('#population-mode').value,seed:Number($('#network-seed').value),initialAccess:$('#network-access').value,offlineEnabled:$('#network-offline').checked,recovery:{selectionTimeoutMs:Number($('#recovery-selection').value),requestTimeoutMs:Number($('#recovery-request').value),queuePolicy:$('#recovery-queue').value}};log('正在计算星历、调度、双向链路和协议事件…');
      const d=await api('/api/network',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});load(d);log(`已保存实验 ${d.id}：${d.frames.length} 周期，初始连接 ${d.stats.initialConnected||0} 人，完成随机接入 ${d.stats.accessCompleted} 人。`);toast('计算完成。可回放时间轴，或打开“结果分析”查看明细。');
    }catch(err){showError(err.message);log('计算未完成：'+err.message);$('#engine-status').textContent='请检查配置';}finally{$('#network-run').disabled=false;$('#network-run').textContent='运行仿真';}
  };
  load=d=>{base.load(d);lastAnalysis=null;if(isNetwork(d)){
    model.value='network';$('#network-ephemeris').value=d.request.ephemeris;writeConfig(d.originalConfig);$('#network-users').value=d.request.users;$('#population-mode').value=d.request.populationMode||'explicit';$('#network-seed').value=d.request.seed;$('#network-access').value=d.request.initialAccess;$('#network-offline').checked=d.request.offlineEnabled;$('#recovery-selection').value=d.request.recovery?.selectionTimeoutMs??500;$('#recovery-request').value=d.request.recovery?.requestTimeoutMs??1000;$('#recovery-queue').value=d.request.recovery?.queuePolicy??'preserve';
    index=d.frames.reduce((best,f,i,all)=>f.connected>all[best].connected||(f.connected===all[best].connected&&f.actualThroughput>all[best].actualThroughput)?i:best,0);$('#time').value=index;$('#engine-status').textContent='已完成';render();analysis();}sync();};
  render=()=>{base.render();if(!isNetwork(result))return;
    const f=result.frames[index],cards=document.querySelectorAll('#metrics .metric');cards[1].querySelector('p').textContent='完成协议连接或按原初始化连接';
    cards[2].querySelector('label').textContent='实际下行业务吞吐';cards[2].querySelector('strong').innerHTML=`${fmt(f.actualThroughput,2)}<small>Mbps</small>`;cards[2].querySelector('p').textContent=`链路容量 ${fmt(f.throughput,2)} Mbps · 受队列限制`;
    cards[3].querySelector('label').textContent='实际上行业务吞吐';cards[3].querySelector('strong').innerHTML=`${fmt(f.actualUpThroughput,2)}<small>Mbps</small>`;cards[3].querySelector('p').textContent=`链路容量 ${fmt(f.upThroughput,2)} Mbps`;
    $('#map-status').textContent=`${result.config.satellites} 颗卫星 · T + ${f.time} s`;const captions=document.querySelectorAll('.visual-footer b');captions[0].textContent='STK 星历 / Python 几何';captions[1].textContent='跳波束调度 / 双向链路';
    $('.note').textContent=`当前实验：${result.request.users} 用户 · ${result.request.initialAccess==='prach'?'四步随机接入':'原初始化连接规则'}。容量表示可承载速率，实际吞吐表示队列实际发送速率。采用 Python 修正规则，功能覆盖与验证范围见迁移清单。`;
  };
  drawTrend=()=>{
    if(!isNetwork(result))return base.drawTrend();const cv=canvas('#trend');if(!cv)return;
    const [ctx,w,h]=cv,frames=result.frames,keys=chartMode==='actual'?['actualThroughput','actualUpThroughput']:['throughput','upThroughput'];const max=Math.max(1,...frames.flatMap(f=>keys.map(k=>f[k]||0)))*1.12,left=48,right=w-18,top=30,bottom=h-28,end=frames.at(-1).time;ctx.font='11px Microsoft YaHei';
    for(let i=0;i<4;i++){const y=top+(bottom-top)*i/3;ctx.strokeStyle='#e5ebef';ctx.beginPath();ctx.moveTo(left,y);ctx.lineTo(right,y);ctx.stroke();ctx.fillStyle='#5c7285';ctx.fillText(fmt(max*(1-i/3),1),4,y+4);}
    keys.forEach((key,j)=>{ctx.strokeStyle=ctx.fillStyle=['#168979','#3978bf'][j];ctx.fillText(j?'上行':'下行',left+j*65,16);ctx.lineWidth=2;ctx.beginPath();frames.forEach((f,i)=>{const x=left+f.time/end*(right-left),y=bottom-(f[key]||0)/max*(bottom-top);i?ctx.lineTo(x,y):ctx.moveTo(x,y);});ctx.stroke();});ctx.fillStyle='#5c7285';ctx.fillText('0 s',left,h-7);ctx.fillText(end+' s',right-44,h-7);const x=left+frames[index].time/end*(right-left);ctx.strokeStyle='#8095a9';ctx.setLineDash([3,3]);ctx.beginPath();ctx.moveTo(x,top);ctx.lineTo(x,bottom);ctx.stroke();ctx.setLineDash([]);
  };
  function saveCSV(headers,rows,name){const quote=v=>'"'+String(v??'').replaceAll('"','""')+'"';download('\ufeff'+[headers,...rows].map(r=>r.map(quote).join(',')).join('\r\n'),result.id+'-'+name+'.csv','text/csv;charset=utf-8');}
  analysis=()=>{
    if(!isNetwork(result))return base.analysis();if(lastAnalysis===result.id+':'+index)return;lastAnalysis=result.id+':'+index;
    $('.analysis-intro>p').textContent='按“整体结果 → 逐周期数据 → 用户链路 → 协议事件”阅读。容量与实际发送量分别统计，导出保留单位。';
    const r=result,s=r.stats,f=r.frames[index],elapsed=r.frames.at(-1).time;
    const stats=[['初始连接用户',s.initialConnected??'旧记录未统计','人'],['完成四步接入',s.accessCompleted,'人次'],['前导码发送 / 成功',`${s.preambleAttempts} / ${s.preambleSuccess}`,'次'],['前导码碰撞',s.collisions,'用户次'],['同步成功 / 失败',`${s.signalSyncSuccess} / ${s.signalSyncFailure}`,'次'],['切换触发 / 完成',`${s.handovers} / ${s.handoverSuccess}`,'次'],['切换失败：无覆盖 / 资源不足',`${s.handoverFailureCoverage} / ${s.handoverFailureResources}`,'次'],['掉线检测',s.offline,'次'],['掉线后重新接入完成',s.reestablished,'次'],['恢复选星超时',s.recoverySelectionTimeouts??'旧记录未统计','次'],['恢复请求超时',s.recoveryRequestTimeouts??'旧记录未统计','次'],['掉线丢弃下行 / 上行数据',`${fmt((s.droppedDownBits||0)/1e6)} / ${fmt((s.droppedUpBits||0)/1e6)}`,'Mbit'],['资源查询 / 节省查询',`${s.queries} / ${s.savedQueries}`,'次'],['负开销修正',s.negativeOverhead,'次'],['累计下行实际发送',fmt(s.deliveredDownBits/1e6),'Mbit'],['累计上行实际发送',fmt(s.deliveredUpBits/1e6),'Mbit'],['全程平均下行 / 上行吞吐',`${fmt(s.deliveredDownBits/elapsed/1e6)} / ${fmt(s.deliveredUpBits/elapsed/1e6)}`,'Mbps'],['平均随机接入时延',r.accessDelays.length?fmt(r.accessDelays.reduce((a,b)=>a+b,0)/r.accessDelays.length*1000):'无完成事件','ms']];
    const th=['时间 / s','覆盖 / %','连接用户','下行容量 / Mbps','上行容量 / Mbps','下行实际 / Mbps','上行实际 / Mbps','平均下行 SNR / dB'],tr=r.frames.map(f=>[f.time,fmt(f.coverage,2),f.connected,fmt(f.throughput),fmt(f.upThroughput),fmt(f.actualThroughput),fmt(f.actualUpThroughput),fmt(f.snr)]);
    const uh=['用户','TAC网格','状态','卫星','距离 / km','仰角 / °','下行 SNR / dB','下行 SINR / dB','上行 SNR / dB','上行 SINR / dB','下行容量 / Mbps','下行实际 / Mbps','上行容量 / Mbps','上行实际 / Mbps'];
    const ur=r.users.map((u,i)=>{const l=f.links[i];return[u.id+1,u.tac||'旧记录无网格',states[f.states[i]]||esc(f.states[i]),l?.sat??'—',fmt(l?.distance,2),fmt(l?.elevation,2),fmt(l?.snr),fmt(l?.sinr),fmt(l?.upSnr),fmt(l?.upSinr),fmt(l?.rate),fmt(l?.actualRate),fmt(l?.upRate),fmt(l?.actualUpRate)];});
    $('#analysis-content').innerHTML=`<div class="result-summary"><b>实验 ${esc(r.id)}</b><span>${esc(r.request.ephemeris)} · ${r.request.users} 用户 · 种子 ${r.request.seed}</span><span>设定 ${r.originalConfig.time} s · 按原循环取整实际 ${elapsed} s</span></div><p>用户来源：${r.request.populationMode==='density'?'按密度生成':'指定区域人数'}${r.request.population?.areaKm2?' · 区域面积 '+fmt(r.request.population.areaKm2,1)+' km²':''} · 实际 ${r.request.users} 人</p><h3>整体结果</h3>${table(['指标','结果','单位'],stats)}
      <details class="result-section" open><summary>逐周期容量与实际吞吐</summary><button id="network-csv" class="secondary">导出逐周期 CSV</button>${table(th,tr)}</details>
      <details class="result-section"><summary>用户链路 · T + ${f.time} s</summary><p>用户编号从 1 开始；无链路表示该周期未获发送资源，需结合连接状态查看。时刻由工作台时间轴选择。</p><button id="user-csv" class="secondary">导出当前用户链路 CSV</button>${table(uh,ur)}</details>
      <details class="result-section"><summary>卫星覆盖网格查询 · T + ${f.time} s</summary><p>按所选卫星的实际高度、视角和最低仰角计算全球网格中心覆盖；不代表网格内每个点都能接入。</p><label>查询卫星<select id="coverage-satellite">${f.satellites.map(s=>`<option value="${s.id}">卫星 ${s.id} · ${fmt(s.height,1)} km</option>`).join('')}</select></label><button id="coverage-query" class="secondary">计算覆盖网格</button><button id="coverage-csv" class="secondary" disabled>导出全部覆盖网格 CSV</button><div id="coverage-output" role="status">选择卫星后计算。</div></details>
      <details class="result-section"><summary>协议事件 · 共 ${r.trace.length} 条</summary><div class="event-toolbar"><label>筛选用户<input id="trace-user" type="number" min="1" max="${r.request.users}" placeholder="留空查看全部"></label><button id="trace-csv" class="secondary">导出全部事件 CSV</button></div><div id="trace-table"></div></details>
      <details class="result-section"><summary>模型范围与参数生效说明</summary><p>支持指定人数与密度生成。环绕区域、完整 TAC、信令碰撞仍待补齐；掉线采用 Python 修正的重新接入规则。</p>${table(['保留字段','当前限制'],Object.entries(r.configSupport||support).filter(([,v])=>v.status!=='active').map(([k,v])=>[esc(k),esc(v.note)]))}<p>这些记录用于追溯模型范围，完整 MATLAB 等价验收尚未完成。</p></details>`;
    $('#network-csv').onclick=()=>saveCSV(th,tr,'周期结果');$('#user-csv').onclick=()=>saveCSV(uh,ur,'用户链路');
    let covered=null;
    $('#coverage-query').onclick=async()=>{const b=$('#coverage-query');b.disabled=true;$('#coverage-output').textContent='正在计算全球网格覆盖…';$('#coverage-csv').disabled=true;try{const sat=f.satellites.find(s=>s.id===Number($('#coverage-satellite').value));covered=await api('/api/tac-coverage',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({lon:sat.lon,lat:sat.lat,heightKm:sat.height,viewAngleDeg:r.originalConfig.angle1,minElevationDeg:r.originalConfig.minElevation})});$('#coverage-output').innerHTML=`<p>卫星 ${sat.id} · T + ${f.time} s · 覆盖 ${covered.count} 个网格中心 · 地面半径 ${fmt(covered.radiusKm,1)} km。页面显示前200项，导出包含全部。</p>`+table(['TAC网格','中心经度 / °','中心纬度 / °'],covered.cells.slice(0,200).map(c=>[c.tac,fmt(c.lon,4),fmt(c.lat,4)]));$('#coverage-csv').disabled=false;}catch(err){$('#coverage-output').textContent=err.message;}finally{b.disabled=false;}};
    $('#coverage-satellite').onchange=()=>{covered=null;$('#coverage-csv').disabled=true;$('#coverage-output').textContent='卫星已更改，请重新计算。';};
    $('#coverage-csv').onclick=()=>{if(covered)saveCSV(['TAC网格','中心经度 / °','中心纬度 / °'],covered.cells.map(c=>[c.tac,c.lon,c.lat]),'卫星'+$('#coverage-satellite').value+'-T'+f.time+'-覆盖网格');};
    const eventRow=e=>[e.time,e.user==null?'系统':e.user+1,events[e.type]||e.type,Object.entries(e).filter(([k])=>!['time','user','type'].includes(k)).map(([k,v])=>{const labels={downBits:'下行丢弃 / bit',upBits:'上行丢弃 / bit',sat:'卫星',source:'原卫星',target:'目标卫星',foot:'业务波位',frame:'星历帧',selectedSatellites:'调度卫星数',attempt:'尝试次数',delay:'耗时',deadline:'截止时刻',waitMs:'等待上限',interferenceToNoiseDb:'干扰噪声比'};const value=k==='delay'?fmt(v*1000,1)+' ms':k==='deadline'?fmt(v,3)+' s':k==='waitMs'?v+' ms':k==='interferenceToNoiseDb'?(v<=-3000?'无干扰（数值下限）':fmt(v,2)+' dB'):v;return (labels[k]||k)+'：'+value;}).join('；')||'状态已更新'];
    const updateTrace=()=>{const value=$('#trace-user').value,rows=r.trace.filter(e=>!value||e.user===Number(value)-1);$('#trace-table').innerHTML=`<p>匹配 ${rows.length} 条，页面显示前 300 条；完整记录可导出。</p>`+table(['时间 / s','用户','事件','过程说明'],rows.slice(0,300).map(e=>eventRow(e).map(esc)));};
    $('#trace-user').oninput=updateTrace;updateTrace();$('#trace-csv').onclick=()=>saveCSV(['时间 / s','用户','事件','过程说明'],r.trace.map(eventRow),'协议事件');
  };
  $('#audit-nav').onclick=async()=>{
    document.querySelectorAll('.page').forEach(e=>e.classList.toggle('hidden',e.id!=='audit'));document.querySelectorAll('.nav').forEach(e=>e.classList.toggle('active',e.id==='audit-nav'));$('#page-title').textContent='迁移验收';
    try{const d=await api('/api/migration'),partial=d.files.filter(x=>x.status==='partial').length;$('#audit-content').innerHTML=`<div class="note">${d.files.length} 个源文件 · ${d.config_keys.length} 个配置字段 · ${d.assets.length} 个 MAT 文件<br>${partial} 个文件已有部分 Python 对应实现，${d.files.length-partial} 个仍待迁移或核对。完整端到端等价：尚未验证。</div><h3>源码核对发现</h3><ul>${d.findings.map(x=>`<li>${esc(x)}</li>`).join('')}</ul>`+table(['原文件','状态','核对说明'],d.files.map(x=>[esc(x.path),x.status==='partial'?'部分迁移':'待迁移 / 核对',esc(x.note)]));}catch(err){$('#audit-content').textContent=err.message;}
  };
  model.value='network';sync();
})();
