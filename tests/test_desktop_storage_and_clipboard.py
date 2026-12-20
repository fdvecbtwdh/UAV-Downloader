import errno

import pytest

from uav_downloader.apps.browse import DownloadManager
from uav_downloader.apps.downloads import classify_download_problem
from uav_downloader.core.storage import StorageWriteError
from uav_downloader.i18n.locales import STRINGS


@pytest.mark.parametrize("number,expected", [(errno.ENOSPC, "disk_full"), (errno.EACCES, "permission"),
    (errno.ENOENT, "storage_path"), (errno.ENOTDIR, "storage_path"), (errno.EIO, "storage_io")])
def test_disk_diagnostic_wins_over_misleading_path_and_restores_from_csv(tmp_path, number, expected):
    error = StorageWriteError("unsupported-network-403", OSError(number, "offline fixture"))
    for value in (error, str(error)):
        p = classify_download_problem(value, "未完成")
        assert p.code == expected and not p.retryable
    m = DownloadManager()
    item = m.add_item("https://jable.tv/videos/test-123/", "fixture", "未完成", str(tmp_path))
    item.error, item.error_code = str(error), "parse_or_unknown"
    file = str(tmp_path / "jobs.csv")
    m.save_csv(file)
    restored = DownloadManager()
    restored.load_csv(file)
    assert restored.get_items()[0].error_code == expected
    assert len({STRINGS[l]["problem_" + expected] for l in ("en","zh","zh-Hans","ja","th")}) >= 4
