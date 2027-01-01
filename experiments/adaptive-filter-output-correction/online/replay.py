"""Replay successful locked runs only. All source hashes are checked, including failure archives."""
from study import *
from audit_locks import verify

def main():
    if '--headline' in sys.argv:
        if sorted(sys.argv[1:]) != ['--headline', '--primary']:
            raise SystemExit('Use --headline only with --primary')
        from portable import primary
        return primary(headline=True)
    if '--portable' in sys.argv:
        if sorted(sys.argv[1:]) != ['--portable', '--primary']:
            raise SystemExit('Use --portable only with --primary')
        from portable import primary
        return primary()
    verify()
    if not __debug__:raise RuntimeError('assertions must be enabled')
    todo=[]
    for line in upstream.EVENTS.read_text('utf8').splitlines():
        t=json.loads(line)
        if t['status']=='completed':todo.append(t['trial_id'])
    failures=[];done=0
    for name in todo:
        if '--synthetic' in sys.argv and name=='voice':continue
        if '--primary' in sys.argv and name not in ('algebra','dynamic','prefix-final'):continue
        start=time.perf_counter()
        code=subprocess.run([sys.executable,'-B','-X','utf8','study.py',name,'--verify'],cwd=HERE,
            stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf8',errors='replace')
        if code.returncode:
            print(code.stdout[-1900:],flush=True);failures.append(name)
        else:
            print('identical',name,round(time.perf_counter()-start,2),'s',flush=True);done+=1
    print('Validated',done,'successful records. Mismatches',failures,flush=True)
    if failures:raise SystemExit(1)
    if all(k not in sys.argv for k in ('--synthetic','--primary')):
        subprocess.run([sys.executable,'-B','-X','utf8','audit_voice.py'],cwd=HERE,check=True)
    subprocess.run([sys.executable,'-B','-X','utf8','test_lattice.py'],cwd=HERE,check=True)
if __name__=='__main__':main()
