// Progressive enhancement: all reading and navigation work without scripts.
const filters=document.getElementById('filters');filters.hidden=false;
const q=document.getElementById('q'), select=document.getElementById('filter-section'), state=document.getElementById('search-state');
const entries=[...document.querySelectorAll('.entry')];
function apply(){const term=q.value.trim().toLocaleLowerCase();let count=0;for(const e of entries){const visible=(!term||e.dataset.search.toLocaleLowerCase().includes(term))&&(!select.value||e.dataset.section===select.value);e.hidden=!visible;if(visible)count++}for(const sec of document.querySelectorAll('.editorial')){const any=[...sec.querySelectorAll('.entry')].some(e=>!e.hidden);sec.hidden=Boolean(term||select.value)&&!any&&!(select.value===sec.id&&!term)}state.textContent=count+' matching entries';}
q.addEventListener('input',apply);select.addEventListener('change',apply);document.getElementById('reset').addEventListener('click',()=>{q.value='';select.value='';apply()});apply();
// Clear filters on internal links so a linked entity is always visible.
document.addEventListener('click',e=>{const link=e.target.closest('a[href^="#"]');if(link){q.value='';select.value='';apply()}});
