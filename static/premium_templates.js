/* Additive premium CV gallery. Existing document and billing flows remain authoritative. */
(function(){
  'use strict';
  const ids=['premium-executive','premium-aurora','premium-creative','premium-ats'];
  const labels={
    'premium-executive':'Executive Heritage',
    'premium-aurora':'Aurora Professional',
    'premium-creative':'Creative Portfolio',
    'premium-ats':'ATS Clean'
  };
  let photoData='';
  function mount(){
    const picker=document.getElementById('templateSelect');
    const bar=document.querySelector('.preview-bar');
    if(!picker||!bar||document.getElementById('premiumTemplateGallery')) return;
    let group=picker.querySelector('optgroup[data-premium-options]');
    if(!group){group=document.createElement('optgroup');group.label='Premium designs';group.dataset.premiumOptions='1';picker.appendChild(group);}
    ids.forEach(id=>{if(!picker.querySelector('option[value="'+id+'"]')){const o=document.createElement('option');o.value=id;o.textContent=labels[id];group.appendChild(o);}});
    const gallery=document.createElement('details');
    gallery.id='premiumTemplateGallery';
    gallery.className='premium-gallery';
    gallery.innerHTML='<summary><span class="premium-star" aria-hidden="true">★</span> Premium CV designs</summary><div class="premium-gallery-panel"><div class="premium-gallery-heading"><span>THE SIGNATURE COLLECTION</span><strong>Make a memorable first impression.</strong><small>Explore each layout before applying it to your document.</small></div><div class="premium-gallery-grid">'+ids.map((id)=>'<button type="button" class="premium-design-card" data-template="'+id+'"><span class="premium-preview-frame"><img src="/static/images/'+id+'.svg" alt="'+labels[id]+' CV preview" loading="lazy"></span><strong>'+labels[id]+'</strong><small>'+({ 'premium-executive':'Timeless navy, ivory & gold','premium-aurora':'Fresh teal with modern structure','premium-creative':'Expressive portfolio-led layout','premium-ats':'Clean, readable professional format'}[id])+'</small><span class="premium-card-select">Preview & choose ↗</span></button>').join('')+'</div><div class="premium-photo-control"><label class="premium-photo-label">Add your profile photo <input id="premiumProfilePhoto" type="file" accept="image/*"></label><button type="button" id="premiumRemovePhoto" class="premium-remove-photo">Remove photo</button><small class="premium-photo-note">Optional. Your photo is fitted into the selected CV layout and stays in this browser session.</small></div></div>';
    bar.appendChild(gallery);
    gallery.querySelectorAll('[data-template]').forEach(btn=>btn.addEventListener('click',async()=>{
      if(typeof window.setTemplate==='function'){await window.setTemplate(btn.dataset.template,picker);if(picker.value===btn.dataset.template){gallery.open=false;window.dispatchEvent(new CustomEvent('doccraft:premium-design-selected',{detail:{template:btn.dataset.template,label:labels[btn.dataset.template]||btn.dataset.template}}));}}
    }));
    gallery.querySelector('#premiumProfilePhoto').addEventListener('change',async event=>{
      const file=event.target.files&&event.target.files[0];if(!file)return;
      if(file.type && !file.type.startsWith('image/')){event.target.value='';if(typeof showToast==='function')showToast('Please choose an image file.');return;}
      try{
        let bitmap;
        if('createImageBitmap' in window) bitmap=await createImageBitmap(file);
        else bitmap=await new Promise((resolve,reject)=>{const url=URL.createObjectURL(file);const img=new Image();img.onload=()=>{URL.revokeObjectURL(url);resolve(img);};img.onerror=()=>{URL.revokeObjectURL(url);reject(new Error('Unsupported image format'));};img.src=url;});
        const width=bitmap.width||bitmap.naturalWidth,height=bitmap.height||bitmap.naturalHeight;
        if(!width||!height)throw new Error('Unsupported image format');
        const scale=Math.min(1,1200/Math.max(width,height));
        const canvas=document.createElement('canvas');canvas.width=Math.max(1,Math.round(width*scale));canvas.height=Math.max(1,Math.round(height*scale));
        const context=canvas.getContext('2d');if(!context)throw new Error('Image conversion unavailable');
        context.drawImage(bitmap,0,0,canvas.width,canvas.height);if(bitmap.close)bitmap.close();
        photoData=canvas.toDataURL('image/webp',.9);applyPhoto();
        if(typeof showToast==='function')showToast('Profile photo added to your CV preview.');
      }catch(error){event.target.value='';if(typeof showToast==='function')showToast('This image format cannot be opened by your browser. Try another image file.');}
    });
    gallery.querySelector('#premiumRemovePhoto').addEventListener('click',()=>{photoData='';const input=gallery.querySelector('#premiumProfilePhoto');if(input)input.value='';document.querySelectorAll('#docSheet .premium-profile-photo').forEach(img=>img.remove());});
    const style=document.createElement('style');
    style.textContent='.premium-gallery{margin-left:10px;position:relative;font-size:12px;color:var(--text,#253047)}.premium-gallery summary{cursor:pointer;font-weight:700;color:#7543a6;padding:7px 10px;border:1px solid rgba(117,67,166,.3);border-radius:9px;list-style:none}.premium-gallery-panel{position:absolute;z-index:30;right:0;top:38px;width:min(390px,88vw);padding:14px;background:#fff;color:#243047;border:1px solid #e2d8ee;border-radius:14px;box-shadow:0 12px 34px rgba(25,20,40,.18)}.premium-gallery-panel p{margin:0 0 10px;color:#596579}.premium-gallery-grid{display:grid;grid-template-columns:1fr 1fr;gap:8px}.premium-design-card{display:flex;flex-direction:column;gap:5px;text-align:left;background:#fff;border:1px solid #e5e7eb;border-radius:10px;padding:9px;color:#243047;cursor:pointer}.premium-design-card:hover{border-color:#8b5bb6;background:#faf7ff}.premium-design-card small,.premium-photo-note{color:#687386;font-size:10px}.premium-swatch{height:36px;border-radius:6px;background:linear-gradient(90deg,#183b56 0 28%,#fff 28%)}.premium-swatch.premium-aurora{background:linear-gradient(90deg,#176b72 0 34%,#eaf6f5 34%)}.premium-swatch.premium-creative{background:linear-gradient(90deg,#7543a6 0 34%,#f1eafa 34%)}.premium-swatch.premium-ats{background:linear-gradient(180deg,#243b53 0 20%,#fff 20%)}.premium-photo-label{display:block;margin-top:12px;font-weight:600}.premium-photo-label input{display:block;max-width:100%;margin-top:6px;font-weight:400}.premium-remove-photo{margin-top:7px;border:0;background:transparent;color:#7543a6;cursor:pointer;padding:3px}.premium-photo-note{display:block;margin-top:5px}.premium-gallery[open] summary{background:#f7f1fc}@media(max-width:640px){.premium-gallery-panel{right:-8px}.premium-gallery{margin-left:4px}}';

    style.textContent+=`.premium-gallery{margin-left:10px}.premium-gallery summary{display:inline-flex;align-items:center;gap:7px;min-height:40px;padding:8px 12px;background:linear-gradient(135deg,#fffdf4,#f7f0d9);border:1px solid #e8d69b;border-radius:11px;color:#433b55;font-weight:800}.premium-star{color:#e6ad23;font-size:17px;text-shadow:0 1px 0 rgba(139,91,14,.18)}.premium-gallery-panel{width:min(440px,calc(100vw - 28px));max-height:min(76vh,660px);overflow:auto;padding:17px;border-radius:18px;box-shadow:0 22px 58px rgba(25,32,55,.2)}.premium-gallery-heading{display:grid;gap:5px;margin-bottom:14px}.premium-gallery-heading>span{font-size:9px;font-weight:900;letter-spacing:1.7px;color:#96713a}.premium-gallery-heading>strong{font-size:17px;color:#1f2c43;letter-spacing:-.4px}.premium-gallery-heading>small{font-size:11px;color:#687386}.premium-gallery-grid{gap:10px}.premium-design-card{min-width:0;min-height:220px;padding:11px;border-radius:13px;background:linear-gradient(155deg,#fff,#f8f9fd);border-color:#e4e7f0;transition:transform .18s,border-color .18s,box-shadow .18s}.premium-design-card:hover,.premium-design-card:focus-visible{transform:translateY(-2px);border-color:#a9a2ef;background:#fbfaff;box-shadow:0 9px 24px rgba(79,70,229,.1);outline:none}.premium-design-card strong{font-size:12px;line-height:1.35}.premium-design-card small{font-size:10px;line-height:1.45}.premium-preview-frame{display:flex;align-items:center;justify-content:center;width:100%;height:210px;overflow:hidden;border-radius:8px;background:#edf0f5;border:1px solid #e3e7ee}.premium-preview-frame img{display:block;width:100%;height:100%;object-fit:contain;object-position:center;transition:transform .28s ease}.premium-design-card:hover .premium-preview-frame img{transform:scale(1.035)}.premium-swatch{position:relative;height:66px;padding:10px 9px 7px 34%;overflow:hidden;border:1px solid rgba(20,30,55,.08);border-radius:8px;background:linear-gradient(90deg,#183b56 0 29%,#fff 29%)}.premium-swatch i{display:block;height:3px;margin:4px 0;border-radius:3px;background:#d8dfeb}.premium-swatch i:first-child{width:80%;height:5px;background:#9baac0}.premium-swatch i:nth-child(2){width:92%}.premium-swatch i:nth-child(3){width:63%}.premium-swatch.premium-aurora{background:linear-gradient(90deg,#176b72 0 34%,#f4fbfa 34%)}.premium-swatch.premium-creative{background:linear-gradient(90deg,#7543a6 0 34%,#f8f4fc 34%)}.premium-swatch.premium-ats{background:linear-gradient(180deg,#243b53 0 24%,#fff 24%);padding-left:10px}.premium-card-select{margin-top:auto;padding-top:5px;color:#5b50df;font-size:10px;font-weight:800}.premium-photo-control{margin-top:14px;padding:12px;border:1px solid #e8e4ef;border-radius:12px;background:#faf9fc}.premium-photo-label{font-size:12px;color:#29344c}.premium-photo-label input{font-size:11px}.premium-photo-note{display:block;line-height:1.5}@media(max-width:640px){.premium-gallery{margin-left:0}.premium-gallery-panel{position:fixed;top:auto;right:10px;left:10px;bottom:max(10px,env(safe-area-inset-bottom));width:auto;max-height:min(78dvh,680px);padding:15px;border-radius:18px}.premium-gallery-grid{gap:8px}.premium-design-card{min-height:250px;padding:9px}.premium-preview-frame{height:190px}.premium-swatch{height:58px}}@media(max-width:360px){.premium-gallery-grid{grid-template-columns:1fr}}`;

    style.textContent+=`
    .premium-gallery{margin-left:10px;position:relative;z-index:210}
    .premium-gallery summary{display:inline-flex;align-items:center;gap:8px;min-height:42px;padding:9px 15px;border:1px solid #e7d39a;border-radius:12px;background:linear-gradient(135deg,#fffdf6,#f6edcf);color:#26354a;font-size:12px;font-weight:850;letter-spacing:.1px;box-shadow:0 4px 14px rgba(37,48,70,.07)}
    .premium-gallery summary::-webkit-details-marker{display:none}
    .premium-star{color:#e8b323;font-size:19px;line-height:1;text-shadow:0 1px 0 #fff}
    .premium-gallery[open]::before{content:"";position:fixed;inset:0;z-index:199;background:rgba(13,24,40,.62);backdrop-filter:blur(5px)}
    .premium-gallery-panel{position:fixed;z-index:200;top:50%;left:50%;right:auto;bottom:auto;transform:translate(-50%,-50%);width:min(1120px,calc(100vw - 56px));max-height:min(88dvh,900px);overflow:auto;padding:28px 30px 24px;border:1px solid rgba(213,222,233,.9);border-radius:24px;background:linear-gradient(145deg,#fff 0%,#f8fafc 100%);box-shadow:0 32px 100px rgba(5,14,30,.34)}
    .premium-gallery-heading{display:grid;gap:7px;margin:0 0 22px;padding:0 0 18px;border-bottom:1px solid #e8edf3}
    .premium-gallery-heading>span{font-size:10px;font-weight:900;letter-spacing:2px;color:#a47a31}
    .premium-gallery-heading>strong{font-size:25px;line-height:1.18;letter-spacing:-.8px;color:#14253b}
    .premium-gallery-heading>small{font-size:13px;line-height:1.5;color:#64748b}
    .premium-gallery-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:16px}
    .premium-design-card{position:relative;display:flex;flex-direction:column;gap:9px;min-width:0;min-height:0;padding:11px;border:1px solid #dce4ed;border-radius:17px;background:#fff;color:#1d2d43;text-align:left;box-shadow:0 5px 18px rgba(20,38,62,.055);transition:transform .2s,border-color .2s,box-shadow .2s}
    .premium-design-card::after{content:"★ PREMIUM";position:absolute;top:18px;right:17px;z-index:2;padding:5px 8px;border:1px solid rgba(217,171,68,.35);border-radius:999px;background:rgba(255,250,232,.96);color:#956d1d;font-size:8px;font-weight:900;letter-spacing:.7px;box-shadow:0 2px 8px rgba(23,35,50,.1)}
    .premium-design-card:hover,.premium-design-card:focus-visible{transform:translateY(-4px);border-color:#c5a75f;box-shadow:0 16px 36px rgba(23,39,61,.14);outline:3px solid rgba(197,167,95,.16);outline-offset:1px}
    .premium-preview-frame{display:flex;align-items:center;justify-content:center;width:100%;height:280px;overflow:hidden;padding:10px;border:1px solid #e4e9f0;border-radius:12px;background:radial-gradient(ellipse at 50% 30%,#fff 0%,#edf1f6 100%)}
    .premium-preview-frame img{display:block;width:auto;max-width:100%;height:100%;object-fit:contain;object-position:center;filter:drop-shadow(0 7px 9px rgba(18,32,51,.18));transition:transform .25s ease}
    .premium-design-card:hover .premium-preview-frame img{transform:translateY(-2px) scale(1.025)}
    .premium-design-card>strong{padding:2px 3px 0;font-size:14px;line-height:1.3;font-weight:850;letter-spacing:-.2px;color:#172b43}
    .premium-design-card>small{padding:0 3px;font-size:11px;line-height:1.5;color:#68778a}
    .premium-card-select{margin-top:auto;padding:9px 10px;border:1px solid #e4eaf2;border-radius:9px;background:#f8fafc;color:#3c5876;font-size:10px;font-weight:850;text-align:center}
    .premium-photo-control{display:flex;align-items:center;flex-wrap:wrap;gap:8px 14px;margin-top:20px;padding:14px 16px;border:1px solid #e3e8ef;border-radius:13px;background:#f8fafc}
    .premium-photo-label{display:flex;align-items:center;gap:10px;margin:0;color:#24364c;font-size:12px;font-weight:800}
    .premium-photo-label input{max-width:230px;margin:0;font-size:11px}
    .premium-remove-photo{margin:0;padding:8px 11px;border:1px solid #dbe3ec;border-radius:9px;background:#fff;color:#53657b;font-size:11px;font-weight:700}
    .premium-photo-note{flex-basis:100%;margin:0;color:#758397;font-size:10px;line-height:1.5}
    .premium-gallery[open] summary{position:relative;z-index:201}
    @media(max-width:900px){.premium-gallery-panel{width:calc(100vw - 36px);padding:22px}.premium-gallery-grid{grid-template-columns:repeat(2,minmax(0,1fr))}.premium-preview-frame{height:270px}}
    @media(max-width:600px){.premium-gallery{margin:0}.premium-gallery summary{min-height:40px;padding:8px 11px;font-size:11px}.premium-gallery-panel{top:8px;left:8px;right:8px;bottom:8px;transform:none;width:auto;max-height:none;padding:17px 14px calc(18px + env(safe-area-inset-bottom));border-radius:18px}.premium-gallery-heading{margin-bottom:14px;padding-bottom:13px}.premium-gallery-heading>strong{font-size:20px}.premium-gallery-heading>small{font-size:11px}.premium-gallery-grid{gap:10px}.premium-design-card{padding:8px;gap:7px;border-radius:13px}.premium-design-card::after{top:13px;right:13px;padding:4px 6px;font-size:7px}.premium-preview-frame{height:210px;padding:6px}.premium-design-card>strong{font-size:12px}.premium-design-card>small{font-size:10px}.premium-card-select{padding:8px 6px;font-size:9px}.premium-photo-control{margin-top:14px;padding:11px}.premium-photo-label{align-items:flex-start;flex-direction:column;gap:5px}.premium-photo-label input{max-width:100%}}
    @media(max-width:360px){.premium-gallery-grid{grid-template-columns:1fr}.premium-preview-frame{height:250px}}
    @media(prefers-reduced-motion:reduce){.premium-design-card,.premium-preview-frame img{transition:none}}
    `;
    gallery.addEventListener('keydown',event=>{if(event.key==='Escape'){gallery.open=false;}});
    document.addEventListener('click',event=>{if(gallery.open&&!gallery.contains(event.target))gallery.open=false;});

    document.head.appendChild(style);
  }
  function applyPhoto(){
    const sheet=document.getElementById('docSheet');if(!sheet)return;
    const existing=sheet.querySelector('.premium-profile-photo');
    if(!photoData){if(existing)existing.remove();return;}
    const target=sheet.querySelector('.tpl-classic .classic-head,.tpl-modern .modern-left,.tpl-classic,.tpl-modern');
    if(!target)return;
    if(existing && existing.parentElement===target && existing.src===photoData)return;
    if(existing)existing.remove();
    const img=document.createElement('img');img.className='premium-profile-photo';img.alt='Profile photo';img.src=photoData;target.insertBefore(img,target.firstChild);
  }
  function observe(){
    const sheet=document.getElementById('docSheet');if(!sheet)return;
    new MutationObserver(()=>applyPhoto()).observe(sheet,{childList:true,subtree:true});
    applyPhoto();
  }
  if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',()=>{mount();observe();});else{mount();observe();}
})();
