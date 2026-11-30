from pathlib import Path
from html import escape as E
import json
import shutil
from course_content import *

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'交付文件'
BUILD=ROOT/'build'
OUT.mkdir(exist_ok=True)
BUILD.mkdir(exist_ok=True)
(OUT/'assets').mkdir(exist_ok=True)
for name in ['xiaoxiaobai_reference.jpg','xiaoxiaobai_parts.jpg','mozi_reference.png']:
    shutil.copy2(ROOT/'assets'/name,OUT/'assets'/name)
for name in ['mozi_image2.png','mozi_image3.png','mozi_image4.png','mozi_image6.jpeg']:
    shutil.copy2(ROOT/'assets'/name,OUT/'assets'/name)

def ul(items,cls=''):
    return f'<ul class="{cls}">'+''.join(f'<li>{E(x)}</li>' for x in items)+'</ul>'
def ol(items):
    return '<ol>'+''.join(f'<li>{E(x)}</li>' for x in items)+'</ol>'
def paras(items):
    return ''.join('<p>'+E(x)+'</p>' for x in items)
def table(headers,rows):
    return '<table><thead><tr>'+''.join('<th>'+E(str(h))+'</th>' for h in headers)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+E(str(c))+'</td>' for c in row)+'</tr>' for row in rows)+'</tbody></table>'

ROBOT_ROWS=[
 ['小小白','20 自由度；IMU、表情屏、摄像头与音频；项目提供运动与训练流程','综合主平台：部件、仿真、步态、视觉、语音、交互','教师先验收相机、音频、服务账号与策略版本。'],
 ['Fanduck / Microduck','Fanduck 为 Microduck 非官方复刻；公开制作资料与只读姿态镜像工作台','对比平台：身体差异、装配、关节观察、双足步态与策略比较','不假定复刻工作台能控制机器人；运动需单独核对上游软件与实机配置。'],
 ['MOZI','19 自由度；mozi_rl 提供离线仿真、动作重定向及强化/模仿学习；实机与网页调试由 mozi_runtime 承担','结构与控制平台：组装、标零、反馈、仿真与策略比较','IMU 等配置结合产品说明核对；视觉、音频为预留扩展。']]
RULES=[
 '每课都经历提出预测、查找依据、做实验、记录结果和解释差异。AI 的回答必须接受资料和实验检验。',
 '小学四至六年级以图卡、滑块、观察和口述为主。初中组增加变量、函数、状态机、数据分析和奖励设计。两组共享主题，不强求相同代码量。',
 '本课程目标是建立可验证的机器人基础模型并完成小任务。16 节课不等于掌握完整控制理论或保证从零训练出稳定步态。',
 '预训练策略的运行、训练时参数更新、大语言模型的任务规划，必须在学生讲述中分清。',
 '组装采用教师预装电源与躯干、小组装配模块、全班组合与验收。整机从零采购、焊接、打印和训练不计入 24 小时课堂。']

