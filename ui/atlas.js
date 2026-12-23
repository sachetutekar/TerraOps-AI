// Runs inside the regional map only. Filters apply only to the WSDA inventory.
const opts=document.createElement('div');
opts.className='coverage';
opts.innerHTML='<label><input type="checkbox" id="mixed"> Include mixed methods</label><span id="method-note"></span>';
document.querySelector('.filters').after(opts);
const mixed=document.getElementById('mixed');
function updateMatch(){
 const label=document.getElementById('irr').value;
 mixed.disabled=(!label || label.includes('/') || label==='None' || label==='Unknown');
 if(mixed.disabled) mixed.checked=false;
 document.getElementById('method-note').textContent=!label?'Choose an irrigation method to compare exact and mixed labels.':(mixed.checked?'Includes combinations containing '+label+'.':'Exact label only: '+label+'.');
}
mixed.onchange=filter;
updateMatch();
new ResizeObserver(()=>parent.postMessage({atlasHeight:Math.ceil(document.querySelector('main').getBoundingClientRect().bottom+32)},'*')).observe(document.querySelector('main'));
