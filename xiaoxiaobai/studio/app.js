import {RobotStage} from './stage.js';

const $=s=>document.querySelector(s);
const STORAGE='xiaoxiaobai-studio-v1';
const escape=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const sensors=[['身体高度 (米)','height'],['前后倾角 (度)','pitch'],['左右倾角 (度)','roll'],['前进位置 X (米)','x'],['侧向位置 Y (米)','y'],['是否站稳 (1/0)','upright'],['累计仿真时间 (秒)','time']];
let workspace,catalog,actions=[],lastState,activeBlock=null,sourceReady=false;
const stage=new RobotStage($('#stage'));
let toastTimer;
function toast(message){$('#toast').textContent=message;$('#toast').classList.add('show');clearTimeout(toastTimer);toastTimer=setTimeout(()=>$('#toast').classList.remove('show'),6000);}
async function api(path,body){const r=await fetch('/api/'+path,body===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});const data=await r.json();if(!r.ok)throw Error(data.error||`服务错误 ${r.status}`);return data;}
function download(name,text,type='application/json'){const a=document.createElement('a'),url=URL.createObjectURL(new Blob([text],{type}));a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),3000);}
function project(){return {format:'xiaoxiaobai-studio',version:1,name:$('#projectName').value,workspace:Blockly.serialization.workspaces.save(workspace)};}
function save(){try{localStorage.setItem(STORAGE,JSON.stringify(project()));$('#saveState').textContent='已保存到本机';}catch{$('#saveState').textContent='请导出保存';}}
function dialog(title,body,kicker='EXPLORE & CREATE'){$('#dialogTitle').textContent=title;$('#dialogKicker').textContent=kicker;$('#dialogBody').innerHTML=body;$('#drawer').showModal();}