CSS='''
*{box-sizing:border-box} html{scroll-behavior:smooth}body{margin:0;color:#191822;font-family:"Microsoft YaHei","Noto Sans CJK SC",sans-serif;background:#e8ecf3}a{color:#244b9b}h1,h2,h3,p{margin-top:0}h1{font-size:38px;line-height:1.25}h2{font-size:27px;line-height:1.25;margin:0 0 16px}h3{font-size:17px;margin:18px 0 7px}p,li{font-size:15px;line-height:1.65}ul,ol{padding-left:23px;margin:8px 0 12px}li{margin-bottom:5px}table{border-collapse:collapse;width:100%;font-size:13px;line-height:1.5}td,th{padding:9px 11px;border:1px solid #cdd3df;text-align:left;vertical-align:top}th{background:#19365a;color:white}tr:nth-child(even) td{background:#f1f6fb}.page{width:794px;min-height:1122px;margin:22px auto;padding:48px 50px;background:white;position:relative;break-after:page}.page:last-child{break-after:auto}.eyebrow{font-size:12px;font-weight:800;letter-spacing:2px;color:#4e5269;margin:0 0 14px}.lead{font-size:19px;line-height:1.65}.small{font-size:12px;line-height:1.5;color:#4c5261}.two{display:grid;grid-template-columns:1fr 1fr;gap:22px}.fact{font-size:34px;font-weight:900;color:#1761b5}.muted{color:#555e70}.label{font-weight:800}.question{font-size:19px;font-weight:700;margin:16px 0}.source-line{font-size:10px;color:#697181;margin-top:14px}.lesson-page{padding:37px 45px}.lesson-page h2{font-size:25px;margin-bottom:8px}.lesson-page p,.lesson-page li{font-size:13.4px;line-height:1.52;margin-bottom:5px}.lesson-page h3{font-size:15px;margin:12px 0 5px}.lesson-page ol,.lesson-page ul{margin-top:4px;margin-bottom:8px}.lesson-page .question{font-size:16px}.lesson-page .two{gap:18px}.blank{height:71px;border-bottom:1px solid #b6bfce;margin:9px 0 16px}.worksheet p,.worksheet li{font-size:15px}.worksheet td{height:31px}.worksheet .blank{height:60px}.toolbar{position:fixed;top:12px;right:18px;z-index:20;background:#191822;padding:10px 14px;border-radius:12px;color:white;box-shadow:0 4px 14px #0003}.toolbar button,.toolbar select{font:14px "Microsoft YaHei";border:0;border-radius:6px;padding:7px 10px;margin:0 3px;cursor:pointer}.toolbar span{font-size:12px;margin:0 8px}
@media print{body{background:white}.page{margin:0;box-shadow:none;width:210mm;min-height:297mm}.toolbar{display:none!important}@page{size:A4;margin:0}a{color:inherit;text-decoration:none}}
'''

def html_document(title,body,extra_css='',script=''):
    return '<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+E(title)+'</title><style>'+CSS+extra_css+'</style></head><body>'+body+script+'</body></html>'

pages=[]
def page(title,body,kicker='教师教案',cls=''):
    pages.append(f'<section class="page {cls}"><p class="eyebrow">{E(kicker)}</p><h2>{E(title)}</h2>{body}</section>')

page('AI机器人探索营',f'<p class="lead">{SUBTITLE}</p><p class="fact">16 节课 × 90 分钟 = 24 小时</p><p class="lead">小学四年级起与初中生<br>2027年季度班<br>主讲导师：Soar</p><h3>本课程希望学生真正会什么</h3>'+ul([
 '用自己的话解释机器人由哪些部件组成，传感和动作如何连接。',
 '完成一个装配模块，认识零位、关节方向与调试过程。',
 '在仿真与记录中解释走路、平衡和反馈的关系。',
 '完成一个有异常处理的感知互动任务。',
 '用实验说明策略怎样学习，以及为什么仿真成果需要实机验证。',
 '使用 AI 提问、阅读资料、提出假设和检查代码，同时保留自己的判断与证据。'])+
 '<h3>教学定位</h3>'+paras(RULES)+
 '<p class="small">教学设计依据核对日期：2026年11月30日。设计中的实验与教学指标是课程建议，不是三款机器人的出厂性能承诺。</p>',kicker='2027年季度班 · 教师用书')

rows=[]
for l in LESSONS:
    rows.append([f'{l["n"]:02d}',l['title'],l['metric'].split('；')[0]])
page('16 节课程总览',table(['课次','主题','主要成果'],rows)+
 '<h3>学习路径</h3><p>前四课先把身体和动作对上号，中间八课建立仿真、运动与感知互动的联系，最后四课理解学习、评估和实机验证。</p>')

