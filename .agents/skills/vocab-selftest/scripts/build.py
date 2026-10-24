#!/usr/bin/env python3
"""Build an inline or standalone vocabulary self-test; Python standard library only."""
import argparse
import hashlib
import html
import json
from pathlib import Path


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True).encode('utf-8')).hexdigest()[:24]


def normalize(source, hide):
    if not isinstance(source, dict):
        raise ValueError('词表必须是 JSON 对象')
    language = source.get('language', 'mixed')
    if language not in ('ja', 'en', 'mixed'):
        raise ValueError('language 必须为 ja、en 或 mixed')
    title = source.get('title', '词表自测')
    if not isinstance(title, str) or not title.strip():
        raise ValueError('title 必须是非空文字')
    raw = source.get('entries')
    if not isinstance(raw, list) or not raw:
        raise ValueError('entries 必须是非空列表')
    entries, seen, occurrences = [], set(), {}
    for index, row in enumerate(raw, 1):
        if not isinstance(row, dict):
            raise ValueError(f'第{index}条必须是对象')
        pair = {}
        for key in ('foreign', 'chinese'):
            value = row.get(key)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f'第{index}条的 {key} 必须是非空文字')
            pair[key] = value.strip()
        lang = row.get('language', language)
        if lang not in ('ja', 'en', 'mixed'):
            raise ValueError(f'第{index}条 language 无效')
        base = digest(pair)
        occurrences[base] = occurrences.get(base, 0) + 1
        entry_id = row.get('id', f'{base}-{occurrences[base]}')
        if not isinstance(entry_id, str) or not entry_id.strip() or entry_id in seen:
            raise ValueError(f'第{index}条 id 必须是唯一非空文字')
        seen.add(entry_id)
        entries.append(dict(pair, id=entry_id, language=lang))
    dataset = digest({'language': language, 'entries': entries})
    return dict(title=title.strip(), language=language, entries=entries, hide=hide, dataset=dataset)


def build(source, hide, standalone=False):
    config = normalize(source, hide)
    # Prevent user-supplied text from ending the data script or inserting markup.
    encoded = json.dumps(config, ensure_ascii=False).replace('&', '\\u0026').replace('<', '\\u003c').replace('>', '\\u003e')
    root_id = 'vocab-' + config['dataset'] + '-' + hide
    template = (Path(__file__).resolve().parent.parent / 'assets' / 'practice.html').read_text(encoding='utf-8')
    result = template.replace('__VOCAB_ROOT__', root_id).replace('__VOCAB_CONFIG__', encoded)
    if standalone:
        title = html.escape(config['title'])
        result = ('<!doctype html>\n<html lang="zh-CN"><head><meta charset="utf-8">'
                  '<meta name="viewport" content="width=device-width, initial-scale=1">'
                  f'<title>{title}</title><style>html{{color-scheme:light dark}}'
                  'body{margin:0;padding:16px;background:Canvas;color:CanvasText;'
                  'font-family:system-ui,sans-serif}main{max-width:760px;margin:auto}</style>'
                  '</head><body><main>' + result + '</main></body></html>\n')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    parser.add_argument('--hide', required=True, choices=['chinese', 'foreign'])
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--standalone', action='store_true')
    args = parser.parse_args()
    try:
        source = json.loads(args.input.read_text(encoding='utf-8-sig'))
        result = build(source, args.hide, args.standalone)
        if args.input.resolve() == args.output.resolve():
            raise ValueError('输出不能覆盖输入词表')
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(result, encoding='utf-8')
    except (ValueError, OSError) as exc:
        parser.exit(2, f'无法生成自测表：{exc}\n')
    print(args.output.resolve())


if __name__ == '__main__':
    main()
