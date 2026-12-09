from pathlib import Path
from benchmarks.run_npu_token_benchmark import scan_drm_devices, npu_driver_nodes


def test_process_exit_fd_permission_race_does_not_abort_monitor(monkeypatch):
    def exiting(_):
        raise PermissionError('process fd directory became unreadable during exit')
    monkeypatch.setattr(Path,'iterdir',exiting)
    assert scan_drm_devices(123)==set()


def test_primary_drm_card_with_rknpu_driver_is_valid_backend_evidence():
    devices=['/dev/dri/card0','/dev/dri/card1']
    drivers={'/dev/dri/card0':'rockchip-drm','/dev/dri/card1':'RKNPU'}
    assert npu_driver_nodes(devices,drivers)==['/dev/dri/card1']
