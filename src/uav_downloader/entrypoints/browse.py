# author: ALOS (Alos21750)
#!/usr/bin/env python
# coding: utf-8

import multiprocessing
import sys

if __name__ == '__main__':
    # PyInstaller replaces this with an early child-process dispatcher.  It
    # must run before SSL, crash logging, or crawler imports so the local
    # translation worker never starts a second GUI.
    multiprocessing.freeze_support()

from uav_downloader.core.bootstrap import (
    install_runtime_guards,
    run_translation_diagnostic_if_requested,
)

install_runtime_guards()

if __name__ == '__main__':
    run_translation_diagnostic_if_requested()

from uav_downloader.cli.args import av_recommand, get_parser
from uav_downloader import sites as M3U8Sites


def _run_web(url_arg: str, output: str, mode: str | None) -> int:
    """HTML frontend in a pywebview window (or the system browser)."""
    from uav_downloader.web import desktop
    return int(desktop.run(url_arg, output, mode=mode or 'auto') or 0)


def main():
    url_arg = ""
    parser = get_parser()
    args = parser.parse_args()

    if len(args.url) != 0:
        url_arg = args.url
    elif args.random:
        url_arg = av_recommand() or ""   # None (site changed/blocked) -> empty, not a crash

    if args.nogui:
        result = M3U8Sites.consoles_main(
            url_arg, args.output, args.max_workers_per_video)
        return 0 if result is None else int(result)

    mode = getattr(args, 'mode', None)
    try:
        return _run_web(url_arg, args.output, mode)
    except Exception as exc:
        print(f'Web UI unavailable: {exc}', file=sys.stderr, flush=True)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