function defineBlocks(){
  const define=(type,json)=>Blockly.Blocks[type]={init(){this.jsonInit({type,...json});}};
  define('robot_start',{message0:'当点击 ▶ 运行',nextStatement:null,colour:'#D7AF51',tooltip:'程序的起点。只执行连接在这个积木下面的内容。'});
  const motionIds=['reset','balance','forward','backward','left','right','stop'];
  const groupFor={robot_motion:a=>motionIds.includes(a.id),robot_gesture:a=>a.id.startsWith('gesture:'),robot_skate:a=>a.id.startsWith('skate_'),robot_ground:a=>['propup','propup_down','chill_lie','chill_sit','chill_chair','wake_stretch'].includes(a.id),robot_policy:a=>!motionIds.includes(a.id)&&!a.id.startsWith('gesture:')&&!a.id.startsWith('skate_')&&!['propup','propup_down','chill_lie','chill_sit','chill_chair','wake_stretch','quit'].includes(a.id)};
  const colors={robot_motion:'#8099DD',robot_gesture:'#A18ACA',robot_skate:'#72B4B8',robot_ground:'#B396CB',robot_policy:'#9A87CD'};
  for(const [type,filter] of Object.entries(groupFor)){
    const opts=actions.filter(filter).map(a=>[(a.disabled?'○ ':'')+a.label.replace(/\s*\[[^\]]+\]/g,'').replace(/[←→↑↓]/g,''),a.id]);
    define(type,{message0:'%1 %2 秒',args0:[{type:'field_dropdown',name:'ACTION',options:opts},{type:'field_number',name:'SECONDS',value:type==='robot_policy'?15:3,min:.1,max:90,precision:.1}],previousStatement:null,nextStatement:null,colour:colors[type],tooltip:function(){const a=actions.find(a=>a.id===this.getFieldValue('ACTION'));return (a?.description||'')+(a?.disabled?' 当前不可运行。':' 持续指定的仿真时间后停止此动作。');}});
  }
  define('robot_wait',{message0:'等待 %1 秒',args0:[{type:'field_number',name:'SECONDS',value:1,min:0,max:90,precision:.1}],previousStatement:null,nextStatement:null,colour:'#D4AA58',tooltip:'保持当前状态并等待指定的仿真时间。'});
  define('robot_repeat',{message0:'重复 %1 次',args0:[{type:'field_number',name:'COUNT',value:2,min:1,max:30,precision:1}],message1:'%1',args1:[{type:'input_statement',name:'BODY'}],previousStatement:null,nextStatement:null,colour:'#D4AA58',tooltip:'按顺序重复执行内部积木，最多 30 次。'});
  define('robot_if',{message0:'如果 %1 %2 %3',args0:[{type:'field_dropdown',name:'SENSOR',options:sensors},{type:'field_dropdown',name:'COMPARE',options:[['>','gt'],['<','lt'],['=','eq']]},{type:'field_number',name:'VALUE',value:.1,min:-10000,max:10000}],message1:'那么 %1',args1:[{type:'input_statement',name:'BODY'}],message2:'否则 %1',args2:[{type:'input_statement',name:'ELSE'}],previousStatement:null,nextStatement:null,colour:'#D4AA58',tooltip:'读取实时物理状态，根据条件选择一个分支。高度和位置单位为米，倾角单位为度。'});
  define('robot_read',{message0:'记录 %1',args0:[{type:'field_dropdown',name:'SENSOR',options:sensors}],previousStatement:null,nextStatement:null,colour:'#64B3AB',tooltip:'将仿真传感器的实时读数写到运行记录。'});
  define('robot_log',{message0:'记录文字 %1',args0:[{type:'field_input',name:'TEXT',text:'你好，小小白！'}],previousStatement:null,nextStatement:null,colour:'#64B3AB',tooltip:'在运行记录中输出一条消息，不代表机器人语音。'});
  const hardwareGroups={robot_interact:[['显示表情','emotion'],['播放声音','sound'],['语音对话','voice'],['音乐律动','music']],robot_vision:[['相机拍照','camera'],['图像对话','vision']],robot_ai:[['AI 对话与工具调用','chat'],['读取长期记忆','memory'],['查询知识库','knowledge'],['备忘提醒','memo']],robot_hardware:[['关节示教','teach'],['读取电池','battery'],['牵手跟随','lead'],['拥抱交互','hug']]};
  for(const [type,options] of Object.entries(hardwareGroups))define(type,{message0:'%1 ◇ 待接入',args0:[{type:'field_dropdown',name:'CAPABILITY',options}],previousStatement:null,nextStatement:null,colour:type==='robot_ai'?'#BD90B5':type==='robot_vision'?'#71ACBC':'#B5A5C9',tooltip:'仓库已有相关接口，本地工坊尚未连接实体硬件或 AI 服务。拖入程序后，运行前会说明所需条件。'});
}

const block=(type,fields)=>({kind:'block',type,...(fields?{fields}:{})});
function toolbox(){return {kind:'categoryToolbox',contents:[
  {kind:'category',name:'事件',colour:'#D7AF51',contents:[block('robot_start')]},
  {kind:'category',name:'运动',colour:'#8099DD',contents:[block('robot_motion',{ACTION:'balance'}),block('robot_motion',{ACTION:'forward'}),block('robot_motion',{ACTION:'left'}),block('robot_motion',{ACTION:'stop'}),block('robot_motion',{ACTION:'reset'})]},
  {kind:'category',name:'动作',colour:'#A18ACA',contents:[{kind:'label',text:'上肢手势 · 双腿维持平衡'},block('robot_gesture',{ACTION:'gesture:wave'}),block('robot_gesture',{ACTION:'gesture:dance'}),{kind:'label',text:'全身策略 · 时长可调整'},block('robot_policy',{ACTION:'gymnastics',SECONDS:46}),block('robot_policy',{ACTION:'peek',SECONDS:15}),{kind:'label',text:'自动准备场景与姿态'},block('robot_ground'),block('robot_skate'),{kind:'label',text:'○ 开头的动作尚未具备运行条件'}]},
  {kind:'category',name:'控制',colour:'#D4AA58',contents:[block('robot_wait'),block('robot_repeat'),block('robot_if')]},
  {kind:'category',name:'感知',colour:'#64B3AB',contents:[block('robot_read'),block('robot_log'),{kind:'label',text:'实体相机尚未接入'},block('robot_vision')]},
  {kind:'category',name:'声光',colour:'#B5A5C9',contents:[{kind:'label',text:'需要实体机器人与相关服务'},block('robot_interact')]},
  {kind:'category',name:'AI 智能',colour:'#BD90B5',contents:[{kind:'label',text:'需配置模型服务 · 当前未连接'},block('robot_ai')]},
  {kind:'category',name:'硬件',colour:'#A5A4BF',contents:[{kind:'label',text:'需要实体机器人'},block('robot_hardware')]}
]};}

