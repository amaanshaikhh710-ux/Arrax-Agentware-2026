"""ARRAX Autonomous Domain Service: kill_cleanup_test."""

class KillManager:
    def __init__(self, service_name: str = 'kill_cleanup_test'):
        self.service_name = service_name
        self.records = []

    def register_kill(self, name: str, value: float = 1.0, tags: list = None) -> dict:
        if not name or not str(name).strip():
            raise ValueError('Kill name cannot be empty')
        record = {
            'id': len(self.records) + 1,
            'name': str(name).strip(),
            'value': float(value),
            'tags': tags or [],
            'status': 'ACTIVE'
        }
        self.records.append(record)
        return record

    def find_by_name(self, query: str) -> list:
        q = query.lower().strip()
        return [r for r in self.records if q in r['name'].lower()]

    def compute_aggregate(self) -> dict:
        if not self.records:
            return {'count': 0, 'sum_value': 0.0, 'status': 'EMPTY'}
        total = sum(r['value'] for r in self.records)
        return {'count': len(self.records), 'sum_value': round(total, 2), 'status': 'READY'}
