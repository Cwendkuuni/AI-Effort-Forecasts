// Run with Node.js. Exercise the local calculator logic with a minimal form stub.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const script=fs.readFileSync(__dirname+'/Effort_calculator.html','utf8').split('<script>')[1].split('</script>')[0];
const elements={},document={getElementById(id){return elements[id]??={style:{},validity:{},get valueAsNumber(){return this.value===''?NaN:Number(this.value)}}}};
const ctx=vm.createContext({document});vm.runInContext(script,ctx);
for (const [i,v] of ['95.38','97.38','100.38','100.00','100.00','126,257.50'].entries()){
ctx.set(i);assert.equal(elements.total.textContent,v+' h');console.log(i,v,elements.limit.textContent)}
ctx.set(0);assert.match(elements.test.textContent,/Original estimate/);
elements.g.value=-20;ctx.update();assert.equal(elements.total.textContent,'105.00 h');
elements.a.value=110;ctx.update();assert.equal(elements.results.hidden,true);
ctx.set(0);elements.g.value=-100;ctx.update();assert.equal(elements.results.hidden,true);
ctx.set(6);
assert.equal(elements.total.textContent,'197.77 h');
assert.match(elements.test.textContent,/below 198.88 h/);
assert.match(elements.test.textContent,/1.00 to 1.23 h/);
assert.match(elements.test.textContent,/Original estimate is closer/);
console.log(elements.total.textContent,elements.test.textContent);
ctx.set(7);
assert.equal(elements.total.textContent,'200.77 h');
assert.match(elements.test.textContent,/above 200.38 h/);
console.log(elements.total.textContent,elements.test.textContent);
