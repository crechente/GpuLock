import gpu_lock as g
import sys
mode=sys.argv[1]
if mode=='history':
    if g.log.exists():print('\n'.join(g.log.read_text('utf8').splitlines()[-50:]))
    else:print('履歴なし')
elif mode in ('pause','resume'):
    with g.mutex('gate',g.e.INFINITE):
        if mode=='pause':g.pause.touch()
        else:g.pause.unlink(missing_ok=True)
        g.record(mode,None)
    g.status()
elif mode in ('stop','unlock'):
    token=g.status()
    if not token:print('実行中の管理対象なし');sys.exit(0)
    print('表示したジョブと子プロセスを終了します。未保存の結果は失われます。')
    print('再開操作まで新規取得を禁止します。' if mode=='stop' else '待機ジョブはすぐに開始できます。')
    if input('実行する場合のみ YES を入力: ').strip()!='YES':sys.exit(0)
    with g.mutex('gate',g.e.INFINITE):
        if g.status()!=token:sys.exit('対象が変わったため中止しました。')
        if mode=='stop':g.pause.touch()
        h=g.j.OpenJobObject(g.j.JOB_OBJECT_TERMINATE,False,g.prefix+token)
        try:g.j.TerminateJobObject(h,130)
        finally:h.Close()
        g.record(mode,token)
    g.time.sleep(.3);g.status()
else:g.status()