page('三款机器人的课堂分工',table(['平台','已核对能力','建议课堂角色','需要课前确认'],ROBOT_ROWS)+
 '<h3>推荐的课堂配置</h3>'+ul([
 '建议 12–16 人，3–4 人一组，设操作员、记录员、检查员和讲解员并轮换。每班安排教师与动手实践助教。',
 '每组一台电脑和一套模块教具；实机采用轮转站。可以先用一台稳定的小小白作为主平台，MOZI 与 Fanduck 作为轮转或展示平台。',
 '教师准备一台通过验收的整机、配套支架、地面软垫、零件盒、手动工具、颜色卡、卷尺和记录材料。',
 '仿真推理使用课前验证过的电脑。训练算力集中在教师设备，配齐预训练策略、训练录像与真实评估日志。'])+
 '<h3>开课前需要完成</h3>'+ul([
 '冻结机器人和软件版本，逐项验证相机、反馈、动作与停止功能，准备回退配置。',
 '核对 MOZI 模型与策略版本：mozi_rl 负责仿真和训练，实机与网页调试需配套 mozi_runtime，并按实际接口验收。',
 '核对模型、教材图片和宣传素材的具体使用范围。Fanduck 的软件、机械模型和实拍素材并非同一套授权。',
 '本套课件给出教学流程、任务与评价，不包含已经适配并实机验收的通用三平台控制程序。'])+
 '<p class="source-line">依据：S2、S3、S4、S5、S6。平台信息来自相应项目或用户资料，未进行本课程实机验证。</p>')

page('90 分钟课堂与季度排期',table(['时段','课堂环节','分钟'],TIMELINE)+
 '<h3>建议采用 12 周 16 次课</h3><p>“季度班”按 12 周排课。第 3、6、9、12 周各安排两次课，其余周一次；双课周建议分两天，每次仍为 90 分钟。具体日期按校历另定。若每周只能上一次，整个课程需要 16 周。</p>'+
 table(['周次','课次','周主题'],[[w,'、'.join(f'{n:02d}' for n in ns),' / '.join(LESSONS[n-1]['title'] for n in ns)] for w,ns in WEEKS])+
 '<p class="small">第 16 课可把比较与复盘时间合并为展示交流，但仍保留真实测试记录与个人问答。四个模块均含四次课，每模块 6 小时。</p>')

page('分层教学与 AI 使用方法',
 table(['维度','小学四至六年级','初中'],[
 ['表达方式','图卡、部件图、口述、操作观察','流程、变量、短程序、数据解释'],
 ['运动控制','方向、幅度、快慢、反馈现象','误差、时间序列、状态机与控制分工'],
 ['感知学习','识别对错、计数、改变一个条件','误检漏检、指标、训练与测试分开'],
 ['强化学习','奖励游戏、行为反例、训练过程观察','奖励组合、策略比较、泛化与部署条件'],
 ['完成标准','能解释并用记录支持判断','能复现并分析限制与失败原因']])+
 '<h3>每节课的 AI 问题模板</h3><p>我正在研究【问题】。这里是【资料原文或真实数据】。请区分事实、推测和未知，给出【解释或方案】及一个可以验证的方法。不要编造硬件接口或实验结果。我会先和老师核对，再进行实验。</p>'+
 '<h3>学生的五步学习习惯</h3>'+ol([
 '先预测：在询问 AI 前写下自己的判断。',
 '再求助：提供型号、资料和限制，问题只围绕一个目标。',
 '找依据：核对文档、单位、接口以及不确定项。',
 '做实验：只改变一个主要条件，记录重复结果与失败。',
 '回头解释：保留 AI 哪句话有帮助、哪句话被证据修正。'])+
 '<h3>教师组织方式</h3>'+paras([
 '使用教师管理的课堂服务与演示账号。学生实验优先用颜色卡、玩具物件和已获使用许可的素材，不采集同学身份信息作为识别任务。',
 '由教师审核可执行代码与硬件命令。学生可修改课堂练习中的变量与逻辑，实机只接受经过验证的动作与参数范围。',
 '断电装配；电池、充电、焊接与功率接线由成人处理。手指避开运动关节，保护区内一次只有负责操作的小组。停止卸力可能导致倒地，教师需要支架或承托。']))

