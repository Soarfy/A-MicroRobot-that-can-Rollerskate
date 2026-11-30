from pathlib import Path
import json
import sys
from playwright.sync_api import sync_playwright
import fitz
from PIL import Image, ImageDraw

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'交付文件'
QA=ROOT/'build'
QA.mkdir(exist_ok=True)
results=json.loads((QA/'layout_report.json').read_text(encoding='utf-8')) if (QA/'layout_report.json').exists() else {}
with sync_playwright() as p:
    browser=p.chromium.launch(channel='msedge',headless=True)
    page=browser.new_page(viewport={'width':1280,'height':900},device_scale_factor=1)
    page_errors=[]
    page.on('pageerror',lambda error:page_errors.append(str(error)))
    for name in (sys.argv[1:] or ['16节完整课件','教师教案','学生实验记录册']):
        url=(OUT/(name+'.html')).as_uri()
        if name=='16节完整课件': url+='?view=all'
        page.goto(url,wait_until='networkidle')
        page.evaluate('document.fonts.ready')
        if name=='16节完整课件':
            measurements=page.evaluate('''() => [...document.querySelectorAll('.slide')].map((s,i)=>{
              const f=s.querySelector('.slide-foot').getBoundingClientRect();
              const c=s.querySelector('.copy').getBoundingClientRect();
              const a=s.getBoundingClientRect();
              const over=[...s.querySelectorAll('h1,h3,p,li,img')].filter(x=>!x.closest('.speaker-notes')).filter(x=>{const r=x.getBoundingClientRect();return r.right>a.right-25 || r.left<a.left+20 || r.bottom>f.top-6 && !x.closest('.slide-foot')}).map(x=>x.textContent.slice(0,45));
              return {page:i+1,title:s.querySelector('h1').textContent,content_bottom:c.bottom-a.top,footer_top:f.top-a.top,over};
            })''')
            page.pdf(path=str(OUT/(name+'.pdf')),width='1280px',height='720px',print_background=True,prefer_css_page_size=True)
            # Exercise the real offline presentation controls.
            page.goto((OUT/(name+'.html')).as_uri(),wait_until='networkidle')
            assert page.locator('.slide.active').count()==1
            assert page.evaluate('window.course.slides')==104
            page.keyboard.press('ArrowRight')
            assert page.locator('#counter').inner_text()=='2 / 104'
            page.locator('#jump').select_option('16')
            assert page.locator('.slide.active').get_attribute('data-lesson')=='16'
            page.locator('#notes').click()
            assert page.locator('body').evaluate('(e)=>e.classList.contains("show-notes")')
            page.locator('#mode').click()
            assert not page.locator('body').evaluate('(e)=>e.classList.contains("present")')
        else:
            measurements=page.evaluate('''() => [...document.querySelectorAll('.page')].map((s,i)=>({page:i+1,title:s.querySelector('h2').textContent,height:s.getBoundingClientRect().height,scroll_width:s.scrollWidth,width:s.clientWidth}))''')
            page.pdf(path=str(OUT/(name+'.pdf')),format='A4',print_background=True,prefer_css_page_size=True)
        results[name]=measurements
        doc=fitz.open(OUT/(name+'.pdf'))
        print(name,'PDF_PAGES',len(doc),'DESIGNED',len(measurements),flush=True)
        resultdir=QA/name
        resultdir.mkdir(exist_ok=True)
        for i,pg in enumerate(doc):
            scale=1280/pg.rect.width if name=='16节完整课件' else 1.25
            pix=pg.get_pixmap(matrix=fitz.Matrix(scale,scale),alpha=False)
            pix.save(resultdir/f'{i+1:03d}.png')
        thumbsize=(400,225) if name=='16节完整课件' else (297,420)
        perpage=12 if name=='16节完整课件' else 6
        cols=3
        for start in range(0,len(doc),perpage):
            rows=(min(perpage,len(doc)-start)+cols-1)//cols
            sheet=Image.new('RGB',(cols*thumbsize[0],rows*(thumbsize[1]+24)), '#d8dde5')
            draw=ImageDraw.Draw(sheet)
            for j,i in enumerate(range(start,min(start+perpage,len(doc)))):
                image=Image.open(resultdir/f'{i+1:03d}.png')
                image.thumbnail(thumbsize)
                x=(j%cols)*thumbsize[0]; y=(j//cols)*(thumbsize[1]+24)
                sheet.paste(image,(x,y+24));draw.text((x+8,y+5),str(i+1),fill='black')
            sheet.save(resultdir/f'contact_{start+1:03d}.jpg')
        text='\n'.join(pg.get_text() for pg in doc)
        assert '机器人' in text
        results[name+'_pdf']={'pages':len(doc),'bytes':(OUT/(name+'.pdf')).stat().st_size,'text_characters':len(text)}
    browser.close()
results['browser_errors']=page_errors
(QA/'layout_report.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
print('SLIDE_OVERFLOW',[(r['page'],r['over']) for r in results['16节完整课件'] if r['over']])
print('PAPER_OVERFLOW',{k:[(r['page'],r['height']) for r in results[k] if r['height']>1123 or r['scroll_width']>r['width']] for k in ['教师教案','学生实验记录册']})
print('JS_ERRORS',page_errors)
