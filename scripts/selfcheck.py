#!/usr/bin/env python3
"""Offline smoke checks; does not create a user exercise or require third-party packages."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / '.agents/skills/vocab-selftest/scripts/build.py'
spec = importlib.util.spec_from_file_location('vocab_build', SCRIPT)
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)


def main():
    data = {'language':'mixed','entries':[
        {'foreign':'うちに','chinese':'趁着……','language':'ja'},
        {'foreign':'apple','chinese':'苹果','language':'en'},
        {'foreign':'apple','chinese':'苹果','language':'en'}]}
    config = builder.normalize(data,'chinese')
    assert len(config['entries']) == 3
    assert len({row['id'] for row in config['entries']}) == 3
    assert config['dataset'] == builder.normalize(data,'foreign')['dataset']
    with tempfile.TemporaryDirectory() as directory:
        source = Path(directory)/'test.json'
        source.write_text(json.dumps(data,ensure_ascii=False),encoding='utf-8')
        output = Path(directory)/'test.html'
        missing = subprocess.run([sys.executable,str(SCRIPT),str(source),'--output',str(output)],capture_output=True)
        assert missing.returncode != 0 and not output.exists()
        for hide in ('chinese','foreign'):
            for standalone in (False,True):
                args = [sys.executable,str(SCRIPT),str(source),'--hide',hide,'--output',str(output)]
                if standalone: args.append('--standalone')
                result = subprocess.run(args,capture_output=True)
                assert result.returncode == 0, result.stderr
                content = output.read_text(encoding='utf-8')
                assert f'"hide": "{hide}"' in content
                assert '__VOCAB_' not in content
                assert ('<!doctype html>' in content) == standalone
    hostile = {'entries':[{'foreign':'</script><img src=x>','chinese':'测试'}]}
    assert '</script><img src=x>' not in builder.build(hostile,'foreign')
    for bad in ({'entries':[]},{'entries':[{'foreign':'x'}]}):
        try: builder.normalize(bad,'chinese')
        except ValueError: pass
        else: raise AssertionError('Invalid input was accepted')
    print('PASS: Python 3, required hide choice, 2 hide modes, mixed languages, duplicates, safe HTML, inline and standalone generation.')


if __name__ == '__main__': main()