page('评价与结课作品',
 '<p class="lead">推荐结课任务：颜色卡迎宾员。看见绿卡做欢迎动作，看见红卡停止，目标丢失时回到等待，记录至少五次测试。</p>'+
 '<p>进阶组可选择保护区内的定点移动任务，但前提是使用已验收的步态与场地。移动不是结课通过的必要条件。</p>'+
 table(['评价维度','分值','可观察证据'],[
 ['解释身体与运动','20','能指出结构、关节、传感与控制，并解释一步的支撑变化。'],
 ['实验设计与记录','25','保留条件、重复次数、失败结果和改进前后对照。'],
 ['任务与异常处理','25','任务完成条件明确，测试目标丢失、超时和停止。'],
 ['AI 使用与核验','15','记录一次有效提问及一次对 AI 回答的查证或修正。'],
 ['合作与表达','15','角色轮换，个人能独立回答追问，展示清晰。']])+
 '<h3>建议通过标准</h3><p>总分达到 70 分，并完成“说明停止方式、区分预训练与训练、提交真实记录”三项基础要求。此标准为课程建议，教师可按班级调整。</p>'+
 '<h3>作品袋清单</h3>'+ul(['部件图和模块装配检查表。','动作表、步态图或仿真对照记录。','感知测试、状态图和异常测试。','奖励规则、策略评估和仿真实机差异说明。','最终视频或现场演示，个人反思与下一步计划。'])+
 '<h3>不以这些表现代替理解</h3><p>一次成功的视频、复制来的大段代码、精美外壳和 AI 写出的结论，都不能单独证明学生掌握原理。允许仿真或录播答辩，但必须说明实际完成范围。</p>')

for l in LESSONS:
    body=f'<p class="small">{E(MODULES[l["module"]])}　｜　90 分钟　｜　{E(l["robot"])}</p><p class="question">{E(l["question"])}</p>'
    body+='<h3>学习目标与核心原理</h3>'+ul(l['goals'])+paras(l['concepts'])
    body+='<h3>40 分钟实践</h3>'+ol(l['steps'])
    body+='<p><b>成果与验收：</b>'+E(l['metric'])+'</p>'
    body+='<div class="two"><div><h3>小学基础任务</h3><p>'+E(l['primary'])+'</p></div><div><h3>初中进阶任务</h3><p>'+E(l['junior'])+'</p></div></div>'
    body+='<h3>AI 提问示例</h3><p>'+E(l['prompt'])+'</p>'
    body+='<h3>退出题与教师参考回答</h3><p><b>'+E(l['exit_question'])+'</b><br>'+E(l['answer'])+'</p>'
    body+='<p><b>易混淆观点：</b>'+E(l['misconception'])+'</p>'
    body+='<p><b>课前准备：</b>'+E(l['prep'])+'</p><p><b>备用方案：</b>'+E(l['fallback'])+'</p>'
    body+='<p class="source-line">参考：'+', '.join(l['sources'])+'。活动、提问和评价为本课程原创教学设计。</p>'
    page(f'{l["n"]:02d}  {l["title"]}',body,kicker='逐课教案',cls='lesson-page')

source_body=''
for s in SOURCES:
    link=('<a href="'+E(s['url'])+'">'+E(s['url'])+'</a>') if s['url'].startswith('https') else E(s['url'])
    source_body+=f'<h3>{s["id"]}　{E(s["title"])}</h3><p class="small">{link}</p><p>{E(s["note"])}</p>'
source_body+='<h3>对参考课程的适龄改编</h3><p>保留目标、原理与分层实验结构，把系统安装移到教师课前准备。将完整运动学推导转为关节和末端的体验，把机器学习框架讲解转为可观察的奖励与评估实验。Yanshee 的 Gazebo 示例不作为本课三款平台的直接环境，课程按项目资料采用已验证的 MuJoCo 环境。</p>'
source_body+='<p class="small">资料核对日期：2026年11月30日。Fanduck 与 Microduck 名称已按所给链接校正。项目后续更新不会自动改变本教案中的课堂验收要求。</p>'
page('资料来源与教学改编',source_body)

teacher_html=html_document(TITLE+' 教师教案','<div class="toolbar"><button onclick="window.print()">打印 / 保存PDF</button></div>'+''.join(pages))
(OUT/'教师教案.html').write_text(teacher_html,encoding='utf-8')

