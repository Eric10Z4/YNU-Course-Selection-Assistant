'use strict';
if(!Element.prototype.replaceChildren)Element.prototype.replaceChildren=function(){while(this.firstChild)this.removeChild(this.firstChild);for(let i=0;i<arguments.length;i++)this.appendChild(arguments[i]);};
const $ = id => document.getElementById(id);
let nextId=0, pending=new Map(), courses=[], lastSnapshot=null, polling=false, timer=null;
function native(method,payload={}){return new Promise((resolve,reject)=>{const id=String(++nextId);const timeout=setTimeout(()=>{pending.delete(id);reject(new Error('操作等待超时，请先核对任务状态，不要重复提交'));},65000);pending.set(id,{resolve,timeout});if(window.YnuNative)YnuNative.request(id,method,JSON.stringify(payload));else{clearTimeout(timeout);pending.delete(id);reject(new Error('请在安卓应用中使用'));}});}
window.nativeResult=(id,result)=>{const job=pending.get(id);if(job){clearTimeout(job.timeout);pending.delete(id);job.resolve(result);}};
function toast(text){$('toast').textContent=text;$('toast').hidden=false;clearTimeout(timer);timer=setTimeout(()=>$('toast').hidden=true,5000);}
function tab(name){document.querySelectorAll('.page').forEach(p=>p.hidden=p.id!=='page-'+name);document.querySelectorAll('.tab').forEach(b=>b.classList.toggle('active',b.dataset.tab===name));}
document.querySelectorAll('.tab').forEach(b=>b.onclick=()=>tab(b.dataset.tab));
function cfg(){return{username:$('username').value.trim(),password:$('password').value,batch:$('batch').value,campus:$('campus').value.trim()||'02',remember:$('remember').checked,courses:courses.map(c=>Object.assign({},c)),interval:Number($('interval').value)||2,duration_minutes:Number($('duration').value)||30,start_at_ms:$('start-at').value?new Date($('start-at').value).getTime():0};}
function option(select,value,text){const o=document.createElement('option');o.value=value;o.textContent=text;select.append(o);}
function fill(value){['username','password','campus','interval'].forEach(k=>{if(value[k]!==undefined)$(k).value=value[k];});$('remember').checked=!!value.remember;if(value.duration_minutes)$('duration').value=value.duration_minutes;if(value.batch){$('batch').replaceChildren();option($('batch'),value.batch,'已保存的批次 · '+value.batch);}courses=value.courses||[];drawTasks();}
async function save(){const r=await native('save_config',{cfg:cfg()});if(!r.ok)throw new Error(r.msg);}
function element(tag,text,cls){const e=document.createElement(tag);if(text!==undefined)e.textContent=text;if(cls)e.className=cls;return e;}
function drawTasks(){const root=$('tasks');root.replaceChildren();$('course-count').textContent=courses.length+' 门课程';if(!courses.length){root.append(element('div','尚未添加课程，请从课程页加入。','empty'));return;}courses.forEach((c,i)=>{const card=element('article',undefined,'course');card.append(element('h3',c.name),element('p','教学班 '+c.id),element('p','类型 '+c.type));const state=(lastSnapshot && lastSnapshot.courses || []).find(s=>String(s.id)===String(c.id)&&(s.batch||(lastSnapshot.config && lastSnapshot.config.batch))===(c.batch||cfg().batch));if(state)card.append(element('span',state.state==='succeeded'?'已确认成功':'等待执行','badge'));const remove=element('button','移除');remove.disabled=!!(lastSnapshot && lastSnapshot.active);remove.onclick=()=>{courses.splice(i,1);drawTasks();save().catch(e=>toast(e.message));};card.append(remove);root.append(card);});}
function add(c){if((lastSnapshot && lastSnapshot.active)){toast('请先停止任务再编辑课程');return;}if(courses.some(x=>String(x.id)===String(c.id)&&(x.batch||cfg().batch)===(c.batch||cfg().batch))){toast('该教学班已在任务中');return;}courses.push(c);drawTasks();save().catch(e=>toast(e.message));toast('已加入任务');}
async function perform(button,method,extra={}){button.disabled=true;try{const r=await native(method,{cfg:cfg(),extra});if(!r.ok)throw new Error(r.msg||'操作未完成');return r.data;}finally{button.disabled=false;}}
function renderCourses(items,selected){const root=$('results');root.replaceChildren();if(!(items && items.length)){root.append(element('div','没有查询到课程','empty'));return;}for(const item of items){const card=element('article',undefined,'course');card.append(element('h3',item.courseName||'未命名课程'),element('p',(item.teacherName||'教师待定')+' · '+(item.place||'地点待定')),element('p','教学班 '+item.teachingClassID));if(item.remain!==undefined)card.append(element('span','余量 '+((item.remain==null?'未知':item.remain)),'badge'));if(item.conflictDesc)card.append(element('p','冲突：'+item.conflictDesc));const action=element('button',selected?'退选此课':'加入任务');action.onclick=async()=>{if(selected){if(!confirm('确认退选“'+item.courseName+'”？此操作会向学校提交。'))return;try{await perform(action,'withdraw',{id:String(item.teachingClassID)});toast('退选成功，请重新查询已选');await refresh();}catch(e){toast(e.message);await refresh();}}else add({id:String(item.teachingClassID),name:item.courseName||String(item.teachingClassID),type:item.teachingClassType||$('type').value,batch:item.batch||cfg().batch});};card.append(action);root.append(card);}}
$('query').onclick=async()=>{try{const data=await perform($('query'),'query',{type:$('type').value,keyword:$('keyword').value.trim()});renderCourses(data,false);}catch(e){toast(e.message);}};
$('selected').onclick=async()=>{try{renderCourses(await perform($('selected'),'selected'),true);}catch(e){toast(e.message);}};
$('timetable').onclick=async()=>{
  try{
    const data=await perform($('timetable'),'timetable');
    const root=$('results');
    root.replaceChildren();
    if(data.noArrangedError)root.append(element('div',data.noArrangedError,'course'));
    for(const c of data.classes||[]){
      const card=element('article',undefined,'course');
      card.append(element('h3',c.name),element('p','星期'+c.day+' · 第'+c.begin+'–'+c.end+'节'),element('p',c.teacher+' · '+c.place),element('p',c.weeks));
      root.append(card);
    }
    for(const c of data.noArranged||[])root.append(element('div',c.name+' · 时间待安排','course'));
    if(!root.children.length)root.append(element('div','当前没有课表记录','empty'));
  }catch(e){toast(e.message);}
};
$('manual-add').onclick=()=>{const name=$('manual-name').value.trim(),id=$('manual-id').value.trim();if(!name||!id||!cfg().batch){toast('请填写课程名、教学班 ID 并选择批次');return;}add({id,name,type:$('type').value,batch:cfg().batch});$('manual-id').value='';$('manual-name').value='';};
$('batches').onclick=async()=>{try{const data=await perform($('batches'),'batches');$('batch').replaceChildren();for(const b of data)option($('batch'),b.code||b.electiveBatchCode||b.id,b.name||b.electiveBatchName||b.code);await save();toast('批次已更新');}catch(e){toast(e.message);}};
$('types').onclick=async()=>{try{const data=await perform($('types'),'types');$('type').replaceChildren();for(const t of data)option($('type'),t.type,t.name);toast('课程类型已更新');}catch(e){toast(e.message);}};
$('save').onclick=()=>save().then(()=>toast('设置已保存在本机')).catch(e=>toast(e.message));
for(const method of ['start','resume'])$(method).onclick=async()=>{const b=$(method);b.disabled=true;try{await save();const r=await native(method,{cfg:cfg()});if(!r.ok)throw new Error(r.msg);toast('任务已启动，通知栏可查看状态');await refresh();}catch(e){toast(e.message);}finally{b.disabled=false;}};
$('stop').onclick=async()=>{try{await native('stop');await refresh();toast('已请求停止，正在提交的结果仍需核对');}catch(e){toast(e.message);}};
$('recheck').onclick=async()=>{try{await perform($('recheck'),'recheck');toast('核对完成；恢复运行请手动点击');}catch(e){toast(e.message);}await refresh();};
$('confirm-review').onclick=async()=>{if(!confirm('请先在学校系统确认选课/退选的最终结果。确认已人工核对，并允许清除本次待核对标记？之后开始任务仍会再次查询已选。'))return;try{await perform($('confirm-review'),'confirm_review',{confirmed:true});await refresh();}catch(e){toast(e.message);}};
const states={idle:'尚未开始',running:'任务执行中',waiting_network:'等待网络',waiting_start:'等待计划时间',reconciling:'核对已选结果',submitting:'正在提交',needs_review:'需要核对',interrupted:'任务已中断',stopped:'任务已停止',completed:'任务已完成',expired:'本次时间已到'};
async function refresh(){if(polling)return;polling=true;try{const r=await native('snapshot');if(!r.ok){$('message').textContent=r.msg;return;}const s=r.snapshot;lastSnapshot=s;$('state').textContent=states[s.state]||s.state;$('message').textContent=s.message;$('synced').textContent=s.last_sync?'学校结果核对于 '+new Date(s.last_sync*1000).toLocaleString():'尚未同步学校结果';const n=s.network;$('network').textContent=n.captive?'网络需要认证':!n.available?'网络已断开':n.validated?'网络已连接':'网络尚未验证';$('review').hidden=!s.pending;$('start').disabled=!!s.active;$('resume').disabled=!!s.active;$('logs').replaceChildren();for(const l of s.logs)$('logs').append(element('p',new Date(l.at*1000).toLocaleTimeString()+'  '+l.text));if(!s.logs.length)$('logs').append(element('p','暂无运行记录','hint'));drawTasks();}catch(e){$('message').textContent=e.message;}finally{polling=false;}}
window.addEventListener('focus',refresh);document.addEventListener('visibilitychange',()=>{if(!document.hidden)refresh();});
(async()=>{try{const r=await native('load_config');if(r.ok)fill(r.cfg);}catch(e){toast(e.message);}await refresh();setInterval(()=>{if(!document.hidden)refresh();},2000);})();
