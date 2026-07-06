import sqlite3

from ..services.matching import search_candidates


class MatchingAgent:
    def run(self, db: sqlite3.Connection, lost_report_id: str):
        return search_candidates(db, lost_report_id, limit=3)

