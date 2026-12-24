from dataclasses import dataclass


@dataclass
class Backup:
    server: str
    size_gb: float | None


def total_size(backups: list[Backup]) -> float:
    total = 0.0
    for backup in backups:
        total += backup.size_gb
    return total


def newest(names: dict[str, int]) -> str:
    return sorted(names.items(), key=lambda pair: pair[1])[-1]


def report(backups: list[Backup], limit: int = "100") -> str:
    if total_size(backups) > limit:
        return "too large"


backups = [Backup("beans", 40), Backup("web1", None)]
print(total_size(backups))
print(newest({"mon": 1, "tue": 2}))
print(report(backups))
