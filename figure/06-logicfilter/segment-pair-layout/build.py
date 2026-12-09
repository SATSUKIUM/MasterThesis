"""Render only this figure with the vendored Lua-TikZ3dtools version."""
from pathlib import Path
import os, subprocess, tempfile, shutil
root = Path(__file__).resolve().parent
with tempfile.TemporaryDirectory(prefix='thesis-lua3d-') as work:
    env = os.environ.copy()
    for key in ('TEXINPUTS', 'LUAINPUTS'):
        env[key] = str(root/'vendor') + '//' + os.pathsep + env.get(key, '')
    env['TEXMFVAR'] = work + '/texmf-var'
    result = subprocess.run(['lualatex','-interaction=nonstopmode','-halt-on-error',
        '-output-directory='+work, 'render.tex'], cwd=root, env=env,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    (root/'build-last.log').write_text(result.stdout)
    if result.returncode:
        print(result.stdout[-6000:])
        raise SystemExit(result.returncode)
    shutil.copyfile(Path(work)/'render.pdf', root/'detector-layout.pdf')
    print('Generated', root/'detector-layout.pdf')