function compileChain(first){const result=[];for(let b=first;b;b=b.getNextBlock()){
  if(!b.isEnabled())continue;
  const v=k=>b.getFieldValue(k),n=k=>Number(v(k));let step={id:b.id};
  if(['robot_motion','robot_gesture','robot_ground','robot_policy','robot_skate'].includes(b.type))Object.assign(step,{op:'action',action:v('ACTION'),seconds:n('SECONDS')});
  else if(b.type==='robot_wait')Object.assign(step,{op:'wait',seconds:n('SECONDS')});
  else if(b.type==='robot_repeat')Object.assign(step,{op:'repeat',count:n('COUNT'),body:compileChain(b.getInputTargetBlock('BODY'))});
  else if(b.type==='robot_if')Object.assign(step,{op:'if',sensor:v('SENSOR'),compare:v('COMPARE'),value:n('VALUE'),body:compileChain(b.getInputTargetBlock('BODY')),else:compileChain(b.getInputTargetBlock('ELSE'))});
  else if(b.type==='robot_read')Object.assign(step,{op:'read',sensor:v('SENSOR')});
  else if(b.type==='robot_log')Object.assign(step,{op:'log',text:v('TEXT')});
  else if(['robot_interact','robot_vision','robot_ai','robot_hardware'].includes(b.type))Object.assign(step,{op:'hardware',capability:v('CAPABILITY')});
  else throw Error('发现无法执行的积木：'+b.type);
  result.push(step);
}return result;}
function compile(){const tops=workspace.getTopBlocks(true).filter(b=>b.isEnabled()),starts=tops.filter(b=>b.type==='robot_start');if(starts.length!==1)throw Error('请保留一个「当点击运行」开始积木');if(tops.length!==1)throw Error('还有未连接的积木，请连接到开始积木或删除后再运行');return {version:1,steps:compileChain(starts[0].getNextBlock())};}

