from __future__ import annotations

import json
import os
import time
import threading
from dataclasses import dataclass, field, asdict
from datetime import datetime
from pathlib import Path
from typing import Optional

from colab.drive_service import DriveService
from colab.exceptions import ColabManagerError

SCHEDULE_FILE = Path.home() / ".colab-manager" / "schedules.json"


@dataclass
class ScheduleConfig:
    folder_id: str
    backup_name: str
    interval: str
    job_id: str = ""
    enabled: bool = True
    created_at: str = ""

    def __post_init__(self) -> None:
        if not self.job_id:
            self.job_id = f"backup_{self.folder_id}_{datetime.now().timestamp():.0f}"
        if not self.created_at:
            self.created_at = datetime.now().isoformat()


def _load_schedules() -> list[dict]:
    if not SCHEDULE_FILE.exists():
        return []
    with open(SCHEDULE_FILE) as f:
        return json.load(f)


def _save_schedules(schedules: list[dict]) -> None:
    SCHEDULE_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(SCHEDULE_FILE, "w") as f:
        json.dump(schedules, f, indent=2, ensure_ascii=False)


def _interval_seconds(interval: str) -> int:
    mapping = {
        "hourly": 3600,
        "daily": 86400,
        "weekly": 604800,
        "monthly": 2592000,
    }
    sec = mapping.get(interval)
    if sec is None:
        raise ColabManagerError(f"無効な間隔です: {interval} (hourly/daily/weekly/monthly)")
    return sec


class BackupScheduler:
    def __init__(self, drive_service: DriveService) -> None:
        self.drive_service = drive_service
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()

    def schedule_backup(
        self,
        folder_id: str,
        backup_name: str,
        interval: str,
    ) -> ScheduleConfig:
        config = ScheduleConfig(
            folder_id=folder_id,
            backup_name=backup_name,
            interval=interval,
        )

        schedules = _load_schedules()
        schedules.append(asdict(config))
        _save_schedules(schedules)

        print(f"定期バックアップを登録しました: {backup_name} ({interval})")
        return config

    def run_scheduled(self, config: ScheduleConfig) -> None:
        sec = _interval_seconds(config.interval)
        while not self._stop_event.is_set():
            try:
                print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] 定期バックアップ開始: {config.backup_name}")
                self.drive_service.backup_folder(config.folder_id, config.backup_name)
                print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] 定期バックアップ完了: {config.backup_name}")
            except Exception as e:
                print(f"定期バックアップエラー: {e}")
            self._stop_event.wait(sec)

    def run_all_scheduled(self) -> None:
        schedules = _load_schedules()
        if not schedules:
            print("登録された定期バックアップはありません")
            return

        def _run_all():
            threads = []
            for sched in schedules:
                if sched.get("enabled", True):
                    config = ScheduleConfig(**sched)
                    t = threading.Thread(
                        target=self.run_scheduled,
                        args=(config,),
                        daemon=True,
                    )
                    t.start()
                    threads.append(t)
            for t in threads:
                t.join()

        self._thread = threading.Thread(target=_run_all, daemon=True)
        self._thread.start()
        print(f"{len(schedules)} 件の定期バックアップを開始しました")

    def stop(self) -> None:
        self._stop_event.set()
        print("定期バックアップを停止しました")

    @staticmethod
    def list_schedules() -> list[ScheduleConfig]:
        schedules = _load_schedules()
        return [ScheduleConfig(**s) for s in schedules]

    @staticmethod
    def cancel_schedule(job_id: str) -> bool:
        schedules = _load_schedules()
        new_schedules = [s for s in schedules if s.get("job_id") != job_id]
        if len(new_schedules) == len(schedules):
            return False
        _save_schedules(new_schedules)
        return True
