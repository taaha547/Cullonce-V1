// Functional controls extend the existing gallery; no frontend framework.
const nav=document.createElement('aside');nav.id='navigation';
nav.innerHTML=`<h2>Project workspace</h2><p id="savedState">Changes save automatically</p>
<label for="collections">Switch selection</label><select id="collections"></select>
<input id="collectionName" aria-label="Collection name" placeholder="Album / Highlights / Portfolio">
<button id="newCollection">Create separate selection</button><button id="cloneCollection">Duplicate choices</button><button id="renameCollection">Rename current</button>
<hr><button id="undo">Undo</button><button id="redo">Redo</button>
<p id="logicalCount"></p><p id="resourceUse" class="muted"></p>`;
document.body.insertBefore(nav,document.querySelector('main'));
const nextStep=document.createElement('button');nextStep.className='primary';nextStep.id='nextStep';nextStep.hidden=true;document.querySelector('main').insertBefore(nextStep,$('projectControls'));

const css=document.createElement('style');css.textContent=`#navigation{position:fixed;top:80px;bottom:0;left:0;width:215px;padding:16px;overflow:auto;border-right:1px solid #38404a}#navigation h2{font-size:17px}#navigation input,#navigation select,#navigation button{width:100%;box-sizing:border-box;margin-bottom:8px;font-size:14px}main{margin-left:250px}#coverage input{width:65px}#coverage label{display:inline}#reviewGuide{padding:15px;border:1px solid #64717b;margin:16px 0}@media(max-width:800px){#navigation{position:static;width:auto}main{margin-left:0}}`;document.head.append(css);
const labels={all:'All imported photos',selected:'Photos to export',review:'Close calls to compare',unselected:'Photos left out',recommended:'Recommended keepers',other:'Other usable shots',unsuitable:'Possibly unusable shots',rejected:'Photos I excluded',missing:'Missing originals'};
$('filter').replaceChildren(...Object.entries(labels).map(([key,label])=>new Option(label,key)));
const viewLabel=document.createElement('label');
viewLabel.textContent='Show ';viewLabel.htmlFor='filter';$('filter').before(viewLabel);viewLabel.append($('filter'));
const selectButton=$('select');
const manage=document.createElement('details');const heading=document.createElement('summary');heading.textContent='Saved selections';manage.append(heading);nav.append(manage);const help=document.createElement('p');help.textContent='Keep another shortlist from this shoot, such as a client album or portfolio.';manage.append(help,nav.querySelector('label[for=collections]'),$('collections'));for(const id of ['collectionName','newCollection','cloneCollection','renameCollection'])manage.append($(id));
const coverage=document.createElement('section');
coverage.id='coverage';
coverage.innerHTML='<h3>Who should be in your selection?</h3><p>Choose anyone you want included in at least one photo.</p><div id="portraits"></div><details><summary>Set minimums for moments and subjects</summary><div id="sceneFields"></div></details>';
$('selectionSettings').append(coverage,selectButton);
let portraitUrls=[],portraitSignature='';
function displayCoverage(){
 const signature=JSON.stringify([state.project,state.active_collection,state.engine_ready,state.people,state.requirements?.people]);
 if(signature===portraitSignature)return;
 portraitSignature=signature;
 for(const url of portraitUrls)URL.revokeObjectURL(url);
 portraitUrls=[];
 const panel=$('portraits');panel.replaceChildren();
 const people=[...(state.people?.persons||[])].sort((a,b)=>b.face_count-a.face_count||a.id-b.id);
 for(const person of people){
   const tile=document.createElement('label'),image=document.createElement('img'),check=document.createElement('input'),caption=document.createElement('span');
   const minimum=Number(state.requirements?.people?.[person.id]||0);
   check.type='checkbox';check.checked=minimum>0;check.dataset.key=person.id;check.dataset.minimum=Math.max(1,minimum);
   image.alt='';caption.textContent=person.name||'Include';
   tile.append(image,check,caption);panel.append(tile);
   // Preserve precise quotas from saved selections. Editing a quota is optional.
   const quota=document.createElement('input');quota.type='number';quota.min=1;quota.value=check.dataset.minimum;
   const detail=document.createElement('details'),title=document.createElement('summary'),quantity=document.createElement('label');
   title.textContent='Minimum: '+quota.value;quantity.textContent='At least ';quantity.append(quota,' photos');detail.append(title,quantity);detail.hidden=!check.checked;
   const card=document.createElement('div');tile.before(card);card.append(tile,detail);
   check.onchange=()=>{detail.hidden=!check.checked};
   quota.oninput=()=>{check.dataset.minimum=Math.max(1,Number(quota.value)||1);title.textContent='Minimum: '+check.dataset.minimum};
   fetch('/api/person-preview?id='+person.id,{headers:{'X-Studio-Token':token}}).then(async response=>{
     if(!response.ok)throw Error();const blob=await response.blob();if(!image.isConnected)return;
     const url=URL.createObjectURL(blob);portraitUrls.push(url);image.src=url;
   }).catch(()=>{if(!person.name){caption.textContent='Portrait unavailable';check.disabled=!check.checked;}});
 }
 coverage.querySelector('h3').hidden=!people.length;coverage.querySelector('p').hidden=!people.length;
}
const guide=document.createElement('section');guide.id='reviewGuide';$('review').insertBefore(guide,$('gallery'));
const camera=document.createElement('select');camera.id='cameraFilter';camera.setAttribute('aria-label','Filter by camera');camera.onchange=()=>{page=0;render()};document.querySelector('.toolbar').append(camera);
const timeline=document.createElement('button');timeline.textContent='Sort by capture time';timeline.dataset.readonly='1';let chronological=false;timeline.onclick=()=>{chronological=!chronological;timeline.textContent=chronological?'Sort by filename':'Sort by capture time';render()};document.querySelector('.toolbar').append(timeline);
const files=document.createElement('details');files.innerHTML=`<summary>File pairs, camera clocks and missing files</summary>
<button id="pairFiles">Find RAW/JPEG pairs and sidecars</button><p id="pairSummary"></p>
<p>Clock corrections update catalogue capture times and burst grouping without AI reanalysis or changes to original files.</p>
<select id="clockCamera" aria-label="Camera to correct"></select><input id="clockSeconds" aria-label="Clock correction in seconds" type="number" value="0"><button id="saveClock">Save clock correction</button><button id="resumeClock">Resume clock correction</button>
<p>For files moved into a new folder, select the old source and enter the new folder. The old parent folders must remain readable. Every replacement must match the original file hash. No files are moved or deleted.</p>
<select id="oldRoot" aria-label="Missing source folder"></select><input id="newRoot" aria-label="New source folder" placeholder="New folder location"><button id="relink">Recover moved files</button><button id="recover">Resume interrupted recovery</button>
<p>Restore older project decisions into a new folder. Current analysis is reused; the existing project is preserved.</p><select id="backups" aria-label="Project backup"></select><input id="restoreDestination" aria-label="Restored project folder" placeholder="New recovery project folder"><button id="restoreProject">Restore separate project</button>`;
$('review').append(files);
const companionLabel=document.createElement('label');companionLabel.innerHTML='<input type="checkbox" id="companions" checked> Include verified RAW companions and existing metadata sidecars';$('destination').parentElement.before(companionLabel);
function options(id,items){const e=$(id),old=e.value;e.replaceChildren();for(const [value,label] of items)e.add(new Option(label,value));if([...e.options].some(o=>o.value===old))e.value=old;}
function workflowPhotos(){let photos=state.photos||[];if($('cameraFilter').value)photos=photos.filter(p=>(p.data?.camera_model||'Unknown camera')===$('cameraFilter').value);if(chronological)photos=[...photos].sort((a,b)=>(a.corrected_time||a.data?.date_taken||'').localeCompare(b.corrected_time||b.data?.date_taken||''));return photos;}
$('collections').onchange=()=>run('collection',{collection_id:Number($('collections').value)});
$('newCollection').onclick=()=>run('collection',{name:$('collectionName').value});$('cloneCollection').onclick=()=>run('collection',{name:$('collectionName').value,clone:true});$('renameCollection').onclick=()=>run('rename_collection',{name:$('collectionName').value});
$('undo').onclick=()=>run('history');$('redo').onclick=()=>run('history',{redo:true});$('pairFiles').onclick=()=>run('pair_files');
$('clockCamera').onchange=()=>{$('clockSeconds').value=state.camera_offsets?.[$('clockCamera').value]||0};$('saveClock').onclick=()=>run('camera_offset',{camera:$('clockCamera').value,seconds:Number($('clockSeconds').value)});
$('resumeClock').onclick=()=>run('camera_offset',{camera:state.clock_pending.camera,seconds:state.clock_pending.seconds});
$('restoreProject').onclick=()=>run('restore_project',{backup:$('backups').value,destination:$('restoreDestination').value});
$('relink').onclick=()=>run('relink',{old_root:$('oldRoot').value,new_root:$('newRoot').value});$('recover').onclick=()=>run('recover');
$('select').onclick=()=>{const requirements={people:{},scenes:{}};document.querySelectorAll('#portraits input:checked').forEach(e=>requirements.people[e.dataset.key]=Number(e.dataset.minimum));document.querySelectorAll('#sceneFields input').forEach(e=>{if(Number(e.value)>0)requirements[e.dataset.kind][e.dataset.key]=Number(e.value)});run('select',{target:Number($('target').value),requirements})};
$('destination').hidden=true;
$('export').onclick=async()=>{try{const directory=await pick('destination');if(directory)await api('export',{directory,include_companions:$('companions').checked})}catch(e){$('error').textContent=e.message}};
let lastSelectedRevision=-1;
let workflowSignature='',currentCollection=null,reviewSignature='',workspaceProject=null,guideUrls=[];
function updateWorkflow(){
 nav.querySelector('h2').textContent=state.project?.split(/[\\/]/).pop() || 'Project workspace';
 $('diagnostics').append($('resourceUse'));
 const recent=$('continueProject');recent.hidden=!!state.project||!state.recent_project;
 recent.onclick=()=>run('open',{directory:state.recent_project});
 const menu=$('projectMenu'),importButton=$('choosePhotos');
 if(state.project && state.photos?.length && importButton.parentNode!==menu){
   menu.append(importButton);importButton.classList.remove('primary');importButton.textContent='Add photo folder';
 }
 if(!state.photos?.length && importButton.parentNode===menu){
   $('folderActions').prepend(importButton);importButton.classList.add('primary');importButton.textContent='Choose photo folder';
 }
 if(!state.project){nav.hidden=true;nextStep.hidden=true;$('importControls').hidden=true;return}nav.hidden=false;$('importControls').hidden=false;if(workspaceProject!==state.project){workspaceProject=state.project;currentCollection=null;reviewSignature='';$('projectControls').open=false;$('importControls').open=!(state.photos||[]).length;}
 const sig=state.revision;
 nextStep.hidden=state.busy||!(state.photos||[]).length;nextStep.disabled=state.busy;
 const primaryPhotos=(state.photos||[]).filter(p=>!p.paired_with),pending=primaryPhotos.some(p=>!p.data&&p.decision!=='exclude'),reviewCount=primaryPhotos.filter(p=>p.category==='review').length;
 const hasSelection=primaryPhotos.some(p=>p.selected);
 const analysed=primaryPhotos.some(p=>p.data);
 const filter=$('filter');
 for(const option of filter.options){
   const key=option.value;
   option.hidden=(!hasSelection && !['all','missing'].includes(key)) || (key==='missing'&&!primaryPhotos.some(p=>p.missing));
 }
 $('stageTitle').textContent=state.busy && !analysed?'Your imported photos':!hasSelection?'Choose your keepers':'Your shortlist';
 manage.hidden=!analysed;
 if(!primaryPhotos.length){nextStep.textContent='Import your photographs';nextStep.onclick=()=>{$('importControls').open=true;$('source').focus()};}
 else if(!state.engine_ready){nextStep.textContent=primaryPhotos.some(p=>p.data)?'Open saved photographs':'Analyse this shoot';nextStep.onclick=()=>run(primaryPhotos.some(p=>p.data)?'refresh':'analyse');}
 else if(pending){nextStep.textContent='Resume analysis';nextStep.onclick=()=>run('analyse');}
 else if(!hasSelection){nextStep.hidden=true;$('selectionSettings').open=true;}
 else if(reviewCount){nextStep.textContent=`Compare ${reviewCount} close ${reviewCount===1?'call':'calls'}`;nextStep.onclick=()=>{$('filter').value='review';related=null;page=0;render();guide.scrollIntoView({block:'start'})};}
 else {nextStep.textContent='Export this collection';nextStep.onclick=()=>{$('export').click()};}
 if(currentCollection!==state.active_collection){$('filter').value=hasSelection?'selected':'all';$('selectionSettings').open=!(state.photos||[]).some(p=>p.selected);currentCollection=state.active_collection;$('target').dataset.edited='';$('target').value=state.target||Math.max(1,Math.ceil(primaryPhotos.length/2));related=null;page=0;render();}
 if(sig!==workflowSignature){workflowSignature=sig;options('collections',(state.collections||[]).map(c=>[String(c.id),c.name]));$('collections').value=String(state.active_collection);
  const cameras=[...new Set((state.photos||[]).map(p=>p.data?.camera_model||'Unknown camera'))];options('cameraFilter',[['','All cameras'],...cameras.map(x=>[x,x])]);options('clockCamera',cameras.map(x=>[x,x]));options('oldRoot',(state.sources||[]).map(x=>[x,x]));options('backups',(state.backups||[]).map(x=>[x,x.split(/[\\/]/).pop()]));
  displayCoverage();$('sceneFields').replaceChildren();
  const fields=[...(state.scenes||[]).map(s=>['scenes',s.coverage_key,'Scene '+(s.scene_id+1)+' · '+s.start]),...[...new Set((state.photos||[]).map(p=>p.data?.category).filter(Boolean))].map(x=>['scenes',x,'Subject: '+x])];
  for(const [kind,key,label]of fields){const line=document.createElement('div'),text=document.createElement('label'),input=document.createElement('input');input.type='number';input.min='0';input.value=state.requirements?.[kind]?.[key]||0;input.dataset.kind=kind;input.dataset.key=key;input.setAttribute('aria-label',label+' minimum');text.textContent=label+' ';text.append(input);line.append(text);$('sceneFields').append(line)}
 }
 $('savedState').textContent=state.busy?'Processing… completed decisions remain saved':'All completed changes saved';$('logicalCount').textContent=`${(state.photos||[]).length-Object.values(state.pairs||{}).flat().length} logical photographs`;
 $('pairSummary').textContent=`${Object.keys(state.pairs||{}).length} pairs. ${(state.pairing_ambiguities||[]).length} ambiguous or unavailable associations.`;$('recover').hidden=!state.recovery_pending;
 $('resumeClock').hidden=!state.clock_pending;
 if(state.metrics)$('resourceUse').textContent=`Last task: ${state.metrics.wall_seconds}s · observed peak ${(state.metrics.peak_process_tree_rss_bytes/1073741824).toFixed(2)} GiB across owned processes`;
 if(state.action==='select' && !state.busy && !state.error && state.revision!==lastSelectedRevision){
   lastSelectedRevision=state.revision;$('selectionSettings').open=false;$('filter').value='selected';page=0;render();
 }
 const queue=(state.photos||[]).filter(p=>p.category==='review'&&!p.paired_with);const reviewSig=JSON.stringify([queue.map(p=>[p.path,p.alternatives]),state.busy,state.active_collection]);if(reviewSig===reviewSignature)return;reviewSignature=reviewSig;guideUrls.forEach(URL.revokeObjectURL);guideUrls=[];guide.replaceChildren();
 if(!queue.length){guide.textContent='No more close calls in this selection.';return}
 const p=queue[0],heading=document.createElement('h3');heading.textContent=`Guided review · ${queue.length} remaining`;guide.append(heading);const info=document.createElement('p');info.textContent=p.path.split(/[\\/]/).pop()+': '+p.review_reason;guide.append(info);
 const visual=document.createElement('div');visual.className='row';guide.append(visual);
 for(const path of [p.path,...(p.alternatives||[]).slice(0,1)]){const figure=document.createElement('figure');figure.style.cssText='margin:0;flex:1;min-width:180px';const img=document.createElement('img');img.alt=path===p.path?'Current recommendation':'Alternative photograph';img.style.cssText='width:100%;height:220px;object-fit:contain';const caption=document.createElement('figcaption');caption.textContent=img.alt+' · '+path.split(/[\\/]/).pop();figure.append(img,caption);visual.append(figure);preview(path,false,false).then(u=>{if(!img.isConnected){URL.revokeObjectURL(u);return}guideUrls.push(u);img.src=u}).catch(e=>img.title=e.message);}
 for(const [label,action]of [['Keep the current pick','retain'],['Exclude this photograph','exclude']]){const b=document.createElement('button');b.textContent=label;b.disabled=state.busy;b.onclick=()=>run('review',{path:p.path,action});guide.append(b)}
 const alternatives=document.createElement('select');alternatives.setAttribute('aria-label','Replacement photograph');for(const path of p.alternatives||[])alternatives.add(new Option(path.split(/[\\/]/).pop(),path));alternatives.hidden=alternatives.options.length<2;guide.append(alternatives);
 const replace=document.createElement('button');replace.textContent='Use this alternative instead';replace.disabled=state.busy||!alternatives.options.length;replace.onclick=()=>run('review',{path:p.path,action:'replace',replacement:alternatives.value});guide.append(replace);
 alternatives.onchange=async()=>{
   const image=visual.querySelectorAll('img')[1];if(!image)return;
   const path=alternatives.value;image.removeAttribute('src');replace.disabled=true;
   try{const url=await preview(path,false,false);if(!image.isConnected||alternatives.value!==path){URL.revokeObjectURL(url);return}
     guideUrls.push(url);image.src=url;image.parentElement.querySelector('figcaption').textContent='Alternative photograph � '+path.split(/[\\/]/).pop();replace.disabled=state.busy;
   }catch{image.alt='Preview unavailable'}
 };
 const compare=document.createElement('button');compare.textContent='Show these related shots';compare.onclick=()=>{related=p.groups;page=0;render()};guide.append(compare);
}
document.addEventListener('keydown',e=>{if(e.ctrlKey&&e.key.toLowerCase()==='z'&&!['INPUT','TEXTAREA','SELECT'].includes(document.activeElement.tagName)){e.preventDefault();run('history',{redo:e.shiftKey})}});