function make(type,fields={}){const b=workspace.newBlock(type);for(const [k,v]of Object.entries(fields))b.setFieldValue(String(v),k);b.initSvg();b.render();return b;}
function chain(parent,blocks,input=null){let connection=input?parent.getInput(input).connection:parent.nextConnection;for(const b of blocks){connection.connect(b.previousConnection);connection=b.nextConnection;}return blocks.at(-1);}
const examples=[
  {id:'hello',title:'你好，小小白',description:'第一个程序：站稳、挥手，再读取身体高度。认识顺序执行。',level:'入门 · 顺序',icon:'01'},
  {id:'walk',title:'小小巡游家',description:'前进与转向交替重复，用相同的积木拼出不同路线。',level:'基础 · 循环',icon:'02'},
  {id:'sense',title:'平衡小侦探',description:'读取身体高度，判断是否站稳。用真实状态决定下一步。',level:'进阶 · 条件',icon:'03'},
  {id:'show',title:'小白的休息日',description:'自动准备坐凳场景，观察双腿运动，再回到站姿挥手。',level:'探索 · 场景',icon:'04'}
];
function loadExample(id,announce=true){
  if(['running','stopping'].includes(lastState?.program.status)){toast('请先停止运行中的程序');return;}
  workspace.clear();const start=make('robot_start');start.moveBy(50,42);
  const act=(type,action,seconds)=>make(type,{ACTION:action,SECONDS:seconds});
  if(id==='hello')chain(start,[act('robot_motion','balance',2),act('robot_gesture','gesture:wave',4),make('robot_wait',{SECONDS:1}),make('robot_read',{SENSOR:'height'}),make('robot_log',{TEXT:'你好，小小白！'})]);
  if(id==='walk'){const r=make('robot_repeat',{COUNT:2});chain(start,[act('robot_motion','reset',1),r,make('robot_read',{SENSOR:'x'})]);chain(r,[act('robot_motion','forward',2),act('robot_motion','left',2),make('robot_wait',{SECONDS:1})],'BODY');}
  if(id==='sense'){const condition=make('robot_if',{SENSOR:'height',COMPARE:'gt',VALUE:.1});chain(start,[act('robot_motion','balance',2),make('robot_read',{SENSOR:'pitch'}),condition]);chain(condition,[act('robot_gesture','gesture:wave',3),make('robot_log',{TEXT:'身体高度超过 0.1 米'})],'BODY');chain(condition,[make('robot_log',{TEXT:'身体较低，准备复位'}),act('robot_motion','reset',1)],'ELSE');}
  if(id==='show')chain(start,[act('robot_ground','chill_chair',8),make('robot_read',{SENSOR:'height'}),act('robot_motion','reset',2),act('robot_gesture','gesture:wave',4)]);
  $('#projectName').value=examples.find(e=>e.id===id).title;
  workspace.getToolbox().clearSelection();workspace.scrollCenter();save();updateCode();if(announce)toast('示例已加载。可以修改积木，然后运行。');
}

