#!/usr/bin/env python3
"""导出本机 MySQL 数据库为 SQL 文件，供服务器导入。

在本机 backend 目录下执行（用 .venv 的 python）：
    ./.venv/Scripts/python.exe deploy/export_db.py

产物：deploy/db_dump.sql（含建表语句 + 数据）
"""
import sys
from datetime import date, datetime
from pathlib import Path

import pymysql

BASE_DIR = Path(__file__).resolve().parent.parent
OUT_FILE = Path(__file__).resolve().parent / "db_dump.sql"

# 默认本机数据库配置（与 .env 保持一致）
DB_CONFIG = {
    "host": "127.0.0.1",
    "port": 3306,
    "user": "root",
    "password": "123456",
    "database": "lab_agent",
    "charset": "utf8mb4",
}


def sql_value(v) -> str:
    """把 Python 值转成 SQL 字面量。"""
    if v is None:
        return "NULL"
    if isinstance(v, bool):
        return "1" if v else "0"
    if isinstance(v, (int, float)):
        return str(v)
    if isinstance(v, datetime):
        return "'" + v.strftime("%Y-%m-%d %H:%M:%S") + "'"
    if isinstance(v, date):
        return "'" + v.isoformat() + "'"
    if isinstance(v, bytes):
        return "_binary '" + v.decode("utf-8", "replace").replace("\\", "\\\\").replace("'", "\\'") + "'"
    s = str(v)
    s = s.replace("\\", "\\\\").replace("'", "\\'")
    return "'" + s + "'"


def main() -> int:
    print(f"连接数据库 {DB_CONFIG['host']}:{DB_CONFIG['port']}/{DB_CONFIG['database']} ...")
    conn = pymysql.connect(**DB_CONFIG)
    cur = conn.cursor()

    cur.execute("SHOW TABLES")
    tables = [r[0] for r in cur.fetchall()]
    if not tables:
        print("[错误] 数据库中没有表")
        return 1
    print(f"发现 {len(tables)} 张表：{', '.join(tables)}")

    parts = [
        "-- 由 deploy/export_db.py 自动生成",
        f"-- 来源：{DB_CONFIG['host']}/{DB_CONFIG['database']}",
        "",
        "SET FOREIGN_KEY_CHECKS = 0;",
        "SET NAMES utf8mb4;",
        "",
    ]

    for t in tables:
        # 建表语句
        cur.execute(f"SHOW CREATE TABLE `{t}`")
        create_sql = cur.fetchone()[1]
        parts.append(f"DROP TABLE IF EXISTS `{t}`;")
        parts.append(create_sql + ";")
        parts.append("")

        # 数据
        cur.execute(f"SELECT * FROM `{t}`")
        rows = cur.fetchall()
        if not rows:
            parts.append(f"-- 表 {t} 无数据")
            parts.append("")
            continue

        cols = [d[0] for d in cur.description]
        col_list = ", ".join(f"`{c}`" for c in cols)
        for row in rows:
            vals = ", ".join(sql_value(v) for v in row)
            parts.append(f"INSERT INTO `{t}` ({col_list}) VALUES ({vals});")
        parts.append(f"-- 表 {t} 导出 {len(rows)} 行")
        parts.append("")

    parts.append("SET FOREIGN_KEY_CHECKS = 1;")
    OUT_FILE.write_text("\n".join(parts), encoding="utf-8")

    cur.close()
    conn.close()
    print(f"\n[完成] 已导出到 {OUT_FILE}")
    print(f"文件大小：{OUT_FILE.stat().st_size / 1024:.1f} KB")
    print("把这个文件上传到服务器 backend/deploy/db_dump.sql 即可导入")
    return 0


if __name__ == "__main__":
    sys.exit(main())
