from pathlib import Path
import tempfile, subprocess as sp,sys,time
with tempfile.TemporaryDirectory(prefix='GPU test ',dir=sys.argv[1]) as tmp:
    t=Path(tmp); root=t/'GpuLock'
    install=[sys.executable,'install.py','--test-root',tmp]
    assert sp.call(install)==0,'isolated installation failed'
    assert len(list((t/'GPU管理').glob('*.bat')))==6
    for agent in ('hermes','codex'):
        text=(t/agent/'gpu-lock/SKILL.md').read_text('utf8')
        assert root.as_posix() in text and '@ROOT@' not in text
    py=root/'venv/Scripts/python.exe'; base=[py,root/'gpu_lock.py']
    run=base+['run','--no-wait','--',sys.executable,'-c']
    with sp.Popen(run+['import time;time.sleep(8)']) as proc:
        time.sleep(.7);assert proc.poll() is None and sp.call(run+['exit(7)'])==75
        sp.run([py,root/'control.py','stop'],input='YES\n',text=True,check=True)
        assert proc.wait(4)==130
    assert sp.call(run+['exit(7)'])==75
    sp.check_call([py,root/'control.py','resume']);assert sp.call(run+['exit(7)'])==7
    assert sp.call(install)!=0
    print('PASS')
