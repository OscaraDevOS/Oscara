const repo='OscaraDevOS/Oscara', home='https://github.com/'+repo;
const list=document.querySelector('#list');
function link(text,url,style=''){
 const a=document.createElement('a');
 a.textContent=text;a.href=url;a.className=style;return a;
}
async function load(){
 const response=await fetch('https://api.github.com/repos/'+repo+'/releases?per_page=100');
 if(!response.ok)return;
 const rows=[];
 for(const rel of await response.json()){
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
  }else if(['oscara-1.0-beta.8E','oscara-1.0-beta.8','oscara-1.0-beta.7'].includes(rel.tag_name)){
   row.append(link('Download split ZIP ↓',home+'/archive/refs/tags/'+tag+'.zip','button'));
  }
  rows.push(row);
 }
 if(rows.length)list.replaceChildren(...rows);
 else list.prepend('No public builds are listed yet.');
}
load().catch(()=>{});