function pythonSource(){
  const p=compile(),str=s=>JSON.stringify(s);
  function steps(rows,indent=4){const pad=' '.repeat(indent);return rows.map(s=>{
    let v;
    if(s.op==='action')v=`action(${str(s.action)}, ${s.seconds})`;
    if(s.op==='wait')v=`wait(${s.seconds})`;
    if(s.op==='log')v=`record(${str(s.text)})`;
    if(s.op==='read')v=`sensor(${str(s.sensor)})`;
    if(s.op==='repeat')v=`repeat(${s.count}, [\n${steps(s.body,indent+4)}\n${pad}])`;
    if(s.op==='if')v=`when(${str(s.sensor)}, ${str(s.compare)}, ${s.value}, [\n${steps(s.body,indent+4)}\n${pad}], [\n${steps(s.else,indent+4)}\n${pad}])`;
    if(s.op==='hardware')v=`{"op": "hardware", "capability": ${str(s.capability)}}`;
    return pad+v+',';
  }).join('\n');}
  return `# 小小白创造工坊 — ${$('#projectName').value.replace(/[\r\n]/g,' ')}\n# 先启动 studio_main.py；此程序通过本地服务运行真实仿真。\n# 动作时长使用仿真时间，场景准备完成后开始计时。\nimport json\nimport time\nfrom urllib.request import Request, urlopen\n\nBASE = ${str(location.origin)}\n\ndef action(name, seconds):\n    return {"op": "action", "action": name, "seconds": seconds}\n\ndef wait(seconds):\n    return {"op": "wait", "seconds": seconds}\n\ndef repeat(count, body):\n    return {"op": "repeat", "count": count, "body": body}\n\ndef when(sensor, compare, value, body, otherwise):\n    return {"op": "if", "sensor": sensor, "compare": compare,\n            "value": value, "body": body, "else": otherwise}\n\ndef sensor(name):\n    return {"op": "read", "sensor": name}\n\ndef record(text):\n    return {"op": "log", "text": text}\n\nprogram = {"version": 1, "steps": [\n${steps(p.steps)}\n]}\n\ndef call(path, data=None):\n    request = Request(BASE + "/api/" + path,\n        data=json.dumps(data).encode("utf-8") if data is not None else None,\n        headers={"Content-Type": "application/json"})\n    with urlopen(request, timeout=10) as response:\n        return json.load(response)\n\nif __name__ == "__main__":\n    call("run", program)\n    seen = 0\n    try:\n        while True:\n            state = call("state")["program"]\n            for row in state["logs"][seen:]:\n                print(row["text"])\n            seen = len(state["logs"])\n            if state["status"] not in ("running", "stopping"):\n                if state["status"] == "error":\n                    raise RuntimeError("程序执行失败，请查看上方记录")\n                break\n            time.sleep(0.15)\n    except KeyboardInterrupt:\n        call("stop", {})\n`;
}
function updateCode(){if(!workspace)return;$('#blockCount').textContent=workspace.getAllBlocks(false).length;try{$('#pythonCode').textContent=pythonSource();}catch(e){$('#pythonCode').textContent='# '+e.message;}}
function showExamples(){dialog('从一个小作品开始',`<p class="tutorial-intro">每个示例都可以运行、修改和保存。加载示例前会保留当前作品的本机备份。</p><div class="example-grid">${examples.map(e=>`<button class="example-card" data-example="${e.id}"><span class="number">PROJECT / ${e.icon}</span><h3>${e.title} <span style="float:right;color:#bfa9da">↗</span></h3><p>${e.description}</p><span class="badge">${e.level}</span></button>`).join('')}</div>`);$('#dialogBody').querySelectorAll('[data-example]').forEach(b=>b.onclick=()=>{backup();loadExample(b.dataset.example);$('#drawer').close();});}
function backup(){try{localStorage.setItem(STORAGE+'-backup',JSON.stringify(project()));}catch{}}
function showTutorial(){dialog('从积木到真实机器人',`<p class="tutorial-intro">适合四年级及以上同学。先让机器人完成一个小动作，再加入循环与判断，最后追问它为什么能保持平衡。</p>${[
['连接程序','从左侧选择积木，拖到「当点击运行」下方，听到吸附反馈后松开。只有连接完整的程序才能运行。右键积木可复制或删除；Ctrl+Z 可以撤销。'],
['观察一次动作','点击「运行程序」。执行中的积木会高亮，右侧显示真实仿真的关节姿态；每个动作按指定的仿真秒数运行，然后停止。随时点击「停止」取消整个程序。'],
['学会重复与判断','把动作拖进「重复」积木。用「如果身体高度 > 0.1」观察条件分支；高度单位为米，倾角单位为度。比较预想与传感器记录。'],
['理解自动准备','坐凳、轮滑与地面动作会自动准备场景和初始姿态。这里的姿态准备是仿真复位，不代表机器人学会了自主坐下或起身。准备完成后才开始动作计时。'],
['走近控制与学习','积木 → 动作调度 → 已有策略/关节编排 → 电机模型 → 物理状态。观察动作不是训练模型；「能力地图」会说明哪些模型和硬件尚未接入。'],
['把想法带走','作品自动保存到当前浏览器。点击「导出项目」保存 JSON，可用右上角导入按钮恢复。「Python」页可下载真正能调用本地工坊运行的代码。']
].map(([t,d],i)=>`<div class="tutorial-step"><span>${i+1}</span><div><h3>${t}</h3><p>${d}</p></div></div>`).join('')}<div class="notice">真实控制也可能失衡。记录跌倒前的倾角、动作和持续时间，停止程序后复位，再修改一个参数验证。上肢舞蹈和激动摆臂不包含抬脚或跺脚。</div><details><summary>给老师的提问卡</summary><p>为什么手臂摆动会影响平衡？身体高度能完全代表是否站稳吗？仿真时间和现实等待时间为什么可能不同？一个训练任务需要环境、观察、动作、奖励和怎样的检验？</p></details><details><summary>恢复加载示例前的作品</summary><p>本机保留最近一次切换示例前的备份。</p><button class="button-outline" id="restoreBackup">恢复上个作品</button></details><div class="reference-links">编程交互参考：<a target="_blank" rel="noopener" href="https://ucode4.ubtrobot.com/">uCode</a> · <a target="_blank" rel="noopener" href="https://yanpro.ubtrobot.com/#/tutorial">Yanshee Pro 基础课程教程</a>。本工坊是小小白项目的独立实现。</div>`,'LEARN BY MAKING');$('#restoreBackup').onclick=()=>{try{restore(JSON.parse(localStorage.getItem(STORAGE+'-backup')));$('#drawer').close();toast('已恢复上个作品');}catch(e){toast(e.message);}};}
function sourceFor(a){if(a.id.startsWith('gesture:'))return 'src/gestures.py → src/moves/upper_body.py';if(a.id.startsWith('skate'))return 'src/moves/skate.py → src/sim/scenes.py';if(a.group==='地面动作')return 'src/moves/chill.py / propup.py → src/sim/scenes.py';if(['gymnastics','peek'].includes(a.id))return 'src/moves/dance.py → src/agents/*.onnx';return a.disabled?'mjlab_xiaoxiaobai/ · 训练任务 / 部署条件':'src/sim/actions.py → src/moves/walk.py';}
function showCapabilities(){const usable=actions.filter(a=>!a.disabled&&a.id!=='quit');dialog('机器人能力地图',`<p class="tutorial-intro">动作直接取自当前仿真目录；源接口清单从仓库的 API 路由自动读取。当前运行目标为本地仿真，硬件与 AI 服务未连接。</p><div class="cap-summary"><div><b>${usable.length}</b>可用仿真动作</div><div><b>${actions.filter(a=>a.disabled).length}</b>有条件限制的动作</div><div><b>${catalog.api.length}</b>仓库 API 接口</div></div><input id="capSearch" class="cap-search" placeholder="搜索能力，例如：轮滑、起身、语音、相机…" aria-label="搜索能力"><h3 class="cap-heading">动作与控制</h3><div id="capActions">${actions.filter(a=>a.id!=='quit').map(a=>`<article class="cap-row" data-search="${escape(a.label+' '+a.description)}"><strong>${escape(a.label)}</strong><span class="${a.disabled?'unavailable':''}">${a.disabled?'条件不足':'仿真可运行'}</span><p>${escape(a.disabled||a.description)}</p><code>${sourceFor(a)}</code></article>`).join('')}</div><h3 class="cap-heading">完整源接口 · 当前未接入运行器</h3><div class="notice">以下清单帮助理解整个机器人软件。涉及摄像头、麦克风、屏幕、电池、音乐、网络、记忆和 AI 的接口仍需实体机器人或相关服务。工坊不会伪造这些执行结果，也不会由积木触发训练任务。</div><div>${catalog.api.map(a=>`<article class="cap-row" data-search="${escape(a.group+' '+a.summary+' '+a.path)}"><strong>${escape(a.group)} · ${escape(a.name)}</strong><span class="unavailable">源接口</span><p>${escape(a.summary)}</p><code>${escape(a.method+' '+a.path)}</code></article>`).join('')}</div>`,'UNDER THE HOOD');$('#capSearch').oninput=e=>{const q=e.target.value.toLowerCase();$('#dialogBody').querySelectorAll('[data-search]').forEach(row=>row.hidden=!row.dataset.search.toLowerCase().includes(q));};}

