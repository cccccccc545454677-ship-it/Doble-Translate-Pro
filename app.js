const input=document.getElementById('videoFile');
const preview=document.getElementById('preview');
const fileInfo=document.getElementById('fileInfo');
const startBtn=document.getElementById('startBtn');
const status=document.getElementById('status');
let currentUrl=null;
input.addEventListener('change',()=>{
  const file=input.files&&input.files[0];
  if(!file)return;
  if(currentUrl)URL.revokeObjectURL(currentUrl);
  currentUrl=URL.createObjectURL(file);
  preview.src=currentUrl;
  preview.hidden=false;
  fileInfo.textContent=file.name+' · '+(file.size/1024/1024).toFixed(1)+' مگابایت';
  startBtn.disabled=false;
  status.textContent='ویدیو انتخاب شد. زبان‌ها را بررسی کن و روی آماده‌سازی پروژه بزن.';
});
startBtn.addEventListener('click',()=>{
  const source=document.getElementById('sourceLang').selectedOptions[0].textContent;
  const target=document.getElementById('targetLang').selectedOptions[0].textContent;
  status.textContent='پروژه آزمایشی آماده شد: زبان اصلی '+source+'، زبان مقصد '+target+'. موتور ترجمه و دوبله هنوز متصل نشده است.';
});
window.addEventListener('beforeunload',()=>{if(currentUrl)URL.revokeObjectURL(currentUrl);});