worksheets=[]
for l in LESSONS:
    body=f'<section class="page worksheet"><p class="eyebrow">学生实验记录　{l["n"]:02d} / 16</p><h2>{E(l["title"])}</h2><p>姓名：____________　小组：_______　日期：____________</p><p><b>本课问题：</b>{E(l["question"])}</p><h3>1　我的预测与依据</h3><div class="blank"></div><h3>2　今天只改变什么，保持什么不变</h3><div class="blank"></div>'
    body+='<h3>3　真实实验记录</h3>'+table(['次数','条件 / 输入','结果 / 反馈','失败或异常说明'],[[n,'','',''] for n in range(1,6)])
    body+='<p class="small">需要更多次数时复制本表。没有实际执行的结果请留空，不能用 AI 生成数据代替。</p>'
    body+='<h3>4　AI 帮助了什么，哪一点需要核对</h3><div class="blank"></div><h3>5　证据支持的结论与下一步</h3><div class="blank"></div>'
    body+=f'<h3>6　退出题</h3><p>{E(l["exit_question"])}</p><div class="blank"></div><p class="small">本课成果：{E(l["metric"])}</p></section>'
    worksheets.append(body)
(OUT/'学生实验记录册.html').write_text(html_document(TITLE+' 学生实验记录册','<div class="toolbar"><button onclick="window.print()">打印记录册</button></div>'+''.join(worksheets),'.worksheet{padding:40px 46px}.worksheet .blank{height:50px}.worksheet h3{margin-top:16px}'),encoding='utf-8')

slides=[]
def slide(title,body,n=0,phase='',notes='',kind='',image=None):
    module=(n-1)//4 if n else 0
    idx=len(slides)+1
    visual=f'<div class="visual"><img src="assets/{image}" alt="教学参考图"></div>' if image else ''
    content=f'<div class="slide-main {"has-image" if image else ""}"><div class="copy">{body}</div>{visual}</div>'
    slides.append(f'<section class="slide {kind}" data-lesson="{n}" style="--accent:{COLORS[module]}"><div class="slide-inner"><p class="kicker">{f"第 {n:02d} 课　{phase}" if n else phase}</p><h1>{E(title)}</h1>{content}<div class="slide-foot"><span>{E(MODULES[module]) if n else "AI机器人探索营 · Soar"}</span><span>{idx:03d}</span></div></div><aside class="speaker-notes">{E(notes)}</aside></section>')

slide(TITLE,'<p class="hero-sub">'+SUBTITLE+'</p><p class="hero-meta">2027年季度班<br>小学四年级起 · 初中生<br>16节课 · 每节90分钟</p><p class="hero-author">主讲导师：Soar</p>',phase='一起探索机器人',kind='title-slide')
slide('我们最终要解释的四件事',ol(['身体为什么能动，关节怎样协调。','机器人怎样保持平衡并迈出一步。','看见和听见的信号怎样变成行动。','策略怎样学习，怎样证明真的有改进。']),phase='课程目标')
slide('四个阶段，十六次实践','<div class="module-list">'+''.join(f'<p><b>{a*4+1:02d}–{a*4+4:02d}</b>　{E(t)}</p>' for a,t in enumerate(MODULES))+'</div>',phase='学习地图')
slide('三款身体，同一组科学问题',ul(['小小白：20自由度，连接动作、感知与交互。','Fanduck：Microduck非官方复刻，比较结构与步态。','MOZI：19自由度，结合 mozi_rl 观察仿真与运动学习。'])+'<p class="callout">以实际交付配置为准；MOZI 的视觉、音频属于待验证扩展。</p>',phase='平台介绍',notes='来源 S2、S3、S4、S5。MOZI 官方训练仓库：https://github.com/ZhibanpandaRobot/mozi_rl；实机执行与网页调试属于配套 mozi_runtime。不要把上游所有功能直接赋给复刻机。')
slide('AI 是我们的学习助手',ol(['先写自己的预测，再提出一个具体问题。','给 AI 资料和真实记录，让它标出不确定处。','核对解释、单位和接口，先在电脑上试。','用实验判断回答是否成立，保留失败结果。']),phase='学习方法')
slide('每个人都有一份工作','<div class="module-list"><p><b>操作员</b>　执行经过确认的步骤</p><p><b>记录员</b>　保存条件和真实结果</p><p><b>检查员</b>　核对装配、场地与停止方式</p><p><b>讲解员</b>　用证据解释小组结论</p></div><p class="callout">每节轮换角色，让每个人都动手、记录和解释。</p>',phase='合作方式')
slide('课堂实验的边界',ul(['断电装配，电池和功率接线由老师处理。','手指离开运动关节，实机在保护区内测试。','先认识停止方式；卸力后机器人可能倒下。','新代码、新动作和新策略经过老师检查后再运行。']),phase='动手前的约定')
slide('作品需要留下证据',ul(['一张身体图和一个装配模块。','动作、仿真与感知的真实记录。','包含失败处理的小任务。','一次改进，以及一个仍然不知道的问题。']),phase='我们的作品袋')

