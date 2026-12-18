/* Publication-style functional block diagram; all connections carry named data. */
architecture=function(){
const box=(x,y,w,h,fill,title,lines)=>`<g><rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${fill}" stroke="#365775" stroke-width="3"/><rect x="${x}" y="${y}" width="${w}" height="52" fill="#dce8f3"/><path d="M${x} ${y+52}h${w}" stroke="#365775" stroke-width="2"/><text x="${x+w/2}" y="${y+35}" text-anchor="middle" font-weight="700" font-size="28">${title}</text>${lines.map((s,i)=>`<text x="${x+22}" y="${y+91+i*39}" font-size="25">${s}</text>`).join('')}</g>`;
const line=(d,color='#315c83')=>`<path d="${d}" fill="none" stroke="${color}" stroke-width="5" marker-end="url(#${color==='#27786e'?'green':'blue'})"/>`;
const label=(x,y,txt,color='#315c83')=>`<text x="${x}" y="${y}" text-anchor="middle" font-size="22" fill="${color}" paint-order="stroke" stroke="white" stroke-width="8" stroke-linejoin="round">${txt}</text>`;
extra.innerHTML=`<h2 class="diagram-title">算网协同与弹性重构仿真验证平台</h2><svg class="technical-diagram" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1800 885" role="img" aria-label="状态管理向协同决策提供约束，协同决策向弹性恢复提供主备方案，恢复反馈状态与重决策请求，所有模块向记录评估模块提供数据"><defs><marker id="blue" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="3" markerHeight="3" orient="auto-start-reverse"><path d="M0 0L10 5L0 10Z" fill="#315c83"/></marker><marker id="green" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="3" markerHeight="3" orient="auto-start-reverse"><path d="M0 0L10 5L0 10Z" fill="#27786e"/></marker></defs><rect width="1800" height="885" fill="white"/><g font-family="Microsoft YaHei, sans-serif" fill="#193b56">
${box(30,15,510,110,'#f4f8fc','场景配置',['轨道参数　链路资源　节点算力'])}
${box(645,15,510,110,'#f4f8fc','任务配置',['源宿节点　数据量　计算量　期限'])}
${box(1260,15,510,110,'#fffaf2','扰动配置',['链路中断　节点失效　负载波动'])}
${line('M285 125V205')}${label(285,175,'拓扑与资源状态')}
${line('M900 125V205')}${label(900,175,'任务需求与优先级')}
${line('M1515 125V205')}${label(1515,175,'故障事件与受扰范围')}
${box(30,210,510,282,'#f3f7fc','场景与状态管理',['星级拓扑与域级连接映射','链路窗口、带宽与算力摘要','预测偏差、状态缺失与时效检查','输出：状态摘要与可执行约束'])}
${box(645,210,510,282,'#f1f9f7','算网协同决策',['跨域网关、计算节点与路径选择','域内计算与相邻域摘要交互','主备路径及通信、计算资源配置','输出：执行方案与备用承载状态'])}
${box(1260,210,510,282,'#fffbf3','弹性重构与局部恢复',['故障邻域与相邻簇协同','容量约束下的路径切换与流量重配','误差余量与必要状态接续','输出：恢复方案与资源变化'])}
${line('M540 350H640')}${label(591,308,'状态摘要')}${label(591,335,'执行约束')}
${line('M1155 350H1255')}${label(1207,308,'主备方案')}${label(1207,335,'承载余量')}
${line('M1460 492V550H1010V497','#27786e')}${label(1230,542,'容量不足 / 期限违约 → 重决策','#27786e')}
${line('M1650 492V605H180V497','#27786e')}${label(645,596,'故障、负载与资源变化 → 状态更新','#27786e')}
<path d="M350 492V650H1515V492M900 492V650" fill="none" stroke="#315c83" stroke-width="4"/>
${label(915,642,'状态快照、决策结果、故障与恢复事件')}
${line('M480 650V710')}${line('M1350 650V710')}
${box(30,715,820,154,'#f5f8fb','数据记录与场景复用',['场景参数、状态版本、算法输出与事件记录','同一星座、任务及扰动条件下复现实验'])}
${box(950,715,820,154,'#f5f8fb','态势展示与验证评估',['拓扑、计算节点、路径切换与恢复过程','按期完成率、业务恢复时间、拥塞与控制开销'])}
${line('M850 797H945')}${label(900,774,'记录查询')}
</g></svg><p class="diagram-note">总体设计图。真实星历、分布式交互、主备预留及局部恢复尚待接入；当前原型提供逻辑拓扑、节点故障及全局重选演示。</p>`;
};
// Remove prose about section relationships from operational pages.
descriptions.overview=['网络运行状态','逻辑拓扑、当前任务路径及执行结果',''];
descriptions.state=['节点资源与状态摘要','任务：20 Mbit / 8 Gcycle / 2 s',''];
descriptions.decision=['计算节点与路径选择','按预计传输时间和计算时间比较候选方案',''];
descriptions.failure=['节点故障','失效节点及原任务路径',''];
descriptions.recovery=['故障后重选','计算节点、传输路径与期限检查',''];
descriptions.compare=['策略对比','相同任务、资源状态及故障集合',''];
descriptions.architecture=['平台功能结构','',''];
const standardCards=cards;cards=function(items){return '<div class="cards compact-metrics">'+items.map(([k,v])=>'<div class="card"><span>'+k+'</span><strong>'+v+'</strong></div>').join('')+'</div>'};


