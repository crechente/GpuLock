import argparse,os,sys,time,json,subprocess,hashlib,uuid
from pathlib import Path
from contextlib import contextmanager,ExitStack
import win32event as e, win32job as j, win32process as w, win32api
root=Path(__file__).resolve().parent
prefix='Global\\GpuLock_'+hashlib.sha256(str(root).lower().encode()).hexdigest()[:20]
state=root/'status.json'; pause=root/'paused'; log=root/'history.log'
@contextmanager
def mutex(key,ms):
    h=e.CreateMutex(None,False,prefix+key)
    ok=e.WaitForSingleObject(h,ms) in (0,128)
    try: yield ok
    finally:
        if ok:e.ReleaseMutex(h)
        h.Close()
def record(event,detail):
    with log.open('a',encoding='utf8') as f:print(time.strftime('%Y-%m-%d %H:%M:%S'),event,json.dumps(detail,ensure_ascii=False),file=f)
def status():
    with mutex('gate',e.INFINITE),mutex('gpu',0) as free:
        print('PAUSED' if pause.exists() else 'ENABLED', 'FREE' if free else 'BUSY')
        if free:state.unlink(missing_ok=True)
        elif state.exists():
            data=json.loads(state.read_text('utf8'));print(data['label'], 'PID:',data['pid'], '開始:',data['start'],'経過秒:',int(time.time()-data['ts']))
            return data['token']
@contextmanager
def execute(cmd,label):
    token=uuid.uuid4().hex
    job=j.CreateJobObject(None,prefix+token)
    info=j.QueryInformationJobObject(job,j.JobObjectExtendedLimitInformation)
    info['BasicLimitInformation']['LimitFlags']|=j.JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
    j.SetInformationJobObject(job,j.JobObjectExtendedLimitInformation,info)
    try:
        proc,thread,pid,_=w.CreateProcess(None,subprocess.list2cmdline(cmd),None,None,True,w.CREATE_SUSPENDED,None,None,w.STARTUPINFO())
        try:j.AssignProcessToJobObject(job,proc)
        except BaseException:
            win32api.TerminateProcess(proc,1);raise
        data=dict(token=token,label=label,pid=pid,start=time.strftime('%Y-%m-%d %H:%M:%S'),ts=time.time())
        tmp=state.with_suffix('.tmp');tmp.write_text(json.dumps(data),'utf8');tmp.replace(state)
        record('START',data);w.ResumeThread(thread)
        yield job,proc,token
    finally:job.Close()
def wait(job,proc,token):
        while j.QueryInformationJobObject(job,j.JobObjectBasicAccountingInformation)['ActiveProcesses']:time.sleep(.1)
        rc=w.GetExitCodeProcess(proc);record('END',[token,rc]);return rc
def main():
    a=argparse.ArgumentParser();a.add_argument('action',choices=['run','status']);a.add_argument('--label',default=Path.cwd().name);a.add_argument('--no-wait',action='store_true');a.add_argument('--timeout',type=float)
    args=sys.argv[1:];n=args.index('--') if '--' in args else len(args);opt=a.parse_args(args[:n]);cmd=args[n+1:]
    if opt.action=='status':status();return 0
    if not cmd:a.error('run -- COMMAND')
    start=time.monotonic()
    while True:
        with mutex('gpu',0) as free:
            if free:
                with ExitStack() as stack:
                    with mutex('gate',e.INFINITE):
                        allowed=not pause.exists()
                        if allowed:handles=stack.enter_context(execute(cmd,opt.label))
                    if allowed:return wait(*handles)
        if opt.no_wait or (opt.timeout is not None and time.monotonic()-start>=opt.timeout):return 75
        time.sleep(.25)
if __name__=='__main__':sys.exit(main())