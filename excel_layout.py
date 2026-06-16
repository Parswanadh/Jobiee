"""Single source of truth for Excel sheet layout — row offsets, column names, sheet names."""

from dataclasses import dataclass, field


@dataclass
class SheetLayout:
    name: str
    header_row: int
    data_start_row: int
    columns: list[str] | None = None  # None = infer from header row


@dataclass
class ExcelLayout:
    all_companies: SheetLayout = field(default_factory=lambda: SheetLayout(
        name="🏢 All Companies",
        header_row=3,
        data_start_row=4,
    ))
    tracker: SheetLayout = field(default_factory=lambda: SheetLayout(
        name="📧 Cold Mail Tracker",
        header_row=2,
        data_start_row=3,
    ))
    by_category: SheetLayout = field(default_factory=lambda: SheetLayout(
        name="📊 By Category",
        header_row=2,
        data_start_row=3,
    ))


LAYOUT = ExcelLayout()
