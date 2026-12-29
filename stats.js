/* Mesure d'audience anonyme du registre : des compteurs par jour, aucun identifiant, aucun texte de recherche enregistré.
   ?moi    : cet appareil n'est plus compté (à ouvrir une fois par appareil)
   ?moi=0  : le compter de nouveau */
(function(){
  const KEY='AIzaSyDuiP7IE98Eqyd-SYTAMx4MFq_On2QHuMs',DB='projects/registre-des-rappels/databases/(default)/documents';
  const get=k=>{try{return localStorage.getItem(k)}catch(e){return null}},set=(k,v)=>{try{v===null?localStorage.removeItem(k):localStorage.setItem(k,v);return true}catch(e){return false}};
  const P=new URLSearchParams(location.search),ua=navigator.userAgent;
  const app=navigator.standalone===true||matchMedia('(display-mode: standalone)').matches;
  let off=false;
  if(P.has('moi')){
    const back=P.get('moi')==='0',ok=set('rr-moi',back?null:'1');off=!back;
    if(!app)toast(back?'Cet appareil est de nouveau compté dans les statistiques.':ok?"C'est noté : cet appareil n'est plus compté dans les statistiques.":"Ce navigateur bloque l'enregistrement : cet appareil n'est ignoré que pour cette visite.");
  }
  function toast(t){
    const d=document.createElement('div');d.setAttribute('role','status');d.textContent=t;
    d.style.cssText='position:fixed;left:16px;right:16px;bottom:20px;z-index:60;max-width:460px;margin:0 auto;background:#0d0f11;color:#fff;border:2px solid #e8251a;border-radius:12px;padding:14px 16px;font:600 15px/1.4 Inter,system-ui,sans-serif;box-shadow:0 10px 30px rgba(0,0,0,.4)';
    document.body.appendChild(d);setTimeout(()=>d.remove(),8000);
  }
  if(off||get('rr-moi')==='1')return;
  if(!/^https?:$/.test(location.protocol)||/^(localhost|127\.|\[::1\])/.test(location.hostname))return;
  if(navigator.webdriver||/bot|crawl|spider|slurp|preview|facebookexternalhit|lighthouse|headless/i.test(ua))return;

  const pad=n=>String(n).padStart(2,'0'),now=new Date(),ymd=d=>`${d.getFullYear()}-${pad(d.getMonth()+1)}-${pad(d.getDate())}`,day=ymd(now);
  const inc=(doc,keys)=>({transform:{document:`${DB}/${doc}`,fieldTransforms:keys.map(k=>({fieldPath:k,increment:{integerValue:'1'}}))}});
  const send=writes=>fetch(`https://firestore.googleapis.com/v1/${DB}:commit?key=${KEY}`,{method:'POST',keepalive:true,headers:{'Content-Type':'application/json'},body:JSON.stringify({writes})}).catch(()=>{});
  const hit=(...k)=>send([inc('stats/'+ymd(new Date()),k)]);

  function source(){
    const u=(P.get('utm_source')||'').toLowerCase();let h='';try{h=new URL(document.referrer).hostname}catch(e){}
    const s=u+' '+h+' '+(/Instagram/.test(ua)?'instagram':/FBAN|FBAV|Messenger/.test(ua)?'facebook':/WhatsApp/.test(ua)?'whatsapp':'');
    if(/instagram/.test(s))return 'insta';
    if(/facebook|messenger|fb\.|^fb /.test(s))return 'fb';
    if(/whatsapp|wa\.me/.test(s))return 'wa';
    if(/google|bing|duckduckgo|qwant|ecosia|yahoo/.test(s))return 'google';
    if(app)return 'app';
    return h&&h!==location.hostname?'other':'direct';
  }

  const pres=/\/presentation\//.test(location.pathname),keys=[];
  if(get('rr-day')!==day){
    const first=get('rr-first'),nb=+(get('rr-nb')||0)+1;
    keys.push('v',first?'r':'n','s_'+source(),'h_'+pad(now.getHours()),app?'m_app':'m_web',
      /iPhone|iPad|iPod/.test(ua)||(/Macintosh/.test(ua)&&navigator.maxTouchPoints>1)?'d_ios':/Android/.test(ua)?'d_and':'d_desk');
    if(nb===2)keys.push('fid');
    set('rr-day',day);set('rr-nb',String(nb));if(!first)set('rr-first',day);
  }
  const pk=pres?'p_pres':'p_reg';
  if(get('rr-'+pk)!==day){keys.push(pk);set('rr-'+pk,day)}
  if(keys.length)hit(...keys);

  // Recherches (le nombre, jamais le texte) et fiches ouvertes
  const q=document.getElementById('q'),list=document.getElementById('list'),seen=new Set();let t,last='';
  const search=v=>{v=v.trim().toLowerCase();if(v.length>=3&&v!==last){last=v;hit('q')}};
  if(q){q.addEventListener('input',()=>{clearTimeout(t);t=setTimeout(()=>search(q.value),1500)});if(P.get('q'))search(P.get('q'))}
  if(list)list.addEventListener('click',e=>{const b=e.target.closest('.item'),id=b&&b.dataset.id;if(!/^\d{1,7}$/.test(id||'')||seen.has(id))return;seen.add(id);send([inc('stats/'+ymd(new Date()),['f']),inc('fiches/'+id,['n'])])});

  // Page d'un produit (/rappel/…) : compte comme une fiche ouverte
  const pf=document.body.dataset.fiche;
  if(/^\d{1,7}$/.test(pf||''))send([inc('stats/'+ymd(new Date()),['f']),inc('fiches/'+pf,['n'])]);

  // Encart Agent Estimation : affichages et clics
  let shown=false;
  new MutationObserver(()=>{if(!shown&&document.getElementById('aepop')){shown=true;hit('ad_v')}}).observe(document.body,{childList:true});
  document.addEventListener('click',e=>{const a=e.target.closest&&e.target.closest('#aepop a');if(a)hit(a.classList.contains('tel')?'ad_t':'ad_c')},true);
})();
