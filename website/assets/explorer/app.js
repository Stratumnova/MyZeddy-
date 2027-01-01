(function(){
'use strict';
const P=window.ZParser,B=window.ZBrain,$=id=>document.getElementById(id),txt=(id,v)=>{$(id).textContent=String(v)},fmt=n=>n==null?'—':Number(n).toLocaleString(undefined,{maximumFractionDigits:5}),weight=n=>n==null?'—':Number(n).toPrecision(5);
let scan=null,isDemo=false,index=0,base=0,selected=null,focus=null,byteFocus=null,offset=0,playing=null,flow=false,summary=null,comparison=null,filtered=[],browseEpoch=0;
function child(tag,text,className){const e=document.createElement(tag);if(text!=null)e.textContent=text;if(className)e.className=className;return e}
function option(value,label){const e=child('option',label);e.value=value;return e}
function td(row,v,cls){const t=child('td',v,cls);row.append(t);return t}
function fillTable(id,rows,click){const t=$(id);t.replaceChildren();for(const values of rows){const row=document.createElement('tr');for(const v of values.cells)td(row,v);if(click){row.tabIndex=0;row.onclick=()=>click(values);row.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();click(values)}};if(values.key===selected)row.classList.add('selected')}t.append(row)}}
function snap(){return scan?.snapshots[index]}
function setScan(x,demo=false,owner=false){
 scan=P.validate(x);isDemo=demo;index=scan.snapshots.length-1;base=Math.max(0,index-1);selected=null;focus=null;byteFocus=null;offset=0;stopPlay();
 const opts=scan.snapshots.map((s,i)=>option(i,'Checkpoint '+s.step));
 $('checkpoint').replaceChildren(...opts.map(e=>e.cloneNode(true)));$('baseline').replaceChildren(...opts);$('scrub').max=scan.snapshots.length-1;
 $('source-badge').className='pill'+(demo?'':' real');txt('source-badge',demo?'Illustrative sample · not owner data':owner?(owner===2?'Controlled · Seed 1':'Mixed bytes · Seed 0'):'Local analysis export');
 txt('status',(demo?'Loaded a deterministic synthetic example. No live model data.':'Loaded '+String(scan.model||'Zeddy').slice(0,100)+' · '+scan.engine)+' · '+scan.snapshots.length+' checkpoint(s). '+(scan.captured_utc?'Captured '+scan.captured_utc+'. ':'')+(owner?'Public reference file, not a live feed. Your own imports stay local.':'No file leaves the browser.'));
 $('scan-content').hidden=false;$('csv').disabled=false;
 $('family').value='';$('sign').value='';$('search').value='';
 const metrics=new Set(['weights','width','loss','collapse','recurrent_logit_distance']);for(const s of scan.snapshots)for(const [k,v] of Object.entries(s.metrics||{}))if(Number.isFinite(v))metrics.add(k);
 $('metric').replaceChildren(...[...metrics].map(k=>option(k,k.replaceAll('_',' '))));$('metric').value='weights';render();
}
function clearScan(){browseEpoch++;stopPlay();scan=null;summary=null;comparison=null;selected=null;focus=null;filtered=[];B.set([],null,{});$('scan-content').hidden=true;$('csv').disabled=true;txt('source-badge','No scan loaded');$('source-badge').className='pill';txt('status','No scan loaded. Open your analysis file or load the owner reference.');}
function goto(i,resetBase=true){if(!scan)return;index=Math.max(0,Math.min(scan.snapshots.length-1,i));if(resetBase)base=Math.max(0,index-1);else base=Math.min(base,index);offset=0;render()}
function stopPlay(){if(playing){clearInterval(playing);playing=null}txt('play','▶ Play checkpoints')}
function render(){
 if(!scan)return;const s=snap(),previous=base<index?scan.snapshots[base]:null;summary=P.analyze(s,scan.engine);comparison=P.diff(previous,s);
 $('checkpoint').value=index;$('baseline').value=base;for(const o of $('baseline').options)o.disabled=+o.value>index;$('scrub').value=index;
 $('back').disabled=index===0;$('forward').disabled=index===scan.snapshots.length-1;
 txt('scope','Checkpoint '+s.step+' · '+(isDemo?'Illustrative values only':(scan.scope||'Included snapshots only'))+(s.unborn?' · Unborn zero-state illustration':''));
 txt('nweights',fmt(s.weights));txt('nwidth',fmt(s.width));txt('nbytes',(scan.engine==='browser-lab'?'—':summary.ins.size)+' / '+summary.outs.size);txt('nstop',summary.c.stop);
 txt('delta-label',comparison.available?(s.weights-previous.weights>=0?'+':'')+(s.weights-previous.weights)+' net vs checkpoint '+previous.step:'No earlier comparison');
 txt('width-label',scan.engine==='browser-lab'?'Separate browser model':'Hidden nodes, not weights');
 txt('compare-note',comparison.available?'Checkpoint '+previous.step+' → '+s.step:'Select a checkpoint after the comparison start.');
 for(const k of ['added','changed','removed'])txt(k,comparison.available?comparison[k]:'—');
 renderHeat();renderFamilies();renderRanks();renderTrend();renderSleep();updateGraph();renderHistory();
}
function queryMatches(p,q){if(!q)return true;if(p.key.toLowerCase().includes(q))return true;const nodes=[P.node(p,0),P.node(p,1)];if(/^h\d+$/.test(q))return nodes.includes('h:'+q.slice(1));if(/^0x[\da-f]{1,2}$/.test(q)){let n=parseInt(q.slice(2),16);return nodes.includes('in:'+n)||nodes.includes('out:'+n)}if(q==='stop')return nodes.includes('out:256');return nodes.some(n=>n===q||n.split(':')[1]===q)}
function getFiltered(){
 const family=$('family').value,sign=$('sign').value,q=$('search').value.trim().toLowerCase();
 return snap().pathways.filter(p=>(!family||p.family===family)&&(!sign||sign===(p.weight>0?'+':p.weight<0?'-':'0'))&&queryMatches(p,q)&&(!focus||[P.node(p,0),P.node(p,1)].includes(focus))&&(byteFocus==null||[P.node(p,0),P.node(p,1)].some(n=>n==='in:'+byteFocus||n==='out:'+byteFocus)));
}
function sample(records){const cap=104,groups=[new Set(),new Set(),new Set()],result=[];const pool=[...records].sort((a,b)=>+ (b.key===selected)-+(a.key===selected)||Math.abs(b.weight)-Math.abs(a.weight));for(const p of pool){if(result.length>=cap)break;const ns=[P.node(p,0),P.node(p,1)],candidate=groups.map(s=>new Set(s));for(const n of ns)candidate[n.startsWith('out:')?2:n.startsWith('h:')?1:0].add(n);if(candidate.some(s=>s.size>22))continue;for(let i=0;i<3;i++)groups[i]=candidate[i];result.push(p)}return result}
function selectEdge(k){selected=k;renderHistory();renderSelection();updateGraph(false)}
function selectNode(n){focus=n;byteFocus=null;selected=null;offset=0;updateGraph();renderHistory()}
function updateGraph(resetOffset=false){
 if(!scan)return;if(resetOffset)offset=0;filtered=getFiltered();if(offset>=filtered.length)offset=Math.max(0,Math.floor((filtered.length-1)/50)*50);
 const visible=sample(filtered);B.set(visible,selected,{node:selectNode,edge:selectEdge});txt('graph-count',visible.length+' of '+filtered.length+' matching pathways shown · highest |weight| with a 22-node-per-column bound. Drag to pan, scroll or use zoom controls. Table shows every matching edge.');
 renderSelection();renderPaths();
}
function renderSelection(){
 if(!scan)return;const p=summary.map.get(selected);if(p){txt('selection',p.key+' · '+B.displayNode(P.node(p,0))+' → '+B.displayNode(P.node(p,1))+' · weight '+weight(p.weight)+' · '+(p.weight>0?'positive':p.weight<0?'negative':'zero')+'. See historical values below.');return}
 if(selected){txt('selection',selected+' is absent from this checkpoint. See its history.');return}
 if(focus){txt('selection','Focused '+B.displayNode(focus)+' · '+(summary.degrees.get(focus)||0)+' incident edges at this checkpoint. Filters may narrow the displayed subset.');return}
 if(byteFocus!=null){txt('selection','Focused byte '+P.byteLabel(byteFocus)+' · '+filtered.length+' matching edges.');return}txt('selection','Select a node or pathway on the graph or table. The selection does not change weights.');
}
function renderPaths(){fillTable('paths',filtered.slice(offset,offset+50).map(p=>({key:p.key,cells:[p.key,weight(p.weight),B.displayNode(P.node(p,0))+' → '+B.displayNode(P.node(p,1))]})),v=>selectEdge(v.key));txt('path-pages',filtered.length?(offset+1)+'–'+Math.min(offset+50,filtered.length)+' of '+filtered.length:'No matching pathways');$('prevpaths').disabled=!offset;$('nextpaths').disabled=offset+50>=filtered.length}
function renderRanks(){let r=comparison.rows,mode=$('rank').value;if(mode==='new')r=r.filter(p=>p.state==='New').sort((a,b)=>Math.abs(b.weight)-Math.abs(a.weight));else if(mode==='removed')r=r.filter(p=>p.state==='Absent').sort((a,b)=>Math.abs(b.before)-Math.abs(a.before));else if(mode==='absolute')r=r.filter(p=>p.delta!=null).sort((a,b)=>Math.abs(b.delta)-Math.abs(a.delta));else r=r.filter(p=>p.magnitudeDelta>0).sort((a,b)=>b.magnitudeDelta-a.magnitudeDelta);fillTable('rank-body',r.slice(0,10).map(p=>({key:p.key,cells:[p.key,weight(p.before),weight(p.weight),p.magnitudeDelta==null?p.state:((p.magnitudeDelta>=0?'+':'')+p.magnitudeDelta.toFixed(5))]})),v=>selectEdge(v.key));if(!r.length)fillTable('rank-body',[{cells:['No matching changes','—','—','—']}]);}
function renderHeat(){
 const wrap=$('heatmap');wrap.replaceChildren();for(const b of summary.bytes){const e=child('button',P.HEX(b.byte),'byte '+(b.input_connected&&b.output_connected?'both':b.input_connected?'input':b.output_connected?'output':'')+(byteFocus===b.byte?' chosen':''));e.type='button';e.setAttribute('aria-label','Byte '+P.HEX(b.byte)+', input '+(b.input_connected===null?'not applicable':!!b.input_connected)+', output '+b.output_connected);e.title=P.byteLabel(b.byte)+' · Q='+fmt(b.question_count)+' · targets='+fmt(b.answer_count);e.onclick=()=>{byteFocus=b.byte;focus=null;selected=null;offset=0;renderHeat();updateGraph();renderHistory()};wrap.append(e);}
 let absent=summary.bytes.filter(b=>!b.output_connected),targeted=absent.filter(b=>b.answer_count>0);txt('missing-note',absent.length+' byte values without output edges. '+targeted.length+' have recorded target exposure without an output edge'+(summary.bytes.every(b=>b.answer_count==null)?' (exposure unavailable).':'.'));
 txt('browser-note',scan.engine==='browser-lab'?'Browser feature model: input connectivity is not comparable to Android byte pathways. Output cells only; no inferred input coverage.':'Connectivity is derived from allocated edges, not from frequency or accuracy.');
 if(byteFocus==null){txt('byte-detail','Choose a byte to inspect coverage and exposure.');return}
 const b=summary.bytes[byteFocus];txt('byte-detail',P.byteLabel(b.byte)+' · Input '+(b.input_connected==null?'not applicable':b.input_connected?'connected':'not connected')+' · Output '+(b.output_connected?'connected':'not connected')+' · Prompt exposures '+fmt(b.question_count)+' · Answer exposures '+fmt(b.answer_count)+'. Exposure is not mastery.');
}
function renderFamilies(){const wrap=$('families');wrap.replaceChildren();for(const [k,name] of Object.entries({d:'Direct',i:'Input',r:'Recurrent',o:'Output',b:'Browser'})){if(k==='b'&&scan.engine!=='browser-lab')continue;if(k!=='b'&&scan.engine==='browser-lab')continue;const row=child('div',null,'familyrow'),bar=child('div',null,'bar'),f=child('div');f.style.width=(summary.c[k]/Math.max(1,snap().weights)*100)+'%';bar.append(f);row.append(child('span',name+' · '+k.toUpperCase()),bar,child('span',summary.c[k]));wrap.append(row)}}
function renderHistory(){
 if(!scan)return;txt('history-label',selected?'Exact key '+selected+' · absent means not allocated in this included snapshot.':'Select a pathway to follow it across included checkpoints.');fillTable('history',selected?scan.snapshots.map(s=>({cells:[s.step,weight(s.pathways.find(p=>p.key===selected)?.weight)]})):[]);
}
function renderSleep(){
 const events=Array.isArray(scan.sleep?.events)?scan.sleep.events:[];
 txt('sleep-note',events.length?events.length+' included events'+(scan.sleep.more?' · additional events not exported':'')+'. Trial telemetry is not committed evidence. Showing up to last 50 included events.':'No Sleep telemetry in this scan.');fillTable('sleep',events.slice(-50).map(e=>({cells:[e.step??'—',String(e.event??'unspecified').slice(0,100)]})));
}
function renderTrend(){
 if(!scan)return;const cv=$('trend'),w=cv.clientWidth||600,h=cv.clientHeight||220,dpr=Math.min(window.devicePixelRatio||1,2);cv.width=w*dpr;cv.height=h*dpr;const c=cv.getContext('2d');c.scale(dpr,dpr);c.fillStyle='#091c25';c.fillRect(0,0,w,h);
 const key=$('metric').value,vals=scan.snapshots.map(s=>key==='weights'?s.weights:key==='width'?s.width:Number.isFinite(s.metrics?.[key])?s.metrics[key]:null),points=vals.filter(v=>v!=null);
 const left=54,right=w-18,top=21,bottom=h-36;
 if(!points.length){c.fillStyle='#a9bbc3';c.textAlign='center';c.font='13px system-ui';c.fillText('No numeric values exported',w/2,h/2);txt('trend-note','No values in this scan.');return}
 let min=Math.min(...points),max=Math.max(...points);if(min===max){min-=Math.max(.01,Math.abs(min)*.1);max+=Math.max(.01,Math.abs(max)*.1)}const x=i=>left+(right-left)*(scan.snapshots.length===1?.5:i/(scan.snapshots.length-1)),y=v=>bottom-(v-min)/(max-min)*(bottom-top);
 c.font='10px system-ui';c.textAlign='right';for(let k=0;k<5;k++){const v=min+(max-min)*k/4,yy=y(v);c.strokeStyle='#29434d';c.beginPath();c.moveTo(left,yy);c.lineTo(right,yy);c.stroke();c.fillStyle='#9db3bd';c.fillText(Number(v.toPrecision(4)),left-7,yy+4)}
 c.strokeStyle='#eccb83';c.setLineDash([3,4]);c.beginPath();c.moveTo(x(index),top);c.lineTo(x(index),bottom);c.stroke();c.setLineDash([]);
 c.strokeStyle='#79e8bd';c.lineWidth=2;c.beginPath();let started=false;for(let i=0;i<vals.length;i++){if(vals[i]==null){started=false;continue}if(started)c.lineTo(x(i),y(vals[i]));else c.moveTo(x(i),y(vals[i]));started=true}c.stroke();for(let i=0;i<vals.length;i++){if(vals[i]!=null){c.fillStyle=i===index?'#eccb83':'#79e8bd';c.beginPath();c.arc(x(i),y(vals[i]),i===index?5:3,0,Math.PI*2);c.fill()}if(i===0||i===vals.length-1||vals.length<=7){c.fillStyle='#a9bbc3';c.textAlign='center';c.fillText(scan.snapshots[i].step,x(i),bottom+17)}}
 c.fillStyle='#9db3bd';c.textAlign='center';c.fillText('Checkpoint',w/2,h-5);txt('trend-note',points.length+' / '+vals.length+' values available · Selected checkpoint: '+fmt(vals[index]));
}
function csv(name,heads,rows){const escape=x=>'"'+String(x??'').replaceAll('"','""')+'"';const text=[heads,...rows].map(row=>row.map(escape).join(',')).join('\r\n');const href=URL.createObjectURL(new Blob([text],{type:'text/csv;charset=utf-8'}));const a=document.createElement('a');a.href=href;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(href),1000)}
$('csv').onclick=()=>{if(scan&&comparison?.available)csv('myzeddy-'+(isDemo?'demo-':'')+'comparison-'+snap().step+'.csv',['baseline_step','current_step','pathway','family','before','now','signed_delta','magnitude_delta','state'],comparison.rows.map(p=>[scan.snapshots[base].step,snap().step,p.key,p.family,p.before,p.weight,p.delta,p.magnitudeDelta,p.state]));else if(scan)txt('status','Select a checkpoint later than the comparison start to export changes.')};
$('missing').onclick=()=>{if(scan)csv('myzeddy-'+(isDemo?'demo-':'')+'missing-output-bytes-'+snap().step+'.csv',['checkpoint','byte_decimal','hex','prompt_exposures','target_exposures','input_connected'],summary.bytes.filter(b=>!b.output_connected).map(b=>[snap().step,b.byte,P.HEX(b.byte),b.question_count,b.answer_count,b.input_connected]))};
$('file').onchange=async()=>{let f=$('file').files[0];if(!f)return;const epoch=++browseEpoch;txt('status','Reading and validating scan locally…');try{const x=await P.read(f);if(epoch===browseEpoch)setScan(x)}catch(e){if(epoch===browseEpoch)txt('status','Scan refused: '+e.message+' (existing view unchanged).')}finally{$('file').value=''}};
let ownerFile=null;
async function loadOwner(){const epoch=++browseEpoch;txt('status','Loading the public owner reference…');try{
 if(!ownerFile){if(window.MYZEDDY_REFERENCE_ZIP){ownerFile=new Blob([Uint8Array.from(atob(window.MYZEDDY_REFERENCE_ZIP),c=>c.charCodeAt(0))]);}else{let r=await fetch('assets/explorer/owner-reference.zip',{cache:'no-cache'});if(!r.ok)throw Error('Reference not available');ownerFile=await r.blob();}}
 const data=await P.read(ownerFile);if(epoch===browseEpoch)setScan(data,false,true);
 }catch(e){if(epoch===browseEpoch)txt('status','Reference unavailable: '+e.message+'. You can open your own export or download and open the reference ZIP manually.');}}
