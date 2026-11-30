// Prueba funcional del dashboard (servicio4 y paginas S2/S3) con DOM y fetch simulados.
const fs=require('fs'),vm=require('vm');
function run(name,script,responses){
  const els={};const log=[];
  const el=id=>els[id]||(els[id]={textContent:'',className:'',style:{},hidden:false,disabled:false,value:'',addEventListener(){},classList:{remove(){}}});
  const ctx={document:{getElementById:el,body:{classList:{remove(){},add(){}}}},
   fetch:async(u,o)=>{log.push(u);const r=responses(u,o);return {ok:r.status<400,status:r.status,json:async()=>r.body};},
   setTimeout:()=>{},Date,console,JSON,Math,Error,Promise};
  ctx.window=ctx;vm.createContext(ctx);vm.runInContext(script,ctx);
  return new Promise(r=>setTimeout(()=>r({els,log}),50));
}
(async()=>{
 let ok=true;const t=(c,m)=>{if(!c){console.log('FALLA:',m);ok=false}};
 const s4=[...fs.readFileSync('servicio4/iis/index.html','utf8').matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m=>m[1]).join('\n');
 let r=await run('s4',s4,u=>({status:200,body:{datos:{temperatura:24.5,humedad:50,luz:300,gas:700},ultima:new Date().toISOString(),conectado:true,alarmaSolicitada:false,segundosRestantes:0}}));
 t(r.els.temperatura.textContent==24.5,'S4 temperatura'); t(r.els.gas.textContent==700,'S4 gas');
 t(/sobre el umbral/.test(r.els.gasnotice.textContent),'S4 aviso de gas>600');
 t(/recientes/.test(r.els.connection.textContent),'S4 estado conectado');
 t(/<polyline points="[\d. ,]+"\/>/.test(r.els['spark-temperatura'].innerHTML),'S4 grafico de temperatura');
 t(/<line /.test(r.els['spark-gas'].innerHTML),'S4 linea de umbral de gas');
 r=await run('s4',s4,u=>({status:200,body:{datos:null,ultima:null,conectado:false,alarmaSolicitada:false,segundosRestantes:0}}));
 t(r.els.temperatura.textContent==='Sin lectura','S4 sin datos'); t(r.els.on.disabled===true,'S4 boton ON deshabilitado sin datos');
 r=await run('s4',s4,u=>{throw new Error('red')});
 t(/Sin conexión/.test(r.els.connection.textContent),'S4 sin conexion con IIS');
 // paginas S2 y S3
 for(const f of ['src/servicio2/main.cpp','src/servicio3/main.cpp']){
  const src=fs.readFileSync(f,'utf8').match(/<script>([\s\S]*?)<\/script>/)[1];
  r=await run(f,src,u=>({status:200,body:{temperatura:23.4,humedad:null,luz:512}}));
  t(r.log[0]==='/datos',f+' consulta /datos'); t(r.els.t.textContent==='23.4 °C',f+' temperatura');
  t(r.els.h.textContent==='Sin lectura valida',f+' humedad null'); t(r.els.l.textContent==512,f+' luz');
 }
 console.log(ok?'dashboards OK':'HAY FALLAS');process.exit(ok?0:1);
})();
