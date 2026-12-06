"""从世界银行 API 下载指标和国家元数据。

已存在的原始文件默认不覆盖。需要重下时使用新文件名，原文件保留。
"""

from __future__ import annotations

import json
import platform
import time
from datetime import datetime, timezone

import pandas as pd
import requests

from .config import (
    API_LANG,
    API_ROOT,
    INDICATORS,
    RAW_DIR,
    YEAR_END,
    YEAR_START,
    ensure_dirs,
)

TIMEOUT = 60
PER_PAGE = 1000


def _get_json(url: str, params: dict) -> list:
    headers = {"User-Agent": "population-economy-course-project/1.0"}
    last_error: Exception | None = None
    for _ in range(3):
        try:
            response = requests.get(url, params=params, headers=headers, timeout=TIMEOUT)
            response.raise_for_status()
            payload = response.json()
            if isinstance(payload, list) and payload and isinstance(payload[0], dict) and payload[0].get("message"):
                message = payload[0]["message"]
                text = message[0]["value"] if isinstance(message, list) else str(message)
                raise RuntimeError(text)
            return payload
        except (requests.RequestException, ValueError, RuntimeError) as exc:
            last_error = exc
    raise RuntimeError(f"请求失败: {url}") from last_error


def _pages(url: str, params: dict) -> list[dict]:
    page = 1
    rows: list[dict] = []
    while True:
        payload = _get_json(url, {**params, "page": page})
        if not isinstance(payload, list) or len(payload) < 2:
            raise RuntimeError(f"世界银行返回了无法解析的内容: {url}")
        header, body = payload[0], payload[1]
        if body:
            rows.extend(body)
        total_pages = int(header.get("pages") or 1)
        if page >= total_pages:
            break
        page += 1
        time.sleep(0.1)
    return rows


def _indicator_frame(code: str, column: str, lang: str) -> pd.DataFrame:
    url = f"{API_ROOT}/{lang}/country/all/indicator/{code}"
    params = {"format": "json", "date": f"{YEAR_START}:{YEAR_END}", "per_page": PER_PAGE}
    rows = _pages(url, params)
    records = []
    for item in rows:
        country = item.get("country") or {}
        value = item.get("value")
        records.append(
            {
                "country_name_api": country.get("value"),
                "country_iso2": country.get("id"),
                "country_code": (item.get("countryiso3code") or "").strip().upper(),
                "year": int(item["date"]),
                "indicator_code": code,
                "indicator_name": (item.get("indicator") or {}).get("value"),
                column: value,
            }
        )
    return pd.DataFrame(records)


def _metadata_frame(lang: str) -> pd.DataFrame:
    url = f"{API_ROOT}/{lang}/country"
    params = {"format": "json", "per_page": PER_PAGE}
    rows = _pages(url, params)
    records = []
    for item in rows:
        region = item.get("region") or {}
        income = item.get("incomeLevel") or {}
        records.append(
            {
                "country_iso2": item.get("iso2Code") or item.get("id"),
                "country_name_meta": item.get("name"),
                "region_id": (region.get("id") or "").strip(),
                "wb_region_api": region.get("value"),
                "income_id": (income.get("id") or "").strip(),
                "income_group_api": income.get("value"),
                "capital_city": item.get("capitalCity"),
                "longitude": pd.to_numeric(item.get("longitude"), errors="coerce"),
                "latitude": pd.to_numeric(item.get("latitude"), errors="coerce"),
            }
        )
    return pd.DataFrame(records)


def _write_new(path, frame: pd.DataFrame) -> None:
    """不覆盖已有原始文件。"""
    if not path.exists():
        frame.to_csv(path, index=False, encoding="utf-8-sig")
        print(f"已保存原始数据 {path.name}（{len(frame)} 行）")
        return
    stamp = datetime.now().strftime("%Y%m%d%H%M%S")
    stamped = path.with_name(f"{path.stem}_{stamp}{path.suffix}")
    frame.to_csv(stamped, index=False, encoding="utf-8-sig")
    print(f"{path.name} 已存在，未覆盖。新下载写到 {stamped.name}")


def download_all(refresh: bool = False) -> dict:
    """下载 6 个指标和国家元数据。refresh=False 且文件已在时直接跳过。"""
    ensure_dirs()
    lang = API_LANG
    downloaded = []
    skipped = []

    meta_path = RAW_DIR / "country_metadata.csv"
    if meta_path.exists() and not refresh:
        skipped.append(meta_path.name)
        print(f"已存在，跳过下载，不覆盖原始数据：{meta_path.name}")
    else:
        try:
            meta = _metadata_frame(lang)
        except RuntimeError:
            print("中文接口不可用，改用英文接口下载国家元数据。")
            lang = "en"
            meta = _metadata_frame(lang)
        if refresh:
            _write_new(meta_path, meta)
        else:
            meta.to_csv(meta_path, index=False, encoding="utf-8-sig")
            print(f"已保存原始数据 {meta_path.name}（{len(meta)} 行）")
        downloaded.append(meta_path.name)

    for code, column in INDICATORS.items():
        path = RAW_DIR / f"{code}.csv"
        if path.exists() and not refresh:
            skipped.append(path.name)
            print(f"已存在，跳过下载，不覆盖原始数据：{path.name}")
            continue
        try:
            frame = _indicator_frame(code, column, lang)
        except RuntimeError:
            if lang != "en":
                print(f"{code} 中文接口失败，改用英文接口。")
                frame = _indicator_frame(code, column, "en")
                lang = "en"
            else:
                raise
        if refresh and path.exists():
            _write_new(path, frame)
        else:
            frame.to_csv(path, index=False, encoding="utf-8-sig")
            print(f"已保存原始数据 {path.name}（{len(frame)} 行）")
        downloaded.append(path.name)

    log_path = RAW_DIR / "download_log.json"
    previous = {}
    if log_path.exists():
        previous = json.loads(log_path.read_text(encoding="utf-8"))
    log = {
        "source": "World Bank Open Data API v2",
        "api_root": API_ROOT,
        "language": lang,
        "date_range": f"{YEAR_START}:{YEAR_END}",
        "indicators": INDICATORS,
        "terms": "世界银行开放数据，引用时遵守其使用条款（通常为 CC BY 4.0）",
        "python": platform.python_version(),
        "last_run_at": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
        "downloaded_this_run": downloaded,
        "skipped_existing": skipped,
        "first_download_at": previous.get("first_download_at")
        or datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
    }
    log_path.write_text(json.dumps(log, ensure_ascii=False, indent=2), encoding="utf-8")
    return log
