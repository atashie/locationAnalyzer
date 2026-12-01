import fs from 'node:fs/promises';
import path from 'node:path';
import vm from 'node:vm';
import assert from 'node:assert/strict';
import {fileURLToPath} from 'node:url';
const dir=path.dirname(fileURLToPath(import.meta.url)),root=path.dirname(dir);
const runner=await fs.readFile(path.join(root,'v2/scripts/run_placement_probe_headless.py'),'utf8');
const reader=runner.match(/READ_CARD_JS = r"""([\s\S]*?)"""/)[1];
const readCase=async(before,text,cell)=>{let time=0;const card={textContent:text},label={textContent:cell};return vm.runInNewContext(reader.replace('%s',JSON.stringify(before)).replace('%d','200'),{document:{getElementById:id=>id==='card'?card:label},Date:{now:()=>time},setTimeout:cb=>{time+=50;cb();}});};
assert.equal((await readCase('previous card','Move the pointer over the map.','')).timed_out,false);
assert.equal((await readCase('same final card','same final card','(row 2, col 2)')).timed_out,true);
assert.equal((await readCase('Move the pointer over the map.','','(row 2, col 2)')).card_text,'');
const doc=JSON.parse(await fs.readFile(path.join(root,'docs/experiments/s3-14-placement-rerun-headless.json'),'utf8'));
const differences=[];
for(const p of doc.the_run.probes){const q=doc.the_real_pointer_pass.probes.find(q=>q.id===p.id);if(q.the_pointer_reaches_the_map_here)for(const field of ['card_text','cell_label'])if(p.hover[field].trim()!==q[field].trim())differences.push([p.id,field]);}
assert.equal(JSON.stringify(differences),'[]');
// These reproduce the assertions of test_a_real_pointer_and_a_synthetic_event_read_the_same_card.
// They are a JavaScript translation, not a pytest execution.
function testAsWritten(doc){const real=doc.the_real_pointer_pass,agreement=doc.do_the_two_kinds_of_pointer_agree;assert.equal(real.ran,true);assert.equal(agreement.compared,true);assert.equal(JSON.stringify(agreement.differences),'[]');assert.equal(JSON.stringify(agreement.probes_the_real_pass_did_not_cover),'[]');assert(agreement.probes_compared>=11);assert(real.probes[0].pointer.dispatched_by.includes('Input.dispatchMouseEvent'));for(const p of real.probes){assert.equal(p.card_was_reset_before_this_probe,true);if(p.the_pointer_reaches_the_map_here){assert(!p.timed_out);assert.notEqual(p.card_text,p.the_card_this_reading_replaced);}}}
testAsWritten(doc);const edited=structuredClone(doc);edited.the_real_pointer_pass.probes[0].card_text='Fabricated disagreement';testAsWritten(edited);edited.the_real_pointer_pass.probes=edited.the_real_pointer_pass.probes.slice(0,1);testAsWritten(edited);
// Exact key-construction algorithm from CARDS_JS.
const parts={},seen={};for(const [base,value] of [['span.note','first'],['span.note','struck'],['span.note#2','innocent']]){seen[base]=(seen[base]||0)+1;parts[seen[base]>1?base+'#'+seen[base]:base]=value;}
assert.equal(parts['span.note#2'],'innocent');
console.log('Saved 11 reachable readings agree. READ_CARD_JS constructions, record-test mutations, and key collision confirmed. No Chrome or Python execution.');
