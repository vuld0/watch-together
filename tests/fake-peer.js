// stand-in for PeerJS: same calls, messages travel over BroadcastChannel
(()=>{const bus=new BroadcastChannel('fake');const peers={},conns={};
const em=o=>{o.h={};o.on=(e,f)=>(o.h[e]||=[]).push(f);o.emit=(e,x)=>(o.h[e]||[]).forEach(f=>f(x));return o};
const conn=(cid,side,meta)=>{const c=em({open:false,metadata:meta});const key=cid+side,other=cid+(side==='a'?'b':'a');
c.send=d=>bus.postMessage({to:other,k:'data',d});c.close=()=>{if(!conns[key])return;delete conns[key];c.open=false;bus.postMessage({to:other,k:'close'});c.emit('close')};conns[key]=c;return c};
// calls: no real WebRTC, each side just receives a generated picture once answered
const medias={};
const picture=()=>{const c=document.createElement('canvas');c.width=64;c.height=48;const g=c.getContext('2d');let n=0;setInterval(()=>{g.fillStyle=n++%2?'teal':'navy';g.fillRect(0,0,64,48)},100);return c.captureStream(10)};
const media=(cid,side,from)=>{const call=em({peer:from}),key=cid+side,other=cid+(side==='a'?'b':'a');
call.close=()=>{if(!medias[key])return;delete medias[key];bus.postMessage({to:other,k:'hang'});call.emit('close')};return medias[key]=call};
window.Peer=function(id){const p=em({id:id||'g'+Math.random().toString(36).slice(2),destroyed:false,disconnected:false});peers[p.id]=p;
p.calls={};
p.call=to=>{const cid=Math.random().toString(36).slice(2),c=media(cid,'a',to);bus.postMessage({k:'call',host:to,from:p.id,cid});return c};
p.destroy=()=>{p.destroyed=true;delete peers[p.id]};p.reconnect=()=>{};
p.connect=(to,o)=>{const cid=Math.random().toString(36).slice(2),c=conn(cid,'a',o.metadata);c.peer=to;bus.postMessage({k:'offer',host:to,cid,from:p.id,meta:o.metadata});return c};
setTimeout(()=>p.emit('open'),50);return p};
bus.onmessage=async({data:m})=>{
if(m.k==='call'){const p=peers[m.host];if(!p)return;const c=media(m.cid,'b',m.from);
c.answer=()=>{bus.postMessage({to:m.cid+'a',k:'answer'});setTimeout(()=>c.emit('stream',picture()),30)};p.emit('call',c);return}
if(m.k==='answer'){medias[m.to]?.emit('stream',picture());return}
if(m.k==='hang'){const c=medias[m.to];if(c){delete medias[m.to];c.emit('close')}return}
if(m.k==='offer'){const p=peers[m.host];if(!p)return;const c=conn(m.cid,'b',m.meta);c.peer=m.from;p.emit('connection',c);setTimeout(()=>{c.open=true;c.emit('open');bus.postMessage({to:m.cid+'a',k:'open'})},30);return}
const c=conns[m.to];if(!c)return;if(m.k==='open'){c.open=true;c.emit('open')}else if(m.k==='data')setTimeout(()=>c.emit('data',m.d),120);else{delete conns[m.to];c.open=false;c.emit('close')}};
})();