for l in LESSONS:
    n=l['n']
    notes='；'.join(l['sources'])+'。教师准备：'+l['prep']+' 备用方案：'+l['fallback']
    slide(l['title'],'<p class="big-question">'+E(l['question'])+'</p><h3>今天学会</h3>'+ul(l['goals'])+'<p class="platform">课堂平台：'+E(l['robot'])+'</p>',n,'任务出发',notes=notes,kind='mission')
    image={1:'xiaoxiaobai_parts.jpg',3:'mozi_image6.jpeg',4:'mozi_image2.png',5:'mozi_image4.png',15:'mozi_image3.png'}.get(n)
    slide('理解本课原理',ul(l['concepts']),n,'原理与示范',notes='参考：'+', '.join(l['sources'])+'。易混淆观点：'+l['misconception'],image=image)
    slide('40 分钟动手实验',ol(l['steps']),n,'实践任务',notes=notes)
    slide('向 AI 提一个好问题','<p class="prompt">'+E(l['prompt'])+'</p><p class="callout">先写自己的判断，再查资料。不要让 AI 替你编实验结果。</p>',n,'AI提问与核对',notes='由教师管理账号与服务；操作命令经过人工审核。')
    slide('同一个问题，两档挑战','<div class="challenge"><h3>小学基础任务</h3><p>'+E(l['primary'])+'</p><h3>初中进阶任务</h3><p>'+E(l['junior'])+'</p></div><p class="callout">先完成基础任务，再选择进阶。解释清楚比代码更长重要。</p>',n,'分层挑战',notes='教师按实际经验调整，不仅依据年级分组。')
    slide('用证据回答',f'<h3>本课成果</h3><p>{E(l["metric"])}</p><h3>离开教室前</h3><p class="big-question">{E(l["exit_question"])}</p><p class="small-note">先独立写一句回答，再和同伴比较。</p>',n,'比较与退出题',notes='教师参考回答：'+l['answer']+' 易混淆观点：'+l['misconception'])

