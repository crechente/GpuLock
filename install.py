import argparse, ctypes, os, shutil, subprocess, sys, venv
from pathlib import Path

src = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument('--test-root', type=Path)
sandbox = parser.parse_args().test_root
if sandbox:
    local = desktop = sandbox.resolve()
    skills = [local/'hermes', local/'codex']
else:
    local = Path(os.environ['LOCALAPPDATA'])
    buf = ctypes.create_unicode_buffer(260)
    if ctypes.windll.shell32.SHGetFolderPathW(None, 16, None, 0, buf) or not buf.value:
        sys.exit('デスクトップを取得できません。')
    desktop = Path(buf.value)
    home = Path.home()
    hermes = Path(os.environ.get('HERMES_HOME') or (local/'hermes' if (local/'hermes').exists() or not (home/'.hermes').exists() else home/'.hermes'))
    skills = [hermes/'skills', home/'.agents/skills']
root = local/'GpuLock'
menu = desktop/'GPU管理'
targets = [root, menu] + [s/'gpu-lock' for s in skills]
for path in targets:
    print(path)
    if path.exists():
        sys.exit('既存のため上書きしません: '+str(path))
created = []
try:
    for path in targets:
        path.mkdir(parents=True)
        created.append(path)
    venv.create(root/'venv', with_pip=True)
    py = root/'venv/Scripts/python.exe'
    def run(*args):
        subprocess.run([py, *args], check=True)
    run('-I','-m','pip','--isolated','install','--ignore-installed','--only-binary=:all:','pywin32==311')
    for name in ('gpu_lock.py','control.py'):
        shutil.copyfile(src/name, root/name)
    run(root/'gpu_lock.py','status')
    run(root/'control.py','status')
    skill = (src/'SKILL.md.in').read_text('utf8').replace('@ROOT@',root.as_posix().replace("'", "'\\''"))
    for folder in targets[2:]:
        (folder/'SKILL.md').write_text(skill, encoding='utf8')
    names = ['使用状況','一時停止','再開','強制アンロック','強制停止して一時停止','使用履歴']
    for i, mode in enumerate('status pause resume unlock stop history'.split()):
        line = f'"{py}" -X utf8 "{root / "control.py"}" {mode}'.replace('%','%%')
        (menu/f'{i+1}_{names[i]}.bat').write_text('@echo off\nchcp 65001 >nul\n'+line+'\npause\n',encoding='utf8')
except BaseException:
    for path in reversed(created):
        shutil.rmtree(path, ignore_errors=True)
    raise
print('GpuLock インストール完了')