function restore(p){if(['running','stopping'].includes(lastState?.program.status))throw Error('请先停止程序');if(!p||p.format!=='xiaoxiaobai-studio'||p.version!==1||!p.workspace)throw Error('不是支持的小小白项目文件');const previous=project();try{Blockly.serialization.workspaces.load(p.workspace,workspace);if(workspace.getAllBlocks(false).length>200)throw Error('项目最多 200 块积木');$('#projectName').value=String(p.name||'导入的作品').slice(0,40);}catch(e){Blockly.serialization.workspaces.load(previous.workspace,workspace);throw e;}workspace.scrollCenter();save();updateCode();}
function renderState(s){
  lastState=s;const sim=s.sim,program=s.program,busy=['running','stopping'].includes(program.status);
  $('#runBtn').disabled=!s.ready||busy;$('#resetBtn').disabled=!s.ready||busy;$('#stopBtn').disabled=!s.ready;
  $('#connection').className='status-pill'+(sim.error?' error':s.ready?'':' loading');$('#connection').innerHTML='<i></i>'+(sim.error?'仿真异常':s.ready?'已连接':'正在加载');
  $('#simMessage').textContent=sim.error||sim.message||'正在加载控制策略…';$('#simMessage').title=$('#simMessage').textContent;
  const names={standing:'站立场景',skate:'轮滑场景',propup:'仰躺 / 撑坐场景',chill_chair:'坐凳场景',chill_sit:'坐地场景',chill_lie:'仰躺场景',wake_stretch:'伸展场景'};
  $('#sceneName').textContent=sim.phase==='preparing'?'正在自动准备场景与姿态…':names[sim.scene]||'准备中';
  if(sim.sensors){$('#height').innerHTML=(sim.sensors.height*100).toFixed(1)+'<em>cm</em>';$('#pitch').innerHTML=sim.sensors.pitch.toFixed(1)+'<em>°</em>';$('#balance').textContent=sim.sensors.upright?'站稳':'非站立';stage.update(sim);}
  $('#executionStatus').textContent={idle:'准备创作',running:'正在执行…',stopping:'正在停止…',done:'程序已完成',stopped:'已停止',error:'运行异常'}[program.status]||'';
  if(activeBlock!==program.block){workspace.highlightBlock(program.block||null);activeBlock=program.block;}
  const stamp=JSON.stringify(program.logs);if($('#logs').dataset.stamp!==stamp&&program.logs.length){$('#logs').dataset.stamp=stamp;$('#logs').innerHTML=program.logs.map(l=>`<div class="log-row ${escape(l.kind)}"><time>${escape(l.time)}</time><span>${escape(l.text)}</span></div>`).join('');$('#logs').scrollTop=$('#logs').scrollHeight;}
  $('#logCount').textContent=program.logs.length;
}
async function poll(){try{renderState(await api('state'));}catch(e){$('#connection').className='status-pill error';$('#connection').innerHTML='<i></i>连接断开';$('#simMessage').textContent='无法连接本地工坊，请检查启动窗口。';$('#runBtn').disabled=true;$('#resetBtn').disabled=true;}finally{setTimeout(poll,120);}}

