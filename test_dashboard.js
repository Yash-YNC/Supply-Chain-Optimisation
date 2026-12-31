const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict')
let nodes={},ctx={document:{getElementById:id=>nodes[id]??={}}}
vm.createContext(ctx)
let js=fs.readFileSync('index.html','utf8').split('<script>')[1].split('</script>')[0]
vm.runInContext(js.replace(/go\(0\)\s*$/,''),ctx)
let n=0
for(let j=0;j<5;j++){
 Object.assign(nodes,{u:{value:'10'},l:{value:'25'},w:{value:'All'},service:{value:'95'},abc:{value:'All'},xyz:{value:'All'},vendor:{value:'All'}})
 ctx.go(j)
 const controls=[...nodes.tools.innerHTML.matchAll(/select id="(.*?)">(.+?)<\/select>/g)].map(m=>[m[1],[...m[2].matchAll(/<option>(.*?)<\/option>/g)].map(x=>x[1])])
 function test(i){
  if(i<controls.length){let [id,opts]=controls[i];for(let x of opts){nodes[id].value=x;test(i+1)}return}
  ctx.draw();let html=nodes.result.innerHTML
  assert(!/undefined|NaN|Infinity/.test(html))
  if(j===0&&nodes.w.value==='All'&&nodes.u.value==='10'&&nodes.l.value==='25')assert(html.includes('₹24.27 L')&&html.includes('₹1.29 L'))
  if(j===2&&nodes.service.value==='95'&&[nodes.abc,nodes.xyz,nodes.vendor].every(x=>x.value==='All'))assert(html.includes('₹328.78 L'))
  n++
 }
 test(0)
}
console.log(n+' view and filter states passed. DOM simulated. Browser rendering and downloads excluded.')
