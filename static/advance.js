'use strict';(()=>{
const q=(s,r=document)=>r.querySelector(s),qa=(s,r=document)=>[...r.querySelectorAll(s)];
const top=q('.top');const toggle=document.createElement('button');toggle.type='button';toggle.className='theme-toggle';
const setTheme=d=>{document.body.classList.toggle('dark',d);toggle.textContent=d?'☀️ Light':'🌙 Dark';localStorage.setItem('insightflow-theme',d?'dark':'light');};
toggle.addEventListener('click',()=>setTheme(!document.body.classList.contains('dark')));if(top)top.appendChild(toggle);setTheme(localStorage.getItem('insightflow-theme')==='dark');
const runBtn=qa('button').find(b=>b.textContent.trim()==='Run analysis');const qBox=q('textarea');
const chips=['Which product and region lead total revenue?','Show revenue outliers','Which department leads total salary?'];
if(qBox){const wrap=document.createElement('div');wrap.className='prompt-chips';wrap.innerHTML=chips.map(c=>'<button type="button">'+c+'</button>').join('');qBox.parentElement.insertBefore(wrap,qBox);wrap.addEventListener('click',e=>{if(e.target.tagName==='BUTTON'){qBox.value=e.target.textContent;qBox.focus();qBox.dispatchEvent(new Event('input',{bubbles:true}));}});}
const steps=['Planner','Analyst','Research','Evaluator','Report'];const icons=['1','2','3','4','5'];
const pipe=document.createElement('div');pipe.className='pipeline';pipe.innerHTML=steps.map((s,i)=>'<div class="pstep" data-i="'+i+'"><span>'+icons[i]+'</span><b>'+s+'</b><small>stage</small></div>'+(i<4?'<i class="plink"></i>':'')).join('');
if(runBtn){const card=runBtn.closest('.card')||runBtn.parentElement;card.appendChild(pipe);}
window.addEventListener('analysis-status',e=>qa('.pstep',pipe).forEach(el=>{el.querySelector('small').textContent=e.detail;el.classList.toggle('done',e.detail==='returned');}));

const aside=q('aside');const drop=document.createElement('div');drop.className='dropzone';drop.innerHTML='<b>📂 Drag & drop dataset</b><span>CSV / Excel — or click to browse</span>';if(aside)aside.appendChild(drop);
const fileInput=q('input[type=file]');drop.addEventListener('click',()=>fileInput&&fileInput.click());
async function upload(file){if(!file)return;drop.innerHTML='<b>⏳ Uploading '+escapeHTML(file.name)+'…</b>';const fd=new FormData();fd.append('file',file);const r=await fetch('/api/upload',{method:'POST',body:fd});if(r.ok){drop.innerHTML='<b>✅ '+escapeHTML(file.name)+' loaded</b><span>Refreshing workspace…</span>';setTimeout(()=>location.reload(),700);}else{drop.innerHTML='<b>⚠️ Upload failed</b><span>Try a CSV or Excel file</span>';}}
['dragenter','dragover'].forEach(ev=>addEventListener(ev,e=>{e.preventDefault();document.body.classList.add('dragging');}));['dragleave','drop'].forEach(ev=>addEventListener(ev,e=>{e.preventDefault();if(ev==='drop'||e.relatedTarget===null)document.body.classList.remove('dragging');}));
addEventListener('drop',e=>upload(e.dataTransfer.files[0]));drop.addEventListener('drop',e=>{e.stopPropagation();upload(e.dataTransfer.files[0]);});
const tabBtns=qa('button').filter(b=>['Report','Charts','Data','History'].includes(b.textContent.trim()));
if(tabBtns.length){const bar=tabBtns[0].parentElement;bar.classList.add('sliding-tabs');const ind=document.createElement('i');ind.className='tab-indicator';bar.appendChild(ind);const move=()=>{const a=tabBtns.find(b=>b.classList.contains('active'))||tabBtns[0];ind.style.left=a.offsetLeft+'px';ind.style.width=a.offsetWidth+'px';};tabBtns.forEach(b=>b.addEventListener('click',()=>setTimeout(move,30)));addEventListener('resize',move);setTimeout(move,350);}
const search=document.createElement('input');search.className='data-search';search.type='search';search.placeholder='🔍 Search rows in this dataset…';search.setAttribute('aria-label','Search data rows');
function mountSearch(){const table=q('table');if(!table||search.isConnected)return;table.parentElement.insertBefore(search,table);search.addEventListener('input',()=>{const v=search.value.toLowerCase();qa('tbody tr',table).forEach(tr=>tr.style.display=tr.textContent.toLowerCase().includes(v)?'':'none');});}
mountSearch();new MutationObserver(mountSearch).observe(document.body,{childList:true,subtree:true});
// download-pdf is attached only to a completed report.
})();