stateView=function(){
const ids=Array.from({length:11},(_,k)=>(k+1)*6),available=ids.filter(i=>!failed.has(i)).length;
let summaries=Array.from({length:6},(_,k)=>{let ns=Array.from({length:12},(_,j)=>k*12+j);let active=ns.filter(i=>!failed.has(i));let free=active.reduce((s,i)=>s+10*(1-load(i)),0);return {k,active:active.length,free,pct:free/120*100}});
extra.innerHTML=relation('节点资源与故障状态','按逻辑簇汇总；筛选计算候选','节点资源表 → 路径与计算节点选择')+cards([['逻辑节点',N],['可用节点',N-failed.size],['可用计算候选',available+' / 11'],['逻辑簇',6]])+'<div class="state-layout"><section><h2>候选计算节点</h2>'+table(['节点 / 簇','背景负载','可用算力¹','状态'],ids.map(i=>['S'+i+' / C'+Math.floor(i/12),(load(i)*100).toFixed(0)+'%',failed.has(i)?'0.00':(10*(1-load(i))).toFixed(2),failed.has(i)?'<span class="failed-label">失效</span>':'可用']))+'<p class="small-note">¹ 单位：Gcycle/s。S0 为任务源节点，不列入计算候选。</p></section><section><h2>簇级算力汇总</h2><p class="small-note">汇总每簇12个逻辑节点，故障节点可用算力计为0。</p><div class="cluster-bars">'+summaries.map(x=>'<div class="cluster-row"><div><strong>C'+x.k+'</strong><span>'+x.free.toFixed(1)+' / 120 Gcycle/s</span></div><div class="resource-track"><i style="width:'+x.pct+'%"></i></div><p>可用节点 '+x.active+' / 12<span>剩余 '+x.pct.toFixed(1)+'%</span></p></div>').join('')+'</div><p class="small-note">各簇名义总算力为120 Gcycle/s。此处为资源汇总，不表示任一任务可直接调用整簇算力。</p></section><section><h2>任务与模型参数</h2>'+table(['参数','当前值'],[['源节点','S0'],['输入数据','20 Mbit'],['计算需求','8 Gcycle'],['任务期限','2 s'],['节点名义算力','10 Gcycle/s'],['链路名义速率','200 Mbit/s'],['每跳固定时延','20 ms']])+'<h3>资源计算</h3><p>可用算力 = 名义算力 ×（1 − 背景负载）。链路有效速率按下一跳节点的同一负载系数折减。</p><p class="small-note">负载为固定示例值；链路与计算负载尚未独立建模。真实连接窗口、队列和状态时效待接入。</p><button onclick="view(\'decision\')">查看候选决策 →</button></section></div>';
};
compareView=function(){
const all=candidates();const joint=all[0],short=[...all].sort((a,b)=>a.network-b.network||a.i-b.i)[0];
const entries=[['通信最短路',short],['算力感知联合选择',joint]];
const fmt=x=>(x*1000).toFixed(1);const rows=entries.map(([name,x])=>x?[name,'S'+x.i,x.path.map(i=>'S'+i).join(' → '),fmt(x.network),fmt(x.ct),fmt(x.total),x.total<=2?'满足':'不满足']:[name,'—','不可达','—','—','—','无方案']);
let interpretation=!joint?'当前故障集合下没有可达的计算候选，不能计算任务完成时间。':short.i===joint.i?'两种策略均选择 S'+joint.i+'，预计总时间均为 '+fmt(joint.total)+' ms。本场景下两种规则得到相同方案，不能据此认定某一策略更优。':'两种策略选择不同计算节点：通信最短路选择 S'+short.i+'，算力感知规则选择 S'+joint.i+'。预计总时间分别为 '+fmt(short.total)+' ms 和 '+fmt(joint.total)+' ms。';
extra.innerHTML=relation('固定任务、资源与故障集合','独立计算两种选择规则','比较节点、路径和预计完成时间')+cards([['任务数据','20 Mbit'],['计算需求','8 Gcycle'],['完成期限','2 s'],['失效节点',failed.size]])+'<section class="comparison-results"><h2>策略计算结果</h2>'+table(['策略','计算节点','传输路径','传输 / ms','计算 / ms','合计 / ms','期限'],rows)+'</section><div class="compare-notes"><section><h2>本次结果说明</h2><p>'+interpretation+'</p><p>'+(joint?'最小预计时间'+(joint.total<=2?'未超过':'超过')+' 2 s 期限。该判定仅针对当前单任务模型。':'请重置场景后重新比较。')+'</p></section><section><h2>计算范围</h2><p>预计时间为各跳传输时间之和，加上计算需求除以目标节点可用算力。</p><p>未计入结果回传、排队、迁移与重传。此表为模型估计，不是实测完成时间或业务恢复时间。</p></section></div><section class="metric-panel"><h2>后续实验统计指标</h2>'+table(['指标','统计依据','当前状态'],[['任务按期完成率','同一任务集合；超时和未恢复均计失败','需接入多任务执行模型'],['业务恢复时间','中断至恢复服务的仿真时间差','需接入任务进度与恢复事件'],['拥塞、丢包与控制开销','队列、分组与控制消息记录','需接入网络事件模型'],['不完备信息影响','固定场景下改变误差、缺失率和通告时延','需接入状态扰动模型']])+'</section>';
};

view(new URLSearchParams(location.search).get('view')||'architecture');