SLIDE_CSS='''
body{background:#172136}.slide{width:1280px;height:720px;margin:30px auto;background:#fffdf7;position:relative;overflow:hidden;box-shadow:0 9px 30px #0003}.slide-inner{height:100%;padding:48px 62px 50px}.slide .kicker{font-size:18px;letter-spacing:1px;font-weight:800;color:#334b68;margin-bottom:16px}.slide h1{font-size:46px;line-height:1.2;margin:0 0 30px;letter-spacing:1px}.slide h3{font-size:26px;line-height:1.3;margin:24px 0 12px}.slide p,.slide li{font-size:27px;line-height:1.6}.slide ul,.slide ol{padding-left:34px;margin-top:12px}.slide li{margin-bottom:23px}.slide-main{max-height:480px}.slide-main.has-image{display:grid;grid-template-columns:1.1fr 1fr;gap:32px;align-items:start}.slide-main.has-image p,.slide-main.has-image li{font-size:23px;line-height:1.5}.slide-main.has-image li{margin-bottom:22px}.visual img{max-width:100%;max-height:420px;object-fit:contain}.slide .big-question{font-size:35px;font-weight:800;line-height:1.5;margin:16px 0 24px}.slide .platform,.slide .small-note{font-size:21px;color:#566174;margin-top:24px}.slide .callout{font-size:22px;margin-top:30px;color:#334b68}.slide .prompt{font-size:31px;line-height:1.8;max-width:1070px}.slide .slide-foot{position:absolute;bottom:23px;left:62px;right:62px;display:flex;justify-content:space-between;font-size:14px;color:#526077}.slide .module-list p{font-size:31px;margin:25px 0}.slide .module-list b{color:#1554ac}.slide.mission{background:var(--accent)}.slide.title-slide{background:linear-gradient(135deg,#21a4e6,#66d5e4 70%,#ffda4d)}.slide.title-slide h1{font-size:82px;line-height:1.15;color:white;-webkit-text-stroke:2px #171923;paint-order:stroke fill;text-shadow:5px 7px #f98bbd;margin-top:14px;margin-bottom:24px}.slide .hero-sub{font-size:33px;font-weight:800}.slide .hero-meta{font-size:28px;line-height:1.7;margin-top:28px}.slide .hero-author{font-size:28px;font-weight:800;margin-top:22px}.slide .challenge p{margin:0;line-height:1.7}.slide .challenge h3{margin:21px 0 9px}.speaker-notes{display:none}body.show-notes .speaker-notes{display:block;position:absolute;bottom:0;left:0;right:0;background:#12243afa;color:white;padding:20px 30px;font-size:19px;line-height:1.5;z-index:5}.speaker-notes:empty{display:none!important}body.present .slide{display:none;margin:0;box-shadow:none;transform-origin:top left}body.present .slide.active{display:block}body.present{overflow:hidden}.toolbar{opacity:.95}.toolbar select{max-width:230px}
@media print{@page{size:1280px 720px;margin:0}body{background:white}.slide,body.present .slide{display:block!important;transform:none!important;margin:0;box-shadow:none;width:1280px;height:720px;break-after:page;break-inside:avoid}.slide:last-of-type{break-after:auto}.speaker-notes{display:none!important}.toolbar{display:none!important}}
'''
options='<option value="0">课程导入</option>'+''.join(f'<option value="{l["n"]}">{l["n"]:02d} {E(l["title"])}</option>' for l in LESSONS)
toolbar='<div class="toolbar"><select id="jump">'+options+'</select><button id="prev">上一页</button><span id="counter"></span><button id="next">下一页</button><button id="mode">讲演 / 全览</button><button id="notes">教师提示</button><button onclick="window.print()">打印</button></div>'
script='''<script>
const slides=[...document.querySelectorAll('.slide')];let current=0;
function fit(){if(document.body.classList.contains('present'))slides[current].style.transform=`scale(${Math.min(innerWidth/1280,innerHeight/720)})`;}
function show(i){current=Math.max(0,Math.min(slides.length-1,i));slides.forEach((s,j)=>{s.classList.toggle('active',j===current);s.style.transform=''});document.getElementById('counter').textContent=`${current+1} / ${slides.length}`;document.getElementById('jump').value=slides[current].dataset.lesson;fit();if(!document.body.classList.contains('present'))slides[current].scrollIntoView({behavior:'instant'});}
document.getElementById('prev').onclick=()=>show(current-1);document.getElementById('next').onclick=()=>show(current+1);
document.getElementById('jump').onchange=e=>show(slides.findIndex(s=>s.dataset.lesson===e.target.value));
document.getElementById('mode').onclick=()=>{document.body.classList.toggle('present');show(current)};
document.getElementById('notes').onclick=()=>document.body.classList.toggle('show-notes');
document.addEventListener('keydown',e=>{if(e.target.tagName==='SELECT')return;if(['ArrowRight','PageDown',' '].includes(e.key)){e.preventDefault();show(current+1)}if(['ArrowLeft','PageUp'].includes(e.key)){e.preventDefault();show(current-1)}if(e.key==='Home')show(0);if(e.key==='End')show(slides.length-1)});
addEventListener('resize',fit);if(new URLSearchParams(location.search).get('view')!=='all')document.body.classList.add('present');show(0);
window.course={slides:slides.length,show};
</script>'''
(OUT/'16节完整课件.html').write_text(html_document(TITLE+' 16节完整课件',toolbar+''.join(slides),SLIDE_CSS,script),encoding='utf-8')

