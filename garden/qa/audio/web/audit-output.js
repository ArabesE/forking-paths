// Observe the existing audio destination and tee its signal to a recorder.
window.audioAudit={contexts:[],events:[],buffers:[]};
const graph=new WeakMap();
const sourceIds=new WeakMap();
let sourceSeq=0;
const bufferIds=new WeakMap();
let bufferSeq=0;
for(const method of ['start','stop']){
 const orig=AudioBufferSourceNode.prototype[method];
 AudioBufferSourceNode.prototype[method]=function(...args){
    if(!sourceIds.has(this)){ sourceIds.set(this,++sourceSeq); audioAudit.buffers.push(this); }
    if (this.buffer && !bufferIds.has(this.buffer)) bufferIds.set(this.buffer,++bufferSeq);
    audioAudit.events.push({event:method,id:sourceIds.get(this),buffer:bufferIds.get(this.buffer),at:this.context.currentTime,
                            args,duration:this.buffer?.duration});
    return orig.apply(this,args);
 };
}
const originalConnect=AudioNode.prototype.connect;
AudioNode.prototype.connect=function(target,...rest){
  const value=originalConnect.call(this,target,...rest);
  graph.set(this,target);
  if(target===this.context.destination){
    const ctx=this.context;
    let item=window.audioAudit.contexts.find(x=>x.ctx===ctx);
    if(!item){
      const destination=ctx.createMediaStreamDestination();
      const analyser=ctx.createAnalyser();
      const recorder=new MediaRecorder(destination.stream,{mimeType:'audio/webm;codecs=opus',audioBitsPerSecond:128000});
      item={ctx,destination,analyser,recorder,parts:[]};
      window.audioAudit.contexts.push(item);
      recorder.ondataavailable=e=>{if(e.data.size)item.parts.push(e.data)};
    }
    originalConnect.call(this,item.destination);
    originalConnect.call(this,item.analyser);
  }
  return value;
};
window.beginAudit=()=>{
  const obj=window.audioAudit.contexts.find(x=>x.ctx===renpyAudio.context);
  if(!obj) return false;
  if(obj.recorder.state==='inactive'){
    obj.recorder.start(350);
    window.audioAudit.started=performance.now();
  }
  return true;
};
window.endAudit=()=>new Promise(resolve=>{
  const obj=window.audioAudit.contexts.find(x=>x.ctx===renpyAudio.context);
  obj.recorder.onstop=async ()=>{
    const reader=new FileReader();
    reader.onload=()=>resolve(reader.result.split(',')[1]);
    reader.readAsDataURL(new Blob(obj.parts,{type:'audio/webm'}));
  };
  obj.recorder.stop();
});
window.auditTransport=()=>{
  const ctx=renpyAudio.context;
  const channels=Array.from({length:16},(_,i)=>({id:i,name:renpyAudio.playing_name(i),position_ms:renpyAudio.get_pos(i)}));
  const obj=window.audioAudit.contexts.find(x=>x.ctx===ctx);
  let peak=0;
  if(obj){
    const amp=new Float32Array(obj.analyser.fftSize);
    obj.analyser.getFloatTimeDomainData(amp);
    for(const x of amp)peak=Math.max(peak,Math.abs(x));
  }
  const paths=audioAudit.buffers.map(node=>{
    const id=sourceIds.get(node), gains=[]; let n=node;
    for(let i=0;i<12 && n;i++,n=graph.get(n))if(n instanceof GainNode)gains.push(n.gain.value);
    return {id,gains};
  });
  return {paths,t:performance.now()/1000,audio_time:ctx.currentTime,state:ctx.state,peak,channels:channels.filter(c=>c.name)};
}
