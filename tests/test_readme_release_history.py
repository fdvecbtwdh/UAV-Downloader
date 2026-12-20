"""The Windows release build runs these offline checks before packaging.

The fork replaced the inherited upstream README translations with its own
translations, so the old upstream release-history check no longer applies.
These tests keep the four fork README files complete and in sync instead.
"""
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
FILES = ("README.md", "README.zh-TW.md", "README.en.md", "README.ja.md")
SECTIONS = {
    'README.md': ('## 简介', '## 本分支的改动', '## 运行', '## 测试',
                  '## Stars 与项目活动', '## 许可证与说明'),
    'README.zh-TW.md': ('## 簡介', '## 本分支的改動', '## 執行', '## 測試',
                        '## Stars 與專案活動', '## 授權與說明'),
    'README.en.md': ('## About', '## What this fork changes', '## Run',
                     '## Tests', '## Stars and activity', '## License'),
    'README.ja.md': ('## 概要', '## このフォークの変更点', '## 実行',
                     '## テスト', '## Stars とアクティビティ', '## ライセンス'),
}
BADGES = ('github/v/release/fdvecbtwdh/UAV-Downloader',
          'github/downloads/fdvecbtwdh/UAV-Downloader/total',
          'github/stars/fdvecbtwdh/UAV-Downloader',
          'github/license/fdvecbtwdh/UAV-Downloader')
DOWNLOADS = ('releases/latest/download/UAV_Browser.exe',
             'releases/latest/download/UAV_Watcher.exe',
             'releases/latest/download/UAV_Watcher_portable.zip')


def read(filename):
    return (ROOT / filename).read_text(encoding='utf-8')


@pytest.mark.parametrize("filename", FILES)
def test_fork_readme_has_badges_downloads_and_sections(filename):
    text = read(filename)
    assert '\ufffd' not in text
    assert 'fdvecbtwdh/UAV-Downloader' in text
    assert 'https://github.com/Alos21750/UAV-Downloader' in text
    assert 'star-history.svg' in text
    for badge in BADGES:
        assert badge in text, (filename, badge)
    for download in DOWNLOADS:
        assert download in text, (filename, download)
    sections = SECTIONS.get(filename, SECTIONS['README.md'])
    for heading in sections:
        assert heading in text, (filename, heading)


def test_traditional_chinese_file_replaces_zh_cn():
    # The homepage is Simplified Chinese, so the second Chinese readme is
    # Traditional Chinese (README.zh-TW.md) instead of README.zh-CN.md.
    assert not (ROOT / 'README.zh-CN.md').exists()
    traditional = read('README.zh-TW.md')
    assert '## 簡介' in traditional and '## 授權與說明' in traditional
    assert traditional != read('README.md')