# Plain editable versions keep the teaching source convenient to revise.
(OUT/'课程内容.json').write_text(json.dumps({'title':TITLE,'lessons':LESSONS,'schedule':WEEKS,'sources':SOURCES},ensure_ascii=False,indent=2),encoding='utf-8')
md=['# '+TITLE+' 16节教学方案','',SUBTITLE,'','2027年季度班；主讲导师 Soar；每节90分钟，共24小时。','']
md += ['## 教学定位','']+RULES+['','## 三平台分工','']
for row in ROBOT_ROWS: md += ['### '+row[0],row[1],row[2],row[3],'']
md += ['## 逐课设计','']
for l in LESSONS:
    md += [f'### {l["n"]:02d} {l["title"]}','',l['question'],'','学习目标：']+['- '+x for x in l['goals']]+['','核心原理：']+['- '+x for x in l['concepts']]+['','实践：']+[f'{i+1}. {x}' for i,x in enumerate(l['steps'])]
    for label,key in [('成果与验收','metric'),('小学基础','primary'),('初中进阶','junior'),('AI提问','prompt'),('退出题','exit_question'),('教师参考回答','answer'),('课前准备','prep'),('备用方案','fallback'),('易混淆观点','misconception')]: md+=['',label+'：'+l[key]]
    md+=['','参考：'+', '.join(l['sources']),'']
md+=['## 资料来源','']
for s in SOURCES: md+=[s['id']+' '+s['title'],s['url'],s['note'],'']
(OUT/'16节教学方案_可编辑.md').write_text('\n'.join(md),encoding='utf-8')
readme='''AI机器人探索营 2027年季度班

主讲导师：Soar
对象：小学四年级起与初中生
安排：16节，每节90分钟，共24小时

打开“16节完整课件.html”即可离线投屏，无需安装软件。
左右方向键翻页，可按课次跳转；“教师提示”显示参考回答和备课信息。
“讲演 / 全览”切换单页播放与连续浏览。PDF版适合直接投屏和分享。

教师教案：课程总览、12周排期、三平台分工、逐课实验、分层任务、备选方案和评价。
学生实验记录册：每课一页，可打印，真实实验结果由学生填写。
可编辑源：教学方案 Markdown、课程内容 JSON、HTML。
AI招生封面：尚未生成，按用户选择留待后续重试；本课程包暂不包含招生海报。封面已确认保留 Soar、2027年季度班、16节和90分钟，不含人物肖像或二维码。

使用范围说明
这是一套教学设计与讲演材料。真实机器人控制接口、环境与已验证策略由教师课前配置，材料不包含已经三平台实机验收的统一控制程序。
MOZI 官方训练仓库：https://github.com/ZhibanpandaRobot/mozi_rl
mozi_rl 负责离线仿真、动作重定向与强化/模仿学习；实机执行和网页调试属于配套 mozi_runtime。
MOZI 产品说明中的视觉音频为预留扩展方向，因此课程使用小小白或电脑摄像头完成相关实验。
Fanduck为Microduck非官方复刻；只读镜像工作台不等于控制SDK。
训练课支持预置策略比较与训练过程观察，不承诺一节课内从零完成稳定步态训练。
季度排期采用12周，其中第3、6、9、12周各两次课。若固定每周一次，则需要16周。

资料核对：2026年11月30日。来源见教师教案末页及教学方案。
'''
(OUT/'开始阅读.txt').write_text(readme,encoding='utf-8-sig')
print(json.dumps({'teacher_pages_designed':len(pages),'worksheet_pages':len(worksheets),'slides':len(slides),'output':str(OUT)},ensure_ascii=False))
