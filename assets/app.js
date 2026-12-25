'use strict';
const $ = id => document.getElementById(id);
const labels = {A:'Ability',B:'Situational judgement',C:'Competencies',D:'Development',E:'Exercises',K:'Knowledge',P:'Personality',S:'Simulation'};
const MAX_TURNS = 8;
let history = [], pending = null, generation = 0, ended = false;
let latestCatalogRequest = 0, catalogOffset = 0;
const pageSize = 12;
const welcome = $('welcome').cloneNode(true);
function text(tag, value, cls) { const el = document.createElement(tag); if(cls) el.className=cls; el.textContent = value; return el; }
function setStatus(ok, message) { $('status').classList.toggle('ready',ok); $('statusText').textContent=message; }
async function health() {
  try { const res=await fetch('/health',{cache:'no-store'}); if(!res.ok) throw Error(); const data=await res.json(); setStatus(true,data.claude_configured?'Catalog + optional Claude':'Local catalog ready'); $('catalogCount').textContent=`${data.catalog_count} saved assessments`; }
  catch {setStatus(false,'Connection unavailable');$('catalogCount').textContent='Catalog connection unavailable';}
}
function buildCard(item) {
  const article=document.createElement('article');article.className='assessment';article.append(text('h3',item.name));
  const tags=document.createElement('div');tags.className='tags';
  for(const code of String(item.test_type).split(/\s+/)){if(!labels[code]) continue;const tag=text('span',labels[code],'tag');tag.dataset.type=code;tags.append(tag);}article.append(tags);
  article.append(text('p',item.description || 'Description unavailable in this saved entry.'));
  if(item.reason&&item.reason!=='From the saved catalog') article.append(text('p',item.reason,'reason'));
  const info=[];if(typeof item.remote_testing==='boolean') info.push(item.remote_testing?'Marked remote':'Not marked remote');else info.push('Remote availability unknown');
  if(item.job_levels?.length) info.push(item.job_levels.slice(0,3).join(', ')+(item.job_levels.length>3?' + more':''));
  article.append(text('p',info.join(' · '),'meta'));
  try { const url=new URL(item.url); if(url.protocol==='https:'&&url.hostname==='www.shl.com'&&url.pathname.startsWith('/products/product-catalog/view/')){const link=text('a','View official product page ↗');link.href=url.href;link.target='_blank';link.rel='noopener noreferrer';article.append(link);} } catch {/* malformed URLs are never rendered as links */}
  return article;
}
function empty(parent,message){const box=document.createElement('div');box.className='empty';const mark=text('div','◎');mark.setAttribute('aria-hidden','true');box.append(mark,text('p',message));parent.replaceChildren(box);}
function renderShortlist(items){$('shortlistCount').textContent=items.length;$('shortlistSummary').textContent=items.length?`${items.length} option${items.length===1?'':'s'} from the latest response.`:'No shortlist in this response.';if(!items.length){empty($('shortlist'),'Ask about a job role or specific skills to see matching options.');return;}$('shortlist').replaceChildren(...items.map(buildCard));}
function addMessage(role,content,loading=false){$('welcome')?.remove();const item=document.createElement('div');item.className=`message ${role}`;if(loading)item.classList.add('loading');const avatar=text('span',role==='user'?'Y':'✦','avatar');avatar.setAttribute('aria-hidden','true');const bubble=document.createElement('div');bubble.className='bubble';bubble.append(text('small',role==='user'?'You':'Assessment advisor'),text('div',content));item.append(avatar,bubble);$('messages').append(item);$('messages').scrollTop=$('messages').scrollHeight;return item;}
function updateControls(){const turns=history.filter(x=>x.role==='user').length;$('turnCount').textContent=`${turns} / ${MAX_TURNS} turns`;$('send').disabled=!!pending||ended;$('query').disabled=!!pending||ended;$('followups').querySelectorAll('button').forEach(btn=>btn.disabled=!!pending||ended);$('query').placeholder=ended?'Start a new conversation to continue.':'e.g. Java developer, 3 years of experience, with SQL skills…';}
function showTab(tab){const library=tab==='library';$('shortlistTab').setAttribute('aria-pressed',String(!library));$('libraryTab').setAttribute('aria-pressed',String(library));$('shortlistPanel').hidden=library;$('libraryPanel').hidden=!library;if(library) loadCatalog(catalogOffset);}
async function send(value){const query=String(value).trim();if(!query||pending||ended)return;if(query.length>4000){$('formStatus').textContent='Please use at most 4000 characters.';return;}
  const id=generation;const controller=new AbortController();pending=controller;$('query').value='';$('formStatus').textContent='';
  const userMessage=addMessage('user',query);const loading=addMessage('assistant','Searching the saved catalog…',true);const nextHistory=[...history,{role:'user',content:query}];updateControls();
  const timer=setTimeout(()=>controller.abort(),25000);
  try{const res=await fetch('/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({messages:nextHistory}),signal:controller.signal});if(!res.ok)throw Error('Request failed');const data=await res.json();if(id!==generation)return;if(typeof data.reply!=='string'||!Array.isArray(data.recommendations))throw Error('Invalid response');loading.remove();addMessage('assistant',data.reply);history=[...nextHistory,{role:'assistant',content:data.reply.slice(0,4000)}];renderShortlist(data.recommendations);$('followups').hidden=!data.recommendations.length;ended=Boolean(data.end_of_conversation)||history.filter(x=>x.role==='user').length>=MAX_TURNS;showTab('shortlist');setStatus(true,data.mode==='claude'?'Claude-assisted order':'Local catalog ready');
  }catch{if(id!==generation)return;loading.remove();userMessage.remove();if(!history.length)$('messages').replaceChildren(welcome.cloneNode(true));$('query').value=query;$('formStatus').textContent='Could not reach the advisor. Your message is ready to retry.';setStatus(false,'Connection unavailable');
  }finally{clearTimeout(timer);if(id===generation){pending=null;updateControls();if(!ended)$('query').focus();}}
}
function reset(){generation++;pending?.abort();pending=null;history=[];ended=false;$('messages').replaceChildren(welcome.cloneNode(true));$('query').value='';$('formStatus').textContent='';$('followups').hidden=true;renderShortlist([]);$('shortlistSummary').textContent='Your recommendations will appear here.';showTab('shortlist');updateControls();$('query').focus();}
async function loadCatalog(offset=0){const ticket=++latestCatalogRequest;catalogOffset=offset;$('libraryStatus').textContent='Searching catalog…';$('prev').disabled=true;$('next').disabled=true;const params=new URLSearchParams({q:$('search').value.trim(),limit:String(pageSize),offset:String(offset),remote:String($('remoteFilter').checked)});if($('typeFilter').value)params.set('test_type',$('typeFilter').value);
  try{const res=await fetch(`/catalog?${params}`);if(!res.ok)throw Error();const data=await res.json();if(ticket!==latestCatalogRequest)return;const end=Math.min(offset+data.items.length,data.total);$('libraryStatus').textContent=data.total?`${offset+1}–${end} of ${data.total} matching assessments`:'No matching assessments';if(data.items.length)$('libraryCards').replaceChildren(...data.items.map(buildCard));else empty($('libraryCards'),'Try a different search or remove a filter.');$('prev').disabled=offset===0;$('next').disabled=end>=data.total;}
  catch{if(ticket!==latestCatalogRequest)return;$('libraryStatus').textContent='Catalog unavailable. Try searching again.';empty($('libraryCards'),'Could not load the saved catalog.');}
}
$('chatForm').addEventListener('submit',ev=>{ev.preventDefault();send($('query').value);});$('query').addEventListener('keydown',ev=>{if(ev.key==='Enter'&&!ev.shiftKey&&!ev.isComposing){ev.preventDefault();send($('query').value);}});document.addEventListener('click',ev=>{const button=ev.target.closest('button[data-prompt]');if(button)send(button.dataset.prompt);});$('reset').addEventListener('click',reset);$('shortlistTab').addEventListener('click',()=>showTab('shortlist'));$('libraryTab').addEventListener('click',()=>showTab('library'));$('catalogForm').addEventListener('submit',ev=>{ev.preventDefault();loadCatalog(0);});$('typeFilter').addEventListener('change',()=>loadCatalog(0));$('remoteFilter').addEventListener('change',()=>loadCatalog(0));$('prev').addEventListener('click',()=>loadCatalog(Math.max(0,catalogOffset-pageSize)));$('next').addEventListener('click',()=>loadCatalog(catalogOffset+pageSize));health();updateControls();
