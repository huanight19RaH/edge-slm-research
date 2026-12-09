from pathlib import Path
from benchmarks.run_npu_token_benchmark import scan_drm_devices


def test_process_exit_fd_permission_race_does_not_abort_monitor(monkeypatch):
    def exiting(_):
        raise PermissionError('process fd directory became unreadable during exit')
    monkeypatch.setattr(Path,'iterdir',exiting)
    assert scan_drm_devices(123)==set()