$('controlled').onclick=async function(){
 const epoch=++browseEpoch;stopPlay();txt('status','Loading controlled curriculum…');
 try{
  const r=await fetch('assets/explorer/controlled-1000.zip');
  if(!r.ok)throw Error('Scan unavailable');
  const next=await P.read(await r.blob());
  if(epoch===browseEpoch)setScan(next,false,2);
 }catch(e){if(epoch===browseEpoch)txt('status','Could not open Seed 1. Download the GitZeddy scan and open it locally.');}
};
$('demo').onclick=loadOwner;$('clear').onclick=clearScan;
$('checkpoint').onchange=()=>goto(+$('checkpoint').value);$('baseline').onchange=()=>{base=+$('baseline').value;render()};$('scrub').oninput=()=>goto(+$('scrub').value);
$('back').onclick=()=>{stopPlay();goto(index-1)};$('forward').onclick=()=>{stopPlay();goto(index+1)};
$('play').onclick=()=>{if(playing){stopPlay();return}if(!scan||scan.snapshots.length<2)return;if(index===scan.snapshots.length-1)goto(0);txt('play','Ⅱ Pause');playing=setInterval(()=>{if(index>=scan.snapshots.length-1){stopPlay();return}goto(index+1)},1400)};
for(const id of ['family','sign'])$(id).onchange=()=>updateGraph(true);$('search').oninput=()=>updateGraph(true);
$('clear-focus').onclick=()=>{focus=null;byteFocus=null;selected=null;offset=0;renderHeat();updateGraph();renderHistory()};
$('motion').onclick=()=>{flow=!flow;B.motion(flow);txt('motion','Illustrate flow: '+(flow?'on':'off'))};
$('zoomin').onclick=()=>B.zoom(1.2);$('zoomout').onclick=()=>B.zoom(.83);$('resetzoom').onclick=B.reset;
$('rank').onchange=renderRanks;$('metric').onchange=renderTrend;$('prevpaths').onclick=()=>{offset=Math.max(0,offset-50);renderPaths()};$('nextpaths').onclick=()=>{offset+=50;renderPaths()};
window.addEventListener('resize',()=>{if(scan&&!$('explorer').hidden)renderTrend()});
B.init();loadOwner();
})();
