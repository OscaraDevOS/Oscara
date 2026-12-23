const repo='OscaraDevOS/Oscara', home='https://github.com/'+repo;
const list=document.querySelector('#list');
function link(text,url,style=''){
 const a=document.createElement('a');
 a.textContent=text;a.href=url;a.className=style;return a;
}
// GitHub source archives only contain the split ISO at these exact release commits.
const archives=new Map([
 ['oscara-1.0-beta.8E','4cb170d32833e34cef6d4221dddff6fd305bcbf0'],
 ['oscara-1.0-beta.8','991d07e2ef74ab082e86b45a027adc6012ec3f4c'],
 ['oscara-1.0-beta.7','74700a3eb4ff713fe0371e56a4e10ee3de8362b3']
]);
async function load(){
 const response=await fetch('https://api.github.com/repos/'+repo+'/releases?per_page=100');
 if(!response.ok)return;
 const rows=[];
 const tags=await fetch('https://api.github.com/repos/'+repo+'/tags?per_page=100')
  .then(r=>r.ok?r.json():[]).catch(()=>[]);
 const verified=new Set(tags.filter(t=>archives.has(t.name)&&archives.get(t.name)===t.commit.sha).map(t=>t.name));
 const releases=await response.json();
 if(!releases.some(r=>r.tag_name==="oscara-1.0-beta.9I" && !r.draft && r.assets.some(a=>a.state==="uploaded" && a.name.endsWith(".iso"))))return;
 if(![...archives.keys()].every(tag=>verified.has(tag)&&releases.some(r=>r.tag_name===tag&&!r.draft)))return;
 releases.sort((a,b)=>b.id-a.id);
 for(const rel of releases){
  if(rel.draft||!/^oscara-[a-z0-9.-]+$/i.test(rel.tag_name))continue;
  const tag=encodeURIComponent(rel.tag_name);
  const row=document.createElement('article');row.className='release';
  const meta=document.createElement('div'), title=document.createElement('h3');
  title.textContent=rel.name||rel.tag_name;
  meta.append(title,link('Release notes & checksums',home+'/releases/tag/'+tag));
  row.append(meta);
  const iso=rel.assets.find(a=>a.state==='uploaded'&&/\.iso$/i.test(a.name));
  if(iso){
   row.append(link('Download ISO · '+Math.ceil(iso.size/1048576)+' MiB',home+'/releases/download/'+tag+'/'+encodeURIComponent(iso.name),'button'));
  }else if(verified.has(rel.tag_name)){
   row.append(link('Download split ZIP ↓',home+'/archive/refs/tags/'+tag+'.zip','button'));
  }
  rows.push(row);
 }
 if(rows.length)list.replaceChildren(...rows);
 else list.prepend('No public builds are listed yet.');
}
load().catch(()=>{});
