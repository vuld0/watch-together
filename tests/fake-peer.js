// stand-in for PeerJS: same calls, messages travel over BroadcastChannel
(()=>{const bus=new BroadcastChannel('fake');const peers={},conns={};
const em=o=>{o.h={};o.on=(e,f)=>(o.h[e]||=[]).push(f);o.emit=(e,x)=>(o.h[e]||[]).forEach(f=>f(x));return o};
const conn=(cid,side,meta)=>{const c=em({open:false,metadata:meta});const key=cid+side,other=cid+(side==='a'?'b':'a');
c.send=d=>bus.postMessage({to:other,k:'data',d});c.close=()=>{if(!conns[key])return;delete conns[key];c.open=false;bus.postMessage({to:other,k:'close'});c.emit('close')};conns[key]=c;return c};
window.Peer=function(id){const p=em({id:id||'g'+Math.random().toString(36).slice(2),destroyed:false,disconnected:false});peers[p.id]=p;
p.destroy=()=>{p.destroyed=true;delete peers[p.id]};p.reconnect=()=>{};
p.connect=(to,o)=>{const cid=Math.random().toString(36).slice(2),c=conn(cid,'a',o.metadata);bus.postMessage({k:'offer',host:to,cid,meta:o.metadata});return c};
setTimeout(()=>p.emit('open'),50);return p};
bus.onmessage=({data:m})=>{if(m.k==='offer'){const p=peers[m.host];if(!p)return;const c=conn(m.cid,'b',m.meta);p.emit('connection',c);setTimeout(()=>{c.open=true;c.emit('open');bus.postMessage({to:m.cid+'a',k:'open'})},30);return}
const c=conns[m.to];if(!c)return;if(m.k==='open'){c.open=true;c.emit('open')}else if(m.k==='data')setTimeout(()=>c.emit('data',m.d),120);else{delete conns[m.to];c.open=false;c.emit('close')}};
})();
