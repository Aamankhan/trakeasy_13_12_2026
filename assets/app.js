const menu=document.querySelector('.menu'),nav=document.querySelector('nav');menu?.addEventListener('click',()=>{const open=nav.classList.toggle('open');menu.setAttribute('aria-expanded',open)});
const slides=[['NAVIKTETSPL','AIS-140 4G vehicle location tracking device'],['Dual network eSIM','Embedded connectivity for vehicle monitoring'],['NavIC + GNSS','Dual-band positioning and SOS interface']];let idx=0;const dots=[...document.querySelectorAll('#dots button')];function show(i){const current=document.querySelector('.slide');current.classList.remove('swap');void current.offsetWidth;current.classList.add('swap');idx=(i+slides.length)%slides.length;document.querySelector('#slide-title').textContent=slides[idx][0];document.querySelector('#slide-desc').textContent=slides[idx][1];dots.forEach((d,j)=>{d.classList.toggle('selected',j===idx);d.setAttribute('aria-pressed',j===idx)})}if(dots.length){let timer;const panel=document.querySelector('.device-panel');function start(){clearInterval(timer);if(!matchMedia('(prefers-reduced-motion: reduce)').matches)timer=setInterval(()=>show(idx+1),5000)}show(0);document.querySelector('#prev').onclick=()=>show(idx-1);document.querySelector('#next').onclick=()=>show(idx+1);dots.forEach((d,i)=>d.onclick=()=>show(i));panel.addEventListener('mouseenter',()=>clearInterval(timer));panel.addEventListener('mouseleave',start);panel.addEventListener('focusin',()=>clearInterval(timer));panel.addEventListener('focusout',start);start()}
const enquiry=document.querySelector('#enquiry');
let enquiryId=null;
enquiry?.addEventListener('input',()=>{enquiryId=null;});
enquiry?.addEventListener('submit',async e=>{
 e.preventDefault();
 if(!enquiry.reportValidity())return;
 const button=document.querySelector('#submit-enquiry'),status=document.querySelector('#form-status');
 if(button.disabled)return;
 if(!enquiryId)enquiryId=crypto.randomUUID();
 const data=Object.fromEntries(new FormData(enquiry));
 button.disabled=true;button.textContent='Submitting…';status.textContent='';
 try{
  const response=await fetch('/api/enquiries',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({...data,requestId:enquiryId}),signal:AbortSignal.timeout(60000)});
  const result=await response.json();
  if(!response.ok||!result.accepted)throw Error(result.message||'Unable to submit your enquiry.');
  sessionStorage.setItem('trakeasy_receipt',JSON.stringify({reference:result.reference,notifications:result.notifications}));
  location.href='response.html';
 }catch(error){status.textContent=error.name==='TimeoutError'?'Request timed out. Please retry without changing details.':error.message==='Failed to fetch'?'Unable to connect to the enquiry server. Please try again.':error.message;button.disabled=false;button.textContent='Submit enquiry ↗';}
});
if(document.body.classList.contains('response-page')){
 let receipt=null;try{receipt=JSON.parse(sessionStorage.getItem('trakeasy_receipt'))}catch{}
 if(receipt?.reference){document.querySelector('#receipt-content').hidden=false;document.querySelector('#receipt-reference').textContent=receipt.reference;document.querySelector('#receipt-title').textContent='Enquiry received successfully';}
 else{document.querySelector('#receipt-content').hidden=true;document.querySelector('#receipt-title').textContent='No recent enquiry';document.querySelector('#receipt-message').textContent='Please submit your enquiry using the contact form.';}
}
const showcase=document.querySelector('#device-showcase');
showcase?.querySelectorAll('.device-option').forEach(button=>button.addEventListener('click',()=>{
  showcase.querySelectorAll('.device-option').forEach(b=>{b.classList.toggle('is-current',b===button);b.setAttribute('aria-pressed',String(b===button));});
  document.querySelector('#device-detail').textContent=button.dataset.detail;
  showcase.classList.remove('highlight-change');void showcase.offsetWidth;showcase.classList.add('highlight-change');
}));


if('IntersectionObserver' in window&&!matchMedia('(prefers-reduced-motion: reduce)').matches){document.body.classList.add('reveal-ready');const observer=new IntersectionObserver(entries=>entries.forEach(entry=>{if(entry.isIntersecting){entry.target.classList.add('in-view');observer.unobserve(entry.target)}}),{threshold:.08});document.querySelectorAll('.sectionhead,.cards article,.product,.contactgrid,.specs,.cta').forEach(el=>{el.classList.add('reveal-item');observer.observe(el)})}
