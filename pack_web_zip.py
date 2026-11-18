#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 dist/ 静态 Web 产物压成可分发 zip，并校验版本号一致性。

与小工具包（pack_zip.py）的区别：
  - Web 版保留 assets-check.html / tilt-web.js（它们本就是 Pages/手机浏览器排障用），不排除；
  - 只校验「唯一 index.html 入口」+「version.js 的版本号与预期一致」+ 无重复条目。

用法：python pack_web_zip.py <输出文件名.zip> [期望版本号，默认从 js/version.js 读]
"""
import os
import re
import sys
import zipfile

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, 'dist')


def read_version():
    p = os.path.join(ROOT, 'js', 'version.js')
    s = open(p, encoding='utf-8').read()
    ver = re.search(r"ver:\s*'([^']+)'", s)
    build = re.search(r"build:\s*'([^']+)'", s)
    return (ver.group(1) if ver else None, build.group(1) if build else None)


def main():
    if len(sys.argv) < 2:
        raise SystemExit('usage: python pack_web_zip.py <name.zip> [expected_ver]')
    name = sys.argv[1]
    if not name.lower().endswith('.zip'):
        name += '.zip'
    out = os.path.join(ROOT, name)
    src_ver, src_build = read_version()
    expect = sys.argv[2] if len(sys.argv) > 2 else src_ver

    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for dp, _, fs in os.walk(SRC):
            for f in sorted(fs):
                fp = os.path.join(dp, f)
                arc = os.path.relpath(fp, SRC).replace('\\', '/')
                z.write(fp, arc)

    with zipfile.ZipFile(out) as z:
        names = z.namelist()
        htmls = [n for n in names if n.lower().endswith(('.html', '.htm'))]
        dup = len(names) - len(set(names))
        # 校验包内 version.js 与源码 version.js 一致
        vz = z.read('js/version.js').decode('utf-8')
        zver = re.search(r"ver:\s*'([^']+)'", vz)
        zbuild = re.search(r"build:\s*'([^']+)'", vz)
        zver = zver.group(1) if zver else None
        zbuild = zbuild.group(1) if zbuild else None

    print('zip       :', out)
    print('files     :', len(names))
    print('html      :', htmls)
    print('duplicate :', dup)
    print('version   :', zver, '/', zbuild)
    # Web 版与小工具不同：assets-check.html 是手机浏览器排障自检页，须保留。
    # 只要求 index.html 为主入口，且不存在未知的额外 HTML。
    assert 'index.html' in htmls, '缺少 index.html 入口'
    assert set(htmls) <= {'index.html', 'assets-check.html'}, '存在未知 HTML: %r' % htmls
    assert dup == 0, '存在重复条目'
    assert zver == expect, '包内版本 %s != 期望 %s' % (zver, expect)
    assert zver == src_ver and zbuild == src_build, '包内版本与源码 version.js 不一致'
    print('SELF-CHECK PASS (版本号一致: %s)' % zver)
    return 0


if __name__ == '__main__':
    sys.exit(main())
