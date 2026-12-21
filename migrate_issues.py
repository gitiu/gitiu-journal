import json, subprocess, tempfile, os
issues=json.load(open('issues.json',encoding='utf-8-sig'))
existing=json.loads(subprocess.check_output(['gh','issue','list','--repo','gitiu/gitiu-journal','--state','all','--limit','100','--json','number,title'],encoding='utf-8'))
bytitle={x['title']:x['number'] for x in existing}
for issue in reversed(issues):
    if issue['title'] in bytitle:
        newnum=bytitle[issue['title']]; print('exists',issue['number'],'->',newnum); continue
    payload={'title':issue['title'],'body':issue.get('body') or ''}
    if issue.get('labels'): payload['labels']=[x['name'] for x in issue['labels']]
    fd,path=tempfile.mkstemp(suffix='.json'); os.close(fd)
    open(path,'w',encoding='utf-8').write(json.dumps(payload,ensure_ascii=False))
    p=subprocess.run(['gh','api','--method','POST','repos/gitiu/gitiu-journal/issues','--input',path],capture_output=True,encoding='utf-8',errors='replace')
    os.remove(path)
    if p.returncode:
        print('issue failed',issue['number'],p.stderr); continue
    new=json.loads(p.stdout); newnum=new['number']; print(issue['number'],'->',newnum,issue['title'])
    comments=json.loads(subprocess.check_output(['gh','api',f"repos/gitiu/gitiu.github.io/issues/{issue['number']}/comments"],encoding='utf-8'))
    for c in comments:
        subprocess.run(['gh','api','--method','POST',f"repos/gitiu/gitiu-journal/issues/{newnum}/comments",'-f',f"body={c.get('body','')}"],capture_output=True,encoding='utf-8',errors='replace')
