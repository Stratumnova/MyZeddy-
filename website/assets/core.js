'use strict';
window.Z = (() => {
 const enc=new TextEncoder(),dec=new TextDecoder('utf-8',{fatal:true}), lim=24*1024*1024;
 const $=id=>document.getElementById(id), txt=(id,s)=>{$(id).textContent=String(s)};
 function h(bytes){return Array.from(bytes,b=>b.toString(16).padStart(2,'0')).join(' ')}
 function crc32(b){let n=0xffffffff;for(const x of b){n^=x;for(let i=0;i<8;i++)n=(n>>>1)^((n&1)?0xedb88320:0)}return (n^0xffffffff)>>>0}
 function zip(scan){const name=enc.encode('scan.json'),data=enc.encode(JSON.stringify(scan)),crc=crc32(data),l=30+name.length+data.length,c=46+name.length,out=new Uint8Array(l+c+22),v=new DataView(out.buffer);
 const u16=(p,x)=>v.setUint16(p,x,true),u32=(p,x)=>v.setUint32(p,x,true);
 u32(0,0x04034b50);u16(4,20);u16(6,0x800);u32(14,crc);u32(18,data.length);u32(22,data.length);u16(26,name.length);out.set(name,30);out.set(data,30+name.length);
 u32(l,0x02014b50);u16(l+4,20);u16(l+6,20);u16(l+8,0x800);u32(l+16,crc);u32(l+20,data.length);u32(l+24,data.length);u16(l+28,name.length);out.set(name,l+46);
 const e=l+c;u32(e,0x06054b50);u16(e+8,1);u16(e+10,1);u32(e+12,c);u32(e+16,l);return new Blob([out],{type:'application/zip'})}
 function download(blob,name){const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)}
 async function read(file){
 if(!file||file.size>lim)throw Error('Choose a scan smaller than 24 MiB.');
 let b=new Uint8Array(await file.arrayBuffer());
 if(b[0]===0x50&&b[1]===0x4b){
 const v=new DataView(b.buffer),u16=p=>v.getUint16(p,true),u32=p=>v.getUint32(p,true);let e=-1;
 for(let p=b.length-22;p>=Math.max(0,b.length-65557);p--)if(u32(p)===0x06054b50&&p+22+u16(p+20)===b.length){e=p;break}
 if(e<0||u16(e+4)||u16(e+6)||u16(e+10)!==1)throw Error('Expected analysis-only ZIP containing only scan.json.');
 const c=u32(e+16);if(c+46>e||u32(c)!==0x02014b50)throw Error('Invalid ZIP directory.');
 const f=u16(c+8),method=u16(c+10),crc=u32(c+16),comp=u32(c+20),raw=u32(c+24),n=u16(c+28),local=u32(c+42);
 if(f&1||raw>lim||comp>lim||c+46+n>e||dec.decode(b.slice(c+46,c+46+n))!=='scan.json'||local+30>c||u32(local)!==0x04034b50)throw Error('Unsafe or unsupported scan archive.');
 const start=local+30+u16(local+26)+u16(local+28);if(start+comp>c)throw Error('Invalid ZIP member.');
 let payload=b.slice(start,start+comp);
 if(method===8){if(typeof DecompressionStream==='undefined')throw Error('Compressed scans need a modern browser.');const reader=new Blob([payload]).stream().pipeThrough(new DecompressionStream('deflate-raw')).getReader();let parts=[],total=0;while(true){const {done,value}=await reader.read();if(done)break;total+=value.length;if(total>raw||total>lim){await reader.cancel();throw Error('ZIP size limit exceeded.')}parts.push(value)}payload=new Uint8Array(total);let offset=0;for(const part of parts){payload.set(part,offset);offset+=part.length}}
 else if(method!==0)throw Error('Unsupported compression.');
 if(payload.length!==raw||crc32(payload)!==crc)throw Error('ZIP checksum failed.');b=payload;
 }
 return validate(JSON.parse(dec.decode(b)));
 }
 function validate(x){if(!x||x.schema!=='myzeddy-observatory-v1'||!['android-zeddy','browser-lab'].includes(x.engine)||!Array.isArray(x.snapshots)||x.snapshots.length>200)throw Error('Not a supported Observatory scan.');
 let total=0,prev=-1;for(const s of x.snapshots){if(!Number.isSafeInteger(s.step)||s.step<0||s.step<=prev||!Array.isArray(s.pathways)||s.pathways.length>30000||s.weights!==s.pathways.length||!Number.isSafeInteger(s.width)||s.width<0)throw Error('Invalid checkpoint metadata.');prev=s.step;total+=s.pathways.length;if(total>120000)throw Error('Too many pathways.');let keys=new Set();for(const p of s.pathways){if(typeof p.key!=='string'||p.key.length>120||keys.has(p.key)||!['d','i','r','o','b'].includes(p.family)||!Number.isSafeInteger(p.source)||!Number.isSafeInteger(p.target)||p.source<0||p.target<0||!Number.isFinite(p.weight))throw Error('Invalid pathway.');keys.add(p.key)}}
 if(!x.snapshots.length)throw Error('Missing checkpoint.');return x}
 const stop=s=>s.pathways.filter(p=>['d','o','b'].includes(p.family)&&p.target===256).length;
 const label=n=>n===256?'STOP':n===32?'SP':n.toString(16).toUpperCase().padStart(2,'0');
 function graph(canvas,detail){let paths=[],edges=[],zoom=1,selected=null;
  function render(){const w=canvas.clientWidth||700,h=canvas.clientHeight||320,d=Math.min(devicePixelRatio||1,2);canvas.width=w*d;canvas.height=h*d;const c=canvas.getContext('2d');c.scale(d,d);c.fillStyle='#081722';c.fillRect(0,0,w,h);c.font='11px system-ui';c.fillStyle='#a9bbc3';c.fillText('SOURCE',12,18);c.fillText('TARGET',w-58,18);edges=[];
   if(!paths.length){c.fillStyle='#a9bbc3';c.textAlign='center';c.fillText('No learned pathways in this view',w/2,h/2);return}
   const sample=paths.slice(0,Math.max(20,Math.floor(150/zoom))),source=[...new Set(sample.map(p=>p.family+':'+p.source))],target=[...new Set(sample.map(p=>p.family+':'+p.target))];const a=30,b=w-35;
   const y=(i,n)=>36+(h-60)*(i+.5)/n;
   for(const p of sample){let y1=y(source.indexOf(p.family+':'+p.source),source.length),y2=y(target.indexOf(p.family+':'+p.target),target.length);const s=p.key===selected; c.beginPath();c.moveTo(a,y1);c.bezierCurveTo(w*.34,y1,w*.66,y2,b,y2);c.strokeStyle=s?'#ffffff':p.weight>=0?'#74e1bc':'#fa8c86';c.globalAlpha=s?1:0.24+Math.min(.65,Math.abs(p.weight));c.lineWidth=s?3:Math.min(4,1+Math.abs(p.weight));c.stroke();c.globalAlpha=1;edges.push({p,y1,y2,a,b})}
   c.font='10px system-ui';for(const [list,x,align] of [[source,a,'left'],[target,b,'right']]){list.forEach((n,i)=>{const yy=y(i,list.length);c.fillStyle='#142e38';c.beginPath();c.arc(x,yy,4,0,7);c.fill();if(list.length<28){c.fillStyle='#eaf6f3';c.textAlign=align;c.fillText(label(Number(n.split(':')[1])),align==='left'?x+7:x-7,yy-3)}})}
   c.textAlign='center';c.fillStyle='#a9bbc3';c.fillText(sample.length+' of '+paths.length+' pathways shown',w/2,h-9);
  }
  function choose(p){selected=p.key;detail.textContent=p.key+' · '+p.family+' · '+p.source+' → '+p.target+' · weight '+p.weight.toPrecision(7);render()}
  canvas.addEventListener('click',e=>{const r=canvas.getBoundingClientRect(),x=e.clientX-r.left,y=e.clientY-r.top;if(!edges.length)return;let best=null,dist=Infinity;for(const ed of edges){const t=Math.max(0,Math.min(1,(x-ed.a)/(ed.b-ed.a))),yy=ed.y1+(ed.y2-ed.y1)*(3*t*t-2*t*t*t);if(Math.abs(y-yy)<dist){dist=Math.abs(y-yy);best=ed}}if(best)choose(best.p)});
  if(typeof ResizeObserver!=='undefined')new ResizeObserver(render).observe(canvas);
  return {set(p){paths=p;selected=null;render()},choose,zoom(n){zoom=Math.max(.5,Math.min(3,zoom*n));render()},reset(){zoom=1;render()}}
 }
 return {$,txt,enc,h,zip,download,read,validate,stop,label,graph};
})();
