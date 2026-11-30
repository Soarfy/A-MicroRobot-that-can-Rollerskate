from pathlib import Path
import json
import zipfile
import fitz

root = Path(__file__).resolve().parent
out = root / '交付文件'
old = '封面：仅保留 Soar、2027年季度班、16节和90分钟，不含人物肖像或二维码。'
new = 'AI招生封面：尚未生成，按用户选择留待后续重试；本课程包暂不包含招生海报。封面已确认保留 Soar、2027年季度班、16节和90分钟，不含人物肖像或二维码。'
for path in (out / '开始阅读.txt', root / 'build_course.py'):
    data = path.read_text(encoding='utf-8-sig')
    if old not in data and new not in data:
        raise RuntimeError(f'Cannot locate cover status: {path.name}')
    path.write_text(data.replace(old, new), encoding='utf-8')

counts = {}
for name, expected in [('16节完整课件',104), ('教师教案',23), ('学生实验记录册',16)]:
    with fitz.open(out / f'{name}.pdf') as pdf:
        assert len(pdf) == expected, (name, len(pdf), expected)
        assert all(page.get_text().strip() for page in pdf), name
        counts[name] = len(pdf)

target = root / 'AI机器人探索营_16课课程包.zip'
with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED) as z:
    for path in sorted(out.rglob('*')):
        if path.is_file():
            z.write(path, Path('AI机器人探索营_16课课程包') / path.relative_to(out))
with zipfile.ZipFile(target) as z:
    assert z.testzip() is None
    files = len(z.namelist())
print(json.dumps({'pdf_pages':counts,'zip':str(target),'files':files,'bytes':target.stat().st_size,'cover':'deferred_by_user'},ensure_ascii=False))
