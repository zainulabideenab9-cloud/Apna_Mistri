"""Administrator operations for worker verification, reference data and dashboards."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Callable

from app.config import DB_PATH
from app.database.connection import get_connection
from app.protocol.errors import ProtocolError
from app.pricing.train_model import train_price_model


_WORKER_FIELDS = (
    "user_id", "name", "service_category_id", "area_id", "experience",
    "verification_status", "verification_reason", "trust_score", "availability",
)


def _worker_dict(row: Any) -> dict[str, Any]:
    result = {field: row[field] for field in _WORKER_FIELDS}
    cnic = row["cnic"] or ""
    result["cnic_masked"] = ("*" * max(0, len(cnic) - 4)) + cnic[-4:]
    return result


class AdminService:
    """Provide guarded admin actions; sensitive identifiers are masked."""

    def __init__(
        self,
        db_path: str | Path | None = None,
        train_fn: Callable[..., dict[str, Any]] | None = None,
    ) -> None:
        self.db_path = db_path or DB_PATH
        self.train_fn = train_fn or train_price_model

    @staticmethod
    def _require_admin(conn: Any, admin_user_id: int) -> None:
        if isinstance(admin_user_id, bool) or not isinstance(admin_user_id, int) or admin_user_id <= 0:
            raise ProtocolError("FORBIDDEN", "Administrator access is required.", status=403)
        row = conn.execute(
            "SELECT 1 FROM users WHERE user_id=? AND role='administrator' AND is_active=1",
            (admin_user_id,),
        ).fetchone()
        if row is None:
            raise ProtocolError("FORBIDDEN", "Administrator access is required.", status=403)

    @staticmethod
    def _require_positive_id(value: object, field: str) -> int:
        if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
            raise ProtocolError("VALIDATION_ERROR", f"{field} must be a positive integer.")
        return value

    def list_workers(
        self, admin_user_id: int, verification_status: str | None = None, limit: int = 50
    ) -> list[dict[str, Any]]:
        if verification_status is not None and verification_status not in ("Pending", "Approved", "Rejected"):
            raise ProtocolError("VALIDATION_ERROR", "Invalid verification status.")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 100:
            raise ProtocolError("VALIDATION_ERROR", "limit must be between 1 and 100.")
        conn = get_connection(self.db_path)
        try:
            self._require_admin(conn, admin_user_id)
            sql = """SELECT u.user_id, u.name, wp.service_category_id, wp.area_id,
                            wp.experience, wp.verification_status, wp.verification_reason,
                            wp.trust_score, wp.availability, wp.cnic
                     FROM worker_profiles wp JOIN users u ON u.user_id=wp.user_id
                     WHERE u.role='worker'"""
            params: list[Any] = []
            if verification_status is not None:
                sql += " AND wp.verification_status=?"
                params.append(verification_status)
            sql += " ORDER BY u.user_id DESC LIMIT ?"
            params.append(limit)
            return [_worker_dict(row) for row in conn.execute(sql, params).fetchall()]
        finally:
            conn.close()

    def _get_worker(self, conn: Any, worker_user_id: int) -> dict[str, Any]:
        row = conn.execute(
            """SELECT u.user_id, u.name, wp.service_category_id, wp.area_id,
                      wp.experience, wp.verification_status, wp.verification_reason,
                      wp.trust_score, wp.availability, wp.cnic
               FROM worker_profiles wp JOIN users u ON u.user_id=wp.user_id
               WHERE wp.user_id=? AND u.role='worker'""",
            (worker_user_id,),
        ).fetchone()
        if row is None:
            raise ProtocolError("WORKER_NOT_FOUND", "Worker was not found.", status=404)
        return _worker_dict(row)

    def approve_worker(self, admin_user_id: int, worker_user_id: int,
                       reason: str | None = None) -> dict[str, Any]:
        worker_user_id = self._require_positive_id(worker_user_id, "worker_user_id")
        if reason is not None and (not isinstance(reason, str) or len(reason) > 500):
            raise ProtocolError("VALIDATION_ERROR", "reason must be at most 500 characters.")
        conn = get_connection(self.db_path)
        try:
            self._require_admin(conn, admin_user_id)
            self._get_worker(conn, worker_user_id)
            conn.execute(
                """UPDATE worker_profiles SET verification_status='Approved',
                   verification_reason=? WHERE user_id=?""",
                (reason, worker_user_id),
            )
            conn.execute(
                """INSERT INTO event_logs
                   (actor_user_id,event_type,entity_type,entity_id,event_data_json)
                   VALUES (?, 'worker.approved','worker',?, ?)""",
                (admin_user_id, str(worker_user_id),
                 json.dumps({"verification_status": "Approved", "reason": reason})),
            )
            conn.commit()
            return self._get_worker(conn, worker_user_id)
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def reject_worker(self, admin_user_id: int, worker_user_id: int,
                      reason: str) -> dict[str, Any]:
        worker_user_id = self._require_positive_id(worker_user_id, "worker_user_id")
        if not isinstance(reason, str) or not reason.strip() or len(reason) > 500:
            raise ProtocolError("VALIDATION_ERROR", "A rejection reason of at most 500 characters is required.")
        conn = get_connection(self.db_path)
        try:
            self._require_admin(conn, admin_user_id)
            self._get_worker(conn, worker_user_id)
            active = conn.execute(
                """SELECT 1 FROM bookings WHERE worker_user_id=?
                   AND status IN ('Accepted','InProgress') LIMIT 1""",
                (worker_user_id,),
            ).fetchone()
            if active:
                raise ProtocolError("ACTIVE_BOOKING_EXISTS", "Worker has an active booking.", status=409)
            conn.execute(
                """UPDATE worker_profiles SET verification_status='Rejected',
                   verification_reason=?, availability='Busy' WHERE user_id=?""",
                (reason.strip(), worker_user_id),
            )
            conn.execute(
                """INSERT INTO event_logs
                   (actor_user_id,event_type,entity_type,entity_id,event_data_json)
                   VALUES (?, 'worker.rejected','worker',?, ?)""",
                (admin_user_id, str(worker_user_id),
                 json.dumps({"verification_status": "Rejected", "reason": reason.strip()})),
            )
            conn.commit()
            return self._get_worker(conn, worker_user_id)
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def dashboard_summary(self, admin_user_id: int) -> dict[str, Any]:
        conn = get_connection(self.db_path)
        try:
            self._require_admin(conn, admin_user_id)

            def grouped(table: str, column: str, where: str = "") -> dict[str, int]:
                sql = f"SELECT {column}, COUNT(*) AS count FROM {table}"
                if where:
                    sql += f" WHERE {where}"
                sql += f" GROUP BY {column}"
                return {str(row[0]): int(row[1]) for row in conn.execute(sql).fetchall()}

            roles = grouped("users", "role")
            verification = grouped("worker_profiles", "verification_status")
            availability = grouped("worker_profiles", "availability")
            booking_status = grouped("bookings", "status")
            complaint_status = grouped("complaints", "status")
            rating_row = conn.execute(
                "SELECT COUNT(*) AS count, AVG(rating) AS average FROM ratings"
            ).fetchone()
            return {
                "users_by_role": roles,
                "workers_by_verification": verification,
                "workers_by_availability": availability,
                "bookings_by_status": booking_status,
                "complaints_by_status": complaint_status,
                "active_subscriptions": int(conn.execute(
                    "SELECT COUNT(*) FROM subscriptions WHERE status='Active'"
                ).fetchone()[0]),
                "ratings_count": int(rating_row["count"]),
                "average_rating": (
                    float(rating_row["average"]) if rating_row["average"] is not None else None
                ),
                "survey_rates_count": int(conn.execute("SELECT COUNT(*) FROM survey_rates").fetchone()[0]),
                "event_logs_count": int(conn.execute("SELECT COUNT(*) FROM event_logs").fetchone()[0]),
            }
        finally:
            conn.close()

    def upsert_area(
        self, admin_user_id: int, area_id: str, area_name: str,
        latitude: float, longitude: float, neighbor_area_ids: str = "",
        is_active: bool = True,
    ) -> dict[str, Any]:
        if not isinstance(area_id, str) or not area_id.strip():
            raise ProtocolError("VALIDATION_ERROR", "area_id is required.")
        if not isinstance(area_name, str) or not area_name.strip():
            raise ProtocolError("VALIDATION_ERROR", "area_name is required.")
        if isinstance(latitude, bool) or not isinstance(latitude, (int, float)) or not -90 <= latitude <= 90:
            raise ProtocolError("VALIDATION_ERROR", "latitude must be between -90 and 90.")
        if isinstance(longitude, bool) or not isinstance(longitude, (int, float)) or not -180 <= longitude <= 180:
            raise ProtocolError("VALIDATION_ERROR", "longitude must be between -180 and 180.")
        if not isinstance(neighbor_area_ids, str):
            raise ProtocolError("VALIDATION_ERROR", "neighbor_area_ids must be comma-separated text.")
        if not isinstance(is_active, bool):
            raise ProtocolError("VALIDATION_ERROR", "is_active must be boolean.")
        area_id, area_name = area_id.strip(), area_name.strip()
        neighbors = [part.strip() for part in neighbor_area_ids.split(",") if part.strip()]
        if area_id in neighbors:
            raise ProtocolError("VALIDATION_ERROR", "An area cannot be its own neighbor.")
        if len(set(neighbors)) != len(neighbors):
            raise ProtocolError("VALIDATION_ERROR", "Duplicate neighbor area IDs are not allowed.")
        conn = get_connection(self.db_path)
        try:
            self._require_admin(conn, admin_user_id)
            if neighbors:
                placeholders = ",".join("?" for _ in neighbors)
                found = {
                    row[0] for row in conn.execute(
                        f"SELECT area_id FROM areas WHERE area_id IN ({placeholders})", neighbors
                    ).fetchall()
                }
                missing = sorted(set(neighbors) - found)
                if missing:
                    raise ProtocolError("INVALID_AREA", f"Unknown neighbor area: {missing[0]}", status=404)
            conn.execute(
                """INSERT INTO areas
                   (area_id,area_name,latitude,longitude,neighbor_area_ids,is_active)
                   VALUES (?,?,?,?,?,?)
                   ON CONFLICT(area_id) DO UPDATE SET
                     area_name=excluded.area_name, latitude=excluded.latitude,
                     longitude=excluded.longitude,
                     neighbor_area_ids=excluded.neighbor_area_ids,
                     is_active=excluded.is_active""",
                (area_id, area_name, float(latitude), float(longitude),
                 "|".join(neighbors), int(is_active)),
            )
            conn.execute(
                """INSERT INTO event_logs
                   (actor_user_id,event_type,entity_type,entity_id,event_data_json)
                   VALUES (?, 'area.upserted','area',?, ?)""",
                (admin_user_id, area_id, json.dumps({"area_name": area_name, "is_active": is_active})),
            )
            conn.commit()
            row = conn.execute(
                """SELECT area_id,area_name,latitude,longitude,neighbor_area_ids,is_active
                   FROM areas WHERE area_id=?""", (area_id,)
            ).fetchone()
            return dict(row)
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def set_area_active(self, admin_user_id: int, area_id: str,
                        is_active: bool) -> dict[str, Any]:
        if not isinstance(area_id, str) or not area_id.strip() or not isinstance(is_active, bool):
            raise ProtocolError("VALIDATION_ERROR", "area_id and boolean is_active are required.")
        conn = get_connection(self.db_path)
        try:
            self._require_admin(conn, admin_user_id)
            cursor = conn.execute(
                "UPDATE areas SET is_active=? WHERE area_id=?",
                (int(is_active), area_id.strip()),
            )
            if cursor.rowcount == 0:
                raise ProtocolError("AREA_NOT_FOUND", "Area was not found.", status=404)
            conn.execute(
                """INSERT INTO event_logs
                   (actor_user_id,event_type,entity_type,entity_id,event_data_json)
                   VALUES (?, 'area.updated','area',?, ?)""",
                (admin_user_id, area_id.strip(), json.dumps({"is_active": is_active})),
            )
            conn.commit()
            return dict(conn.execute(
                """SELECT area_id,area_name,latitude,longitude,neighbor_area_ids,is_active
                   FROM areas WHERE area_id=?""", (area_id.strip(),)
            ).fetchone())
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def update_category(self, admin_user_id: int, category_id: str,
                        category_name: str | None = None,
                        is_active: bool | None = None) -> dict[str, Any]:
        if not isinstance(category_id, str) or not category_id.strip():
            raise ProtocolError("VALIDATION_ERROR", "category_id is required.")
        if category_name is None and is_active is None:
            raise ProtocolError("VALIDATION_ERROR", "At least one category change is required.")
        if category_name is not None and (
            not isinstance(category_name, str) or not category_name.strip()
        ):
            raise ProtocolError("VALIDATION_ERROR", "category_name cannot be empty.")
        if is_active is not None and not isinstance(is_active, bool):
            raise ProtocolError("VALIDATION_ERROR", "is_active must be boolean.")
        conn = get_connection(self.db_path)
        try:
            self._require_admin(conn, admin_user_id)
            current = conn.execute(
                "SELECT category_id,category_name,is_active FROM job_categories WHERE category_id=?",
                (category_id.strip(),),
            ).fetchone()
            if current is None:
                raise ProtocolError("CATEGORY_NOT_FOUND", "Category was not found.", status=404)
            name = category_name.strip() if category_name is not None else current["category_name"]
            active = int(is_active) if is_active is not None else current["is_active"]
            conn.execute(
                "UPDATE job_categories SET category_name=?, is_active=? WHERE category_id=?",
                (name, active, category_id.strip()),
            )
            conn.execute(
                """INSERT INTO event_logs
                   (actor_user_id,event_type,entity_type,entity_id,event_data_json)
                   VALUES (?, 'category.updated','job_category',?, ?)""",
                (admin_user_id, category_id.strip(),
                 json.dumps({"category_name": name, "is_active": bool(active)})),
            )
            conn.commit()
            return {"category_id": category_id.strip(), "category_name": name, "is_active": active}
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def retrain_price_model(self, admin_user_id: int) -> dict[str, Any]:
        conn = get_connection(self.db_path)
        try:
            self._require_admin(conn, admin_user_id)
        finally:
            conn.close()
        try:
            result = self.train_fn(self.db_path)
        except ProtocolError as exc:
            conn = get_connection(self.db_path)
            try:
                conn.execute(
                    """INSERT INTO event_logs
                       (actor_user_id,event_type,entity_type,entity_id,event_data_json)
                       VALUES (?, 'model.retrain_failed','price_model','current',?)""",
                    (admin_user_id, json.dumps({"error_code": exc.code})),
                )
                conn.commit()
            finally:
                conn.close()
            raise
        conn = get_connection(self.db_path)
        try:
            conn.execute(
                """INSERT INTO event_logs
                   (actor_user_id,event_type,entity_type,entity_id,event_data_json)
                   VALUES (?, 'model.retrained','price_model','current',?)""",
                (admin_user_id, json.dumps({
                    "rows": result.get("rows"),
                    "mae_pkr": result.get("mae_pkr"),
                    "categories": result.get("categories"),
                })),
            )
            conn.commit()
        finally:
            conn.close()
        return result
