/* Guided completion assistant for premium CV designs. */
(function () {
  'use strict';
  const PREMIUM = new Set(['premium-executive','premium-aurora','premium-creative','premium-ats']);
  let modal, pending = [], cursor = 0, original = null;
  const $ = id => document.getElementById(id);
  const clean = value => String(value || '').replace(/\s+/g, ' ').trim();

  function label(el) {
    const group = el.closest('.form-group');
    return clean(group?.querySelector('label')?.innerText || el.getAttribute('aria-label') || el.placeholder || el.id || 'Additional detail');
  }
  function section(el) {
    const root = $('formContent');
    let node = el.closest('.form-group') || el;
    while (node && node.parentElement !== root) node = node.parentElement;
    let prev = node?.previousElementSibling;
    while (prev) {
      if (prev.classList?.contains('section-sep')) return clean(prev.innerText);
      prev = prev.previousElementSibling;
    }
    return 'YOUR DOCUMENT DETAILS';
  }
  function empty(el) {
    return el.tagName === 'SELECT' ? !el.value : !clean(el.value);
  }
  function collect() {
    const root = $('formContent');
    if (!root) return [];
    return [...root.querySelectorAll('input,textarea,select')].filter(el =>
      !el.disabled && !el.closest('[hidden]') && el.offsetParent !== null &&
      el.type !== 'hidden' && el.type !== 'file' &&
      !['button','submit','reset','checkbox','radio','image'].includes((el.type || '').toLowerCase())
    ).filter(empty).map(el => ({el, label:label(el), section:section(el), required:!!el.required}));
  }
  function ensure() {
    if (modal) return;
    modal = document.createElement('section');
    modal.id = 'dcPremiumCompletion';
    modal.hidden = true;
    modal.setAttribute('role','dialog');
    modal.setAttribute('aria-modal','true');
    modal.setAttribute('aria-labelledby','dcpTitle');
    modal.innerHTML = '<div class="dcp-shell"><header class="dcp-head"><div class="dcp-brand"><span class="dcp-mark">✦</span><span>DOC CRAFT <b>PRO</b></span><span class="dcp-premium">PREMIUM DESIGN</span></div><button type="button" class="dcp-close" id="dcpClose" aria-label="Close">×</button></header><div class="dcp-intro"><div class="dcp-kicker">LET’S FINISH THE DETAILS</div><h2 id="dcpTitle">Make this design yours.</h2><p>Your design is selected. We’ll help complete details still missing from your form. Anything you already entered stays untouched.</p><div class="dcp-progress-meta"><span id="dcpStep">Getting ready</span><span id="dcpPct">0%</span></div><div class="dcp-progress"><span id="dcpBar"></span></div></div><main class="dcp-main"><div class="dcp-section" id="dcpSection"></div><label class="dcp-label" id="dcpLabel" for="dcpAnswer">Your details</label><div id="dcpHost"></div><p class="dcp-hint" id="dcpHint">Add what you know. Optional details can be skipped.</p><div class="dcp-note" id="dcpNote"></div></main><footer class="dcp-footer"><button type="button" class="dcp-secondary" id="dcpSkip">Skip for now</button><div class="dcp-actions"><button type="button" class="dcp-back" id="dcpBack">Back</button><button type="button" class="dcp-next" id="dcpNext">Save &amp; continue →</button></div></footer></div>';
    document.body.appendChild(modal);
    const style = document.createElement('style');
    style.id = 'dcPremiumCompletionStyles';
    style.textContent = '#dcPremiumCompletion{position:fixed;inset:0;z-index:1500;display:grid;place-items:center;padding:20px;background:rgba(13,18,32,.68);backdrop-filter:blur(12px);color:#253047;font-family:Inter,system-ui,sans-serif}#dcPremiumCompletion[hidden]{display:none!important}#dcPremiumCompletion .dcp-shell{width:min(100%,610px);max-height:90dvh;overflow:auto;border:1px solid rgba(255,255,255,.72);border-radius:24px;background:linear-gradient(145deg,#fff,#fbfaf7 62%,#f2f0fb);box-shadow:0 35px 100px rgba(4,9,25,.34)}#dcPremiumCompletion .dcp-head{display:flex;align-items:center;justify-content:space-between;padding:16px 21px;border-bottom:1px solid #e9e8ef}#dcPremiumCompletion .dcp-brand{display:flex;align-items:center;gap:9px;color:#29344c;font-size:10px;font-weight:850;letter-spacing:1px}#dcPremiumCompletion .dcp-mark{display:grid;place-items:center;width:28px;height:28px;border-radius:9px;background:#f0eafa;color:#7954a4;font-size:17px}#dcPremiumCompletion .dcp-brand b{color:#7550a3}#dcPremiumCompletion .dcp-premium{margin-left:5px;padding:5px 8px;border:1px solid #ead9a8;border-radius:99px;background:#fff9e9;color:#946c19;font-size:8px}#dcPremiumCompletion .dcp-close{width:34px;height:34px;border:0;border-radius:10px;background:#f1f1f5;color:#596276;font-size:23px;cursor:pointer}#dcPremiumCompletion .dcp-intro{padding:24px 27px 17px}#dcPremiumCompletion .dcp-kicker{color:#805ba9;font-size:9px;font-weight:850;letter-spacing:1.6px}#dcPremiumCompletion h2{margin:8px 0;color:#202b42;font-size:clamp(24px,4vw,31px);font-weight:800;letter-spacing:-1px}#dcPremiumCompletion .dcp-intro p{margin:0;color:#667187;font-size:13px;line-height:1.7}#dcPremiumCompletion .dcp-progress-meta{display:flex;justify-content:space-between;margin-top:20px;color:#68748a;font-size:10px;font-weight:700}#dcPremiumCompletion .dcp-progress{height:5px;margin-top:8px;overflow:hidden;border-radius:99px;background:#e9e7ef}#dcPremiumCompletion .dcp-progress span{display:block;width:0;height:100%;border-radius:inherit;background:linear-gradient(90deg,#7954a4,#477da6);transition:width .25s}#dcPremiumCompletion .dcp-main{padding:7px 27px 25px;min-height:205px}#dcPremiumCompletion .dcp-section{min-height:17px;margin-bottom:8px;color:#8a7b9b;font-size:9px;font-weight:800;letter-spacing:1px}#dcPremiumCompletion .dcp-label{display:block;margin-bottom:10px;color:#28344c;font-size:16px;font-weight:750;line-height:1.4}#dcPremiumCompletion #dcpHost input,#dcPremiumCompletion #dcpHost textarea,#dcPremiumCompletion #dcpHost select{display:block;width:100%;min-height:52px;padding:13px 14px;border:1px solid #d9dce7;border-radius:12px;background:#fff;color:#26334b;font:500 15px/1.5 Inter,system-ui,sans-serif;outline:none}#dcPremiumCompletion #dcpHost textarea{min-height:125px;resize:vertical}#dcPremiumCompletion #dcpHost input:focus,#dcPremiumCompletion #dcpHost textarea:focus,#dcPremiumCompletion #dcpHost select:focus{border-color:#9876ba;box-shadow:0 0 0 3px rgba(128,91,169,.13)}#dcPremiumCompletion .dcp-hint{margin:9px 0 0;color:#778196;font-size:11px;line-height:1.6}#dcPremiumCompletion .dcp-note{min-height:15px;margin-top:7px;color:#9a6e27;font-size:10px}#dcPremiumCompletion .dcp-footer{display:flex;align-items:center;justify-content:space-between;gap:10px;padding:14px 20px;border-top:1px solid #e9e8ef;background:rgba(255,255,255,.72)}#dcPremiumCompletion .dcp-actions{display:flex;gap:8px}#dcPremiumCompletion .dcp-footer button{min-height:43px;padding:10px 13px;border-radius:10px;font:700 11px Inter,sans-serif;cursor:pointer}#dcPremiumCompletion .dcp-secondary,#dcPremiumCompletion .dcp-back{border:1px solid #e0e2e9;background:#fff;color:#5d687c}#dcPremiumCompletion .dcp-next{border:1px solid transparent;background:linear-gradient(130deg,#71509a,#496fa0);color:#fff;box-shadow:0 7px 17px rgba(89,73,145,.2)}@media(max-width:600px){#dcPremiumCompletion{padding:9px;align-items:end}#dcPremiumCompletion .dcp-shell{width:100%;max-height:92dvh;border-radius:21px 21px 14px 14px}#dcPremiumCompletion .dcp-head{padding:13px 14px}#dcPremiumCompletion .dcp-intro{padding:19px 16px 13px}#dcPremiumCompletion .dcp-main{padding:6px 16px 18px;min-height:185px}#dcPremiumCompletion .dcp-footer{padding:11px 12px;gap:6px}#dcPremiumCompletion .dcp-footer button{min-height:46px;padding:9px 10px}#dcPremiumCompletion .dcp-actions{gap:5px}}@media(prefers-reduced-motion:reduce){#dcPremiumCompletion .dcp-progress span{transition:none}}';
    document.head.appendChild(style);
    $('dcpClose').onclick = close;
    $('dcpBack').onclick = () => move(-1);
    $('dcpNext').onclick = next;
    $('dcpSkip').onclick = () => next(true);
    modal.addEventListener('keydown', event => { if (event.key === 'Escape') close(); });
  }
  function open(template) {
    if (!PREMIUM.has(template)) return;
    ensure();
    pending = collect();
    cursor = 0;
    modal.hidden = false;
    document.body.style.overflow = 'hidden';
    if (!pending.length) return complete('Your form already contains the available details. Your premium design is ready.');
    paint();
  }
  function paint() {
    const item = pending[cursor];
    if (!item) return complete('Your answers have been saved to the original form. You can return to add any details you skipped.');
    original = item.el;
    $('dcpTitle').textContent = 'A few details to complete.';
    $('dcpSection').textContent = item.section;
    $('dcpLabel').textContent = item.label;
    $('dcpStep').textContent = 'Detail ' + (cursor + 1) + ' of ' + pending.length;
    const pct = Math.round(cursor / pending.length * 100);
    $('dcpPct').textContent = pct + '%';
    $('dcpBar').style.width = pct + '%';
    $('dcpHint').textContent = item.el.placeholder || 'Add what you know. You can skip anything that does not apply.';
    $('dcpNote').textContent = item.required ? 'Marked as required in your form' : 'Optional · only share what applies to you';
    const copy = item.el.cloneNode(true);
    copy.removeAttribute('id'); copy.removeAttribute('name'); copy.removeAttribute('required');
    copy.removeAttribute('data-dc-adaptive'); copy.className = 'dcp-answer'; copy.id = 'dcpAnswer';
    copy.value = item.el.value || '';
    $('dcpHost').replaceChildren(copy);
    copy.addEventListener('input', () => sync(copy, item.el));
    copy.addEventListener('change', () => sync(copy, item.el));
    $('dcpBack').hidden = cursor === 0;
    $('dcpSkip').hidden = item.required;
    $('dcpNext').textContent = cursor === pending.length - 1 ? 'Finish details ✓' : 'Save & continue →';
    copy.focus({preventScroll:true});
  }
  function sync(copy, target) {
    target.value = copy.value;
    target.dispatchEvent(new Event('input',{bubbles:true}));
    target.dispatchEvent(new Event('change',{bubbles:true}));
  }
  function next(skip) {
    if (original && !skip) {
      const copy = $('dcpAnswer');
      if (copy) sync(copy,original);
      if (original.required && empty(original)) {
        $('dcpHint').textContent = 'This detail is required. Add an answer to continue, or close this guide and return to the form later.';
        $('dcpAnswer')?.focus();
        return;
      }
    }
    cursor++;
    while (cursor < pending.length && !empty(pending[cursor].el)) cursor++;
    if (cursor >= pending.length) complete('Your details have been added to the original form.');
    else paint();
  }
  function move(direction) {
    if (direction < 0) { cursor = Math.max(0,cursor - 1); paint(); }
  }
  function complete(message) {
    $('dcpSection').textContent = 'READY FOR THE NEXT STEP';
    $('dcpTitle').textContent = 'Your design is ready.';
    $('dcpStep').textContent = 'Details checked';
    $('dcpPct').textContent = '100%';
    $('dcpBar').style.width = '100%';
    $('dcpLabel').textContent = message;
    $('dcpHost').replaceChildren();
    $('dcpHint').textContent = 'Review or edit the original form, then generate your document when ready.';
    $('dcpNote').textContent = '';
    $('dcpSkip').hidden = true; $('dcpBack').hidden = true;
    $('dcpNext').textContent = 'Continue to my document';
    $('dcpNext').onclick = close;
  }
  function close() {
    if (modal) modal.hidden = true;
    document.body.style.overflow = '';
    original = null;
    $('dcpNext').onclick = next;
  }
  window.addEventListener('doccraft:premium-design-selected', event => {
    if (PREMIUM.has(event.detail?.template)) open(event.detail.template);
  });
})();