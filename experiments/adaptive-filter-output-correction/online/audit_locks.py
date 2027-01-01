"""Check source manifests, including the unexecutable historic trial preserved as text."""
from study import *
def verify():
    lines=upstream.EVENTS.read_text('utf8').splitlines()
    upstream.check_run.check(lines,final=True)
    for line in lines:
        item=json.loads(line)
        if item['status']=='planned':
            m=upstream.manifest(item['trial_id'])
            assert hashlib.sha256(m.read_bytes()).hexdigest() in item['candidate_revision']
            if item['trial_id']!='closed':upstream.freeze.verify(upstream.ECHO,m)
            else:
                # An invalid Python file was kept as text when the loader mistake was found.
                for rec in read(m)['files']:
                    orig=rec['path']
                    target='online/results/closed.source.txt' if orig=='online/closed_dev.py' else orig
                    a=upstream.freeze.record(upstream.ECHO,target)
                    assert dict(a,path=orig)==rec
        for f in item.get('evidence',[]):assert (HERE/f).is_file()
    print('Verified',len(lines)//2,'closed plans, including the archived failed loader.')
if __name__=='__main__':verify()
