/* Pages produits : photos qui défilent, image manquante */
(function(){
  document.querySelectorAll('.cartes img').forEach(i=>{const f=()=>i.replaceWith(Object.assign(document.createElement('span'),{className:'vide',textContent:'photo indisponible'}));if(i.complete&&!i.naturalWidth&&i.loading!=='lazy')f();else i.onerror=f});
  const g=document.querySelector('.gal');if(!g)return;
  const im=g.querySelector('img'),alt=im.alt;let ph=g.dataset.photos.split('|'),i=0;
  const draw=()=>{
    if(im.src!==ph[i])im.src=ph[i];im.alt=ph.length>1?`${alt} (${i+1} sur ${ph.length})`:alt;
    if(ph.length<2){g.querySelectorAll('button,.cpt').forEach(x=>x.remove());return}
    if(!g.querySelector('.cpt'))g.insertAdjacentHTML('beforeend',['prev','next'].map(c=>`<button type="button" class="${c}" aria-label="Photo ${c==='prev'?'précédente':'suivante'}"><svg width="20" height="20" viewBox="0 0 20 20" aria-hidden="true"><path d="${c==='prev'?'M12.5 4l-6 6 6 6':'M7.5 4l6 6-6 6'}" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/></svg></button>`).join('')+'<span class="cpt"></span>');
    g.querySelector('.cpt').textContent=`${i+1} / ${ph.length}`;
  };
  const go=n=>{if(ph.length>1){i=(i+n+ph.length)%ph.length;draw()}};
  const ko=()=>{ph=ph.filter((_,k)=>k!==i);if(!ph.length){g.remove();return}i%=ph.length;draw()};
  im.onerror=ko;
  g.onclick=e=>{const b=e.target.closest('button');if(b)go(b.className==='next'?1:-1)};
  let x0=null;
  g.addEventListener('touchstart',e=>{x0=e.touches.length===1?e.touches[0].clientX:null},{passive:true});
  g.addEventListener('touchend',e=>{if(x0===null)return;const d=e.changedTouches[0].clientX-x0;x0=null;if(Math.abs(d)>40)go(d<0?1:-1)});
  document.addEventListener('keydown',e=>{if(e.key==='ArrowLeft')go(-1);if(e.key==='ArrowRight')go(1)});
  if(im.complete&&!im.naturalWidth)ko();else draw();
})();
