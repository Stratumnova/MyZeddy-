(function(g){
'use strict';
const W=880,H=500, P=g.ZParser;
const color={bg:0x071820,grid:0x19313a,mint:0x79e8bd,red:0xff9989,zero:0x9db3bd,gold:0xeccb83,node:0x14343d};
function displayNode(id){const [kind,raw]=id.split(':'),n=+raw;return kind==='h'?'H'+n:kind==='feature'?'F'+n:P.byteLabel(n)}
class BrainScene extends Phaser.Scene{
 constructor(){super('brain-scene');this.records=[];this.showFlow=false;this.edges=[];this.nodes=[];this.labels=[];this.motion=[]}
 create(){
 this.g=this.add.graphics();this.fx=this.add.graphics().setDepth(10);this.cameras.main.setBackgroundColor('#071820');
 this.input.on('pointerdown',p=>{this.start={x:p.x,y:p.y,sx:this.cameras.main.scrollX,sy:this.cameras.main.scrollY};this.drag=false});
 this.input.on('pointermove',p=>{if(!p.isDown||!this.start)return;const dx=p.x-this.start.x,dy=p.y-this.start.y;if(Math.hypot(dx,dy)>6)this.drag=true;if(this.drag){const c=this.cameras.main;c.scrollX=this.start.sx-dx/c.zoom;c.scrollY=this.start.sy-dy/c.zoom}});
 this.input.on('pointerup',p=>{if(this.drag||!this.start){this.start=null;return}this.start=null;const point=this.cameras.main.getWorldPoint(p.x,p.y);
 let best=this.nodes.find(n=>Math.hypot(point.x-n.x,point.y-n.y)<16);if(best){this.callbacks?.node(best.id);return}
 let edge=null,min=12;for(const e of this.edges)for(const q of e.points){const d=Math.hypot(q.x-point.x,q.y-point.y);if(d<min){min=d;edge=e.p}}if(edge)this.callbacks?.edge(edge.key);
 });
 this.input.on('wheel',(_p,_objs,_dx,dy)=>this.zoom(dy>0?.88:1.13));
 this.draw();g.__brainReady=true;
 }
 set(records,selected,callbacks){this.records=records;this.selected=selected;this.callbacks=callbacks;if(this.g)this.draw()}
 setFlow(on){this.showFlow=on;if(!on)this.fx?.clear()}
 zoom(f){const cam=this.cameras?.main;if(cam)cam.setZoom(Phaser.Math.Clamp(cam.zoom*f,.7,2.4))}
 reset(){const cam=this.cameras?.main;if(cam){cam.setZoom(1);cam.setScroll(0,0)}}
 text(x,y,t,style={}){const obj=this.add.text(x,y,t,{fontFamily:'Arial, sans-serif',fontSize:'12px',color:'#9db3bd',...style});this.labels.push(obj);return obj}
 draw(){
 if(!this.g)return;this.g.clear();this.fx.clear();for(const t of this.labels)t.destroy();this.labels=[];this.nodes=[];this.edges=[];
 this.g.lineStyle(1,color.grid,.85);for(let x=0;x<W;x+=44)this.g.lineBetween(x,0,x,H);for(let y=0;y<H;y+=44)this.g.lineBetween(0,y,W,y);
 let columns=[[],[],[]];const map=new Map();for(const p of this.records){for(const side of [0,1]){const id=P.node(p,side);if(map.has(id))continue;const group=id.startsWith('out:')?2:id.startsWith('h:')?1:0;columns[group].push(id);map.set(id,true)}}
 const x=[112,440,768],top=68,usable=392;columns.forEach((col,j)=>{col.sort((a,b)=>+a.split(':')[1]-+b.split(':')[1]);this.g.fillStyle(0x0c2530,.72);this.g.fillRoundedRect(x[j]-81,44,162,438,16);this.text(x[j],18,['INPUT BYTES / FEATURES','HIDDEN STATE','OUTPUT BYTES / STOP'][j],{fontSize:'13px',fontStyle:'bold',color:'#c4d6db'}).setOrigin(.5,0);col.forEach((id,i)=>{const y=top+usable*(i+.5)/Math.max(col.length,1);const n={id,x:x[j],y};this.nodes.push(n);map.set(id,n)})});
 if(!this.records.length){this.text(W/2,H/2,'No connected pathways in this view',{fontSize:'23px',color:'#b4c6cb'}).setOrigin(.5);return}
 for(const p of this.records){const a=map.get(P.node(p,0)),b=map.get(P.node(p,1));if(!a||!b)continue;const same=a.x===b.x;let points=[];const bend=same?Math.min(116,50+Math.abs(a.y-b.y)*.3):Math.abs(b.x-a.x)*.43;
 for(let k=0;k<=40;k++){const t=k/40,mt=1-t;const ax=a.x,ay=a.y,bx=b.x,by=b.y;const c1x=ax+bend,c2x=same?bx+bend:bx-bend,c1y=ay+(a.id===b.id?-38:0),c2y=by+(a.id===b.id?38:0);points.push({x:mt**3*ax+3*mt*mt*t*c1x+3*mt*t*t*c2x+t**3*bx,y:mt**3*ay+3*mt*mt*t*c1y+3*mt*t*t*c2y+t**3*by})}
 const picked=p.key===this.selected;const c=picked?color.gold:p.weight>0?color.mint:p.weight<0?color.red:color.zero;
 this.g.lineStyle(picked?3:Math.min(3,.8+Math.abs(p.weight)*2.7),c,picked?1:.40+Math.min(.35,Math.abs(p.weight)*.2));this.g.beginPath();this.g.moveTo(points[0].x,points[0].y);for(const pt of points.slice(1))this.g.lineTo(pt.x,pt.y);this.g.strokePath();
 // small directional arrowhead before target (the node covers final segment).
 const k=36,cur=points[k],prev=points[k-1],ang=Math.atan2(cur.y-prev.y,cur.x-prev.x);this.g.fillStyle(c,picked?1:.65);this.g.fillTriangle(cur.x,cur.y,cur.x-7*Math.cos(ang-.6),cur.y-7*Math.sin(ang-.6),cur.x-7*Math.cos(ang+.6),cur.y-7*Math.sin(ang+.6));this.edges.push({p,points,c});
 }
 for(const n of this.nodes){const isHidden=n.id.startsWith('h:'),isStop=n.id==='out:256';this.g.fillStyle(isStop?0x72582d:color.node,1);this.g.lineStyle(1.5,isStop?color.gold:0x53737c,1);this.g.fillCircle(n.x,n.y,8);this.g.strokeCircle(n.x,n.y,8);
 let offset=isHidden?11:n.id.startsWith('out:')?11:-11;const t=this.text(n.x+offset,n.y,displayNode(n.id),{fontSize:columns.some(c=>c.length>25)?'10px':'12px',color:isStop?'#ffe2a8':'#dbebe8'});t.setOrigin(offset<0?1:0,.5);
 }
 }
 update(time){if(!this.showFlow||!this.fx)return;this.fx.clear();for(let i=0;i<Math.min(14,this.edges.length);i++){const e=this.edges[i],n=Math.floor(((time/1400+i*.117)%1)*(e.points.length-1)),p=e.points[n];this.fx.fillStyle(e.c,.95);this.fx.fillCircle(p.x,p.y,3)}}
}
let scene=new BrainScene(),game;
function init(){
 if(game)return;
 game=new Phaser.Game({type:Phaser.CANVAS,parent:'brain',width:W,height:H,backgroundColor:'#071820',scene:[scene],scale:{mode:Phaser.Scale.FIT,autoCenter:Phaser.Scale.CENTER_BOTH},render:{antialias:true,roundPixels:false},banner:false,audio:{noAudio:true}});
}
g.ZBrain={init,set:(r,s,cb)=>scene.set(r,s,cb),zoom:f=>scene.zoom(f),reset:()=>scene.reset(),motion:b=>scene.setFlow(b),refresh:()=>{if(game?.canvas&&scene.g)game.scale.refresh()},displayNode};
})(window);
