"""Export the current SQLAlchemy model metadata as SQLite CREATE TABLE SQL."""
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from sqlalchemy import create_engine
from sqlalchemy.schema import CreateTable, CreateIndex
from lu_hrms.database import Base

engine = create_engine("sqlite://")
Base.metadata.create_all(engine)
lines = [
    "-- LU-HRMS database schema generated from the implemented SQLAlchemy models.",
    "-- Demo data is not included. Foreign-key enforcement is enabled by the application.",
    "PRAGMA foreign_keys = ON;",
    "",
]
for table in Base.metadata.sorted_tables:
    lines.append(str(CreateTable(table).compile(engine)).strip() + ";")
    for index in table.indexes:
        lines.append(str(CreateIndex(index).compile(engine)).strip() + ";")
    lines.append("")
(ROOT / "database_schema.sql").write_text("\n".join(lines), encoding="utf-8")
print(ROOT / "database_schema.sql")