async function init(){
  catalog=await api('catalog');actions=catalog.actions;defineBlocks();
  const theme=Blockly.Theme.defineTheme('xiaoxiaobai',{base:Blockly.Themes.Classic,componentStyles:{workspaceBackgroundColour:'#fbfbfe',toolboxBackgroundColour:'#ffffff',toolboxForegroundColour:'#8a7b9d',flyoutBackgroundColour:'#f4f2fa',flyoutForegroundColour:'#8f7ca4',flyoutOpacity:1,scrollbarColour:'#d4c9e4',insertionMarkerColour:'#b19bd5',insertionMarkerOpacity:.4},fontStyle:{family:'Microsoft YaHei, sans-serif',weight:'normal',size:12},startHats:true});
  workspace=Blockly.inject('blockly',{toolbox:toolbox(),theme,renderer:'zelos',media:'vendor/media/',grid:{spacing:22,length:2,colour:'#e4deee',snap:true},zoom:{controls:true,wheel:true,startScale:.9,maxScale:1.3,minScale:.45,scaleSpeed:1.1},move:{scrollbars:true,drag:true,wheel:true},trashcan:true,sounds:false});
  const old=localStorage.getItem(STORAGE);if(old){try{restore(JSON.parse(old));}catch{loadExample('hello',false);}}else loadExample('hello',false);
  workspace.addChangeListener(e=>{if(!e.isUiEvent){save();updateCode();}});
  new ResizeObserver(()=>Blockly.svgResize(workspace)).observe($('.workspace-area'));
  let resizeTimer;
  window.addEventListener('resize',()=>{clearTimeout(resizeTimer);resizeTimer=setTimeout(()=>{Blockly.svgResize(workspace);workspace.zoomToFit();},180);});
  sourceReady=true;poll();stage.init().catch(e=>{$('#stageLoading').textContent='3D 显示失败：'+e.message;});
  $('#runBtn').onclick=async()=>{try{const p=compile();await api('run',p);toast('程序开始，观察右侧机器人与运行记录');await api('state').then(renderState);}catch(e){toast(e.message);}};
  $('#stopBtn').onclick=async()=>{try{await api('stop',{});toast('已发送停止指令');}catch(e){toast(e.message);}};
  $('#resetBtn').onclick=async()=>{try{await api('run',{version:1,steps:[{op:'action',action:'reset',seconds:1}]});toast('正在复位到初始站姿');}catch(e){toast(e.message);}};
  $('#undoBtn').onclick=()=>workspace.undo(false);
  $('#fitBtn').onclick=()=>{workspace.getToolbox().clearSelection();workspace.zoomToFit();};
  $('#cameraBtn').onclick=()=>stage.home();
  $('#saveBtn').onclick=()=>{save();download(($('#projectName').value||'小小白作品')+'.json',JSON.stringify(project(),null,2));toast('项目已导出，可随时导入继续创作');};
  $('#projectName').oninput=()=>{save();updateCode();};
  $('#moreBtn').onclick=()=>$('#importFile').click();
  $('#importFile').onchange=async e=>{try{const f=e.target.files[0];if(!f)return;if(f.size>200000)throw Error('项目文件不能超过 200 KB');backup();restore(JSON.parse(await f.text()));toast('项目导入成功');}catch(e){toast('导入失败：'+e.message);}finally{e.target.value='';}};
  const tab=python=>{$('#blocksTab').classList.toggle('active',!python);$('#pythonTab').classList.toggle('active',python);$('#blocksTab').setAttribute('aria-selected',!python);$('#pythonTab').setAttribute('aria-selected',python);$('#codePanel').hidden=!python;$('#blockly').style.visibility=python?'hidden':'visible';$('.workspace-hint').hidden=python;updateCode();if(!python)Blockly.svgResize(workspace);};
  $('#blocksTab').onclick=()=>tab(false);$('#pythonTab').onclick=()=>tab(true);
  $('#exportPython').onclick=()=>{try{download('xiaoxiaobai_program.py',pythonSource(),'text/x-python');}catch(e){toast(e.message);}};
  $('#examplesBtn').onclick=showExamples;$('#helloExample').onclick=()=>{backup();loadExample('hello');};$('#tutorialBtn').onclick=showTutorial;$('#capabilitiesBtn').onclick=showCapabilities;
  $('#aboutBtn').onclick=()=>dialog('关于小小白创造工坊',`<p class="tutorial-intro">面向机器人学习的积木编程环境。使用项目自身的 MuJoCo、BAM 电机模型与 ONNX 控制策略，网页显示实际物理关节状态。</p><div class="notice">当前版本支持本地仿真编排；未提供实体机器人烧录、云端训练或 AI 服务连接。硬件与 AI 分类保留了明确的待接入积木与源接口说明。</div><p class="tutorial-intro">积木编辑器：Blockly 13.5.0（Apache-2.0）。3D 显示：仓库已有 Three.js 与机器人 CAD 模型。项目代码遵循原仓库 GPL-3.0-or-later。</p><div class="reference-links"><a href="https://ucode4.ubtrobot.com/" target="_blank" rel="noopener">uCode 交互参考</a> · <a href="https://yanpro.ubtrobot.com/#/tutorial" target="_blank" rel="noopener">Yanshee Pro 教程参考</a></div>`);
}
$('#closeDialog').onclick=()=>$('#drawer').close();$('#drawer').addEventListener('click',e=>{if(e.target===$('#drawer')){const r=e.target.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)e.target.close();}});
if(document.readyState==='loading')await new Promise(resolve=>document.addEventListener('DOMContentLoaded',resolve,{once:true}));
init().catch(e=>{toast('工坊初始化失败：'+e.message);$('#simMessage').textContent=e.message;console.error(e);});
