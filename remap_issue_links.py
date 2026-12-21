from pathlib import Path
mapping={1:1,3:2,4:3,6:4,7:5,8:6,9:7,10:8,11:9,12:10,13:11,14:12,15:13,16:14,17:15,18:16}
root=Path('.')
for p in root.rglob('*'):
    if not p.is_file() or '.git' in p.parts or 'output' in p.parts: continue
    if p.suffix.lower() not in {'.html','.json','.xml','.py','.md','.js','.css'}: continue
    s=p.read_text(encoding='utf-8',errors='ignore')
    old=s
    for a,b in mapping.items():
        s=s.replace(f'https://github.com/gitiu/gitiu.github.io/issues/{a}',f'https://github.com/gitiu/gitiu-journal/issues/{b}')
    if s!=old: p.write_text(s,encoding='utf-8')
