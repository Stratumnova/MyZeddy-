/* MyZeddy Observatory review parser — reads only analysis exports. */
(function(global){
'use strict';
const LIMIT=24*1024*1024, FAMILIES=['d','i','r','o','b'], decoder=new TextDecoder('utf-8',{fatal:true});
const HEX=n=>n===256?'STOP':Number(n).toString(16).padStart(2,'0').toUpperCase();
const byteLabel=n=>n===256?'STOP':n===32?'SP · 20':n>=33&&n<=126?String.fromCharCode(n)+' · '+HEX(n):'0x'+HEX(n);
const node=(p,side)=>p.family==='d'?(side===0?'in:':'out:')+(side===0?p.source:p.target):p.family==='i'?(side===0?'in:'+p.source:'h:'+p.target):p.family==='r'?'h:'+(side===0?p.source:p.target):p.family==='o'?(side===0?'h:'+p.source:'out:'+p.target):(side===0?'feature:'+p.source:'out:'+p.target);
function crc32(b){let n=0xffffffff;for(const x of b){n^=x;for(let i=0;i<8;i++)n=(n>>>1)^((n&1)?0xedb88320:0)}return(n^0xffffffff)>>>0}
function validate(x){
 if(!x||x.schema!=='myzeddy-observatory-v1'||!['android-zeddy','browser-lab'].includes(x.engine)||!Array.isArray(x.snapshots)||!x.snapshots.length||x.snapshots.length>200)throw Error('Choose a MyZeddy Observatory analysis export, not a backup.');
 let count=0,prev=-1;for(const s of x.snapshots){
 if(!Number.isSafeInteger(s.step)||s.step<0||s.step<=prev||!Number.isSafeInteger(s.width)||s.width<0||!Array.isArray(s.pathways)||s.pathways.length>30000||s.weights!==s.pathways.length)throw Error('Invalid checkpoint metadata.');
 prev=s.step;count+=s.weights;if(count>120000)throw Error('Too many pathways.');
 const keys=new Set();for(const p of s.pathways){
 if(!p||!FAMILIES.includes(p.family)||typeof p.key!=='string'||p.key!==p.family+':'+p.source+':'+p.target||keys.has(p.key)||!Number.isSafeInteger(p.source)||p.source<0||!Number.isSafeInteger(p.target)||p.target<0||!Number.isFinite(p.weight))throw Error('Invalid pathway key, index or weight.');
 if(x.engine==='android-zeddy'&&p.family==='b'||x.engine==='browser-lab'&&p.family!=='b')throw Error('Inconsistent model family.');
 if('di'.includes(p.family)&&p.source>255||'dob'.includes(p.family)&&p.target>256||('ro'.includes(p.family)&&p.source>=s.width)||('ir'.includes(p.family)&&p.target>=s.width))throw Error('Pathway index outside documented range.');
 keys.add(p.key);
 }
 }
 return x;
}
async function read(file){
 if(!file||file.size>LIMIT)throw Error('Choose an analysis scan under 24 MiB.');
 let b=new Uint8Array(await file.arrayBuffer());
 if(b[0]===80&&b[1]===75){
 const v=new DataView(b.buffer),u16=p=>v.getUint16(p,true),u32=p=>v.getUint32(p,true);let e=-1;
 for(let p=b.length-22;p>=Math.max(0,b.length-65557);p--)if(u32(p)===0x06054b50&&p+22+u16(p+20)===b.length){e=p;break}
 if(e<0||u16(e+4)||u16(e+6)||u16(e+8)!==1||u16(e+10)!==1)throw Error('Expected ZIP with only scan.json.');
 const c=u32(e+16);if(c+46>e||u32(c)!==0x02014b50)throw Error('Malformed ZIP.');
 const flags=u16(c+8),method=u16(c+10),crc=u32(c+16),comp=u32(c+20),raw=u32(c+24),n=u16(c+28),local=u32(c+42);
 if(flags&1||raw>LIMIT||comp>LIMIT||c+46+n>e||decoder.decode(b.slice(c+46,c+46+n))!=='scan.json'||local+30>c||u32(local)!==0x04034b50)throw Error('Unsupported analysis ZIP.');
 const start=local+30+u16(local+26)+u16(local+28);if(start+comp>c)throw Error('Invalid ZIP member.');
 let payload=b.slice(start,start+comp);
 if(method===8){if(typeof DecompressionStream==='undefined')throw Error('Compressed ZIP requires a modern browser; extract scan.json first.');const reader=new Blob([payload]).stream().pipeThrough(new DecompressionStream('deflate-raw')).getReader();let chunks=[],total=0;while(true){const {done,value}=await reader.read();if(done)break;total+=value.length;if(total>raw||total>LIMIT){await reader.cancel();throw Error('ZIP expanded beyond size limit.')}chunks.push(value)}payload=new Uint8Array(total);let offset=0;for(const chunk of chunks){payload.set(chunk,offset);offset+=chunk.length}}
 else if(method!==0)throw Error('Unsupported ZIP compression.');
 if(payload.length!==raw||crc32(payload)!==crc)throw Error('ZIP checksum mismatch.');b=payload;
 }
 return validate(JSON.parse(decoder.decode(b)));
}
function analyze(s,engine='android-zeddy'){
 const c={d:0,i:0,r:0,o:0,b:0,positive:0,negative:0,zero:0,stop:0};
 const ins=new Set(),outs=new Set(),degrees=new Map(),map=new Map(),bytes=Array.from({length:256},(_,byte)=>({byte,question_count:null,answer_count:null,input_connected:false,output_connected:false}));
 for(const p of s.pathways){c[p.family]++;c[p.weight>0?'positive':p.weight<0?'negative':'zero']++;if('dob'.includes(p.family)&&p.target===256)c.stop++;if('di'.includes(p.family))ins.add(p.source);if('do'.includes(p.family)&&p.target<256)outs.add(p.target);
 const a=node(p,0),b=node(p,1);for(const k of new Set([a,b]))degrees.set(k,(degrees.get(k)||0)+1);map.set(p.key,p);}
 if(engine==='browser-lab')for(const p of s.pathways){if(p.target<256)outs.add(p.target)}
 const given=Array.isArray(s.xray?.bytes)?s.xray.bytes:[];for(const b of given)if(Number.isInteger(b.byte)&&b.byte>=0&&b.byte<256){for(const k of ['question_count','answer_count'])if(Number.isFinite(b[k])&&b[k]>=0)bytes[b.byte][k]=b[k]}
 for(const b of bytes){b.input_connected=engine==='browser-lab'?null:ins.has(b.byte);b.output_connected=outs.has(b.byte)}
 return {c,bytes,ins,outs,degrees,map};
}
function diff(base,now){
 if(!base)return {added:0,removed:0,changed:0,rows:[],available:false};
 const a=new Map(base.pathways.map(p=>[p.key,p])),b=new Map(now.pathways.map(p=>[p.key,p]));
 let added=0,removed=0,changed=0;const rows=[];
 for(const p of now.pathways){const old=a.get(p.key);if(!old){added++;rows.push({...p,before:null,delta:null,state:'New'})}
 else if(old.weight!==p.weight){changed++;rows.push({...p,before:old.weight,delta:p.weight-old.weight,magnitudeDelta:Math.abs(p.weight)-Math.abs(old.weight),state:'Changed'})}}
 for(const p of base.pathways)if(!b.has(p.key)){removed++;rows.push({...p,before:p.weight,weight:null,delta:null,state:'Absent'})}
 return{added,removed,changed,rows,available:true};
}
function demo(){
 // Deterministic synthetic fixture. NOT extracted from any trained Zeddy.
 const groups=[[],[],[],[],[]],inputs=[32,65,66,67,97,98,99,101,105,112,121,46,63,194,195,226,240,159,128,129,147,152],outs=[32,65,66,67,97,98,99,101,105,112,121,46,63,194,195,226,240,159,128,129,147,152,256];
 const edges=[];
 for(let i=0;i<inputs.length;i++){const n=inputs[i];edges.push(['d',n,outs[(i+1)%outs.length],(i%4===0?-1:1)*(.08+(i%9)*.032),i<9?1:2]);edges.push(['i',n,i%9,(i%5===0?-1:1)*(.08+(i%7)*.06),i<13?1:3]);}
 for(let j=0;j<9;j++){edges.push(['r',j,(j+1)%9,.15+j*.035,2]);edges.push(['r',j,j,.17+j*.04,3]);edges.push(['o',j,outs[(j*3)%outs.length],.21+j*.03,2]);edges.push(['o',j,outs[(j*3+4)%outs.length],j%3===0?-.15:.16,3]);}
 edges.push(['o',2,256,.38,2],['d',46,256,.22,2],['i',97,6,-.21,4],['o',6,97,.55,4],['r',1,6,.41,4],['d',63,77,.19,3],['o',3,77,.3,4]);
 const snapshots=[0,25,50,75,100].map((step,k)=>{const pathways=edges.filter(e=>e[4]<=k).map((e,i)=>({key:e.slice(0,3).join(':'),family:e[0],source:e[1],target:e[2],weight:+(e[3]*(.65+k*.25)+(i%7===0?k*.012:0)).toFixed(5)}));
 const bytes=Array.from({length:256},(_,byte)=>({byte,question_count:k&&inputs.includes(byte)?(byte%7+1)*k:null,answer_count:k&&outs.includes(byte)?(byte%4+1)*k:null,input_connected:pathways.some(p=>'di'.includes(p.family)&&p.source===byte),output_connected:pathways.some(p=>'do'.includes(p.family)&&p.target===byte)}));
 return {step,width:k?9:1,weights:pathways.length,pathways,metrics:k?{loss:5.56-k*.063,collapse:.84-k*.08,recurrent_logit_distance:k*.021}: {},xray:{bytes,presented:step}}});
 return validate({schema:'myzeddy-observatory-v1',engine:'android-zeddy',model:'Illustrative sample — not owner data',snapshots,scope:'Synthetic example',sleep:{events:[],more:false}});
}
global.ZParser={validate,read,analyze,diff,demo,HEX,byteLabel,node};
})(window);
