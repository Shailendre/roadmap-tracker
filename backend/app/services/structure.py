"""T052: StructureService: read and replace a roadmap's stations and missions (FR-004).

A save is a whole-structure replace, so the editor's rename, split, merge, reorder and
optional all arrive the same way. Items with an id keep their identity (an id from
another roadmap is refused); items without one are new; missing ones are deleted.
Positions are rewritten gaplessly (the unique constraints are deferred). Every save
bumps `structure_version`, and a save that carries an older version is refused.

Only draft roadmaps are edited here: an accepted plan changes through a plan change
(US7, Phase 9), which keeps done missions."""

import uuid
from dataclasses import dataclass

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Mission, Roadmap, Station
from app.domain.validation import MissionDraft, StationDraft, validate


class StructureInvalid(ValueError):
    def __init__(self, errors: list[str]) -> None:
        super().__init__("; ".join(errors))
        self.errors = errors


class StaleStructure(Exception):
    pass


class NotDraft(Exception):
    pass


@dataclass(frozen=True)
class StationView:
    station: Station
    missions: list[Mission]


@dataclass(frozen=True)
class StoredStructure:
    version: int
    stations: list[StationView]


_MISSION_FIELDS = (
    "title",
    "full_version",
    "ten_min_version",
    "finish_criteria",
    "est_minutes",
    "optional",
)


class StructureService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get(self, roadmap: Roadmap) -> StoredStructure:
        stations = list(
            await self.session.scalars(
                select(Station).where(Station.roadmap_id == roadmap.id).order_by(Station.position)
            )
        )
        missions = await self.session.scalars(
            select(Mission)
            .where(Mission.roadmap_id == roadmap.id, Mission.state != "removed")
            .order_by(Mission.position)
        )
        by_station: dict[uuid.UUID, list[Mission]] = {s.id: [] for s in stations}
        for m in missions:
            by_station[m.station_id].append(m)
        return StoredStructure(
            roadmap.structure_version, [StationView(s, by_station[s.id]) for s in stations]
        )

    async def replace(
        self, roadmap: Roadmap, drafts: list[StationDraft], *, expected_version: int | None
    ) -> StoredStructure:
        # Serialise saves on this roadmap, then check the version under the lock.
        await self.session.refresh(roadmap, with_for_update=True)
        if roadmap.state != "draft":
            raise NotDraft
        if expected_version is not None and expected_version != roadmap.structure_version:
            raise StaleStructure
        if errors := validate(drafts):
            raise StructureInvalid(errors)

        stations = {
            s.id: s
            for s in await self.session.scalars(
                select(Station).where(Station.roadmap_id == roadmap.id)
            )
        }
        missions = {
            m.id: m
            for m in await self.session.scalars(
                select(Mission).where(Mission.roadmap_id == roadmap.id)
            )
        }
        _check_ids(drafts, stations, missions)

        kept_stations: set[uuid.UUID] = set()
        kept_missions: set[uuid.UUID] = set()
        for s_pos, sd in enumerate(drafts):
            st = stations.get(uuid.UUID(sd.id)) if sd.id else None
            if st is None:
                st = Station(roadmap_id=roadmap.id, position=s_pos)
                self.session.add(st)
            st.position, st.title = s_pos, sd.title
            st.project_title, st.project_description = sd.project_title, sd.project_description
            await self.session.flush()
            kept_stations.add(st.id)
            for m_pos, md in enumerate(sd.missions):
                mi = missions.get(uuid.UUID(md.id)) if md.id else None
                if mi is None:
                    mi = Mission(roadmap_id=roadmap.id, duration_basis="estimated")
                    self.session.add(mi)
                mi.station_id, mi.position = st.id, m_pos
                for f in _MISSION_FIELDS:
                    setattr(mi, f, getattr(md, f))
                await self.session.flush()
                kept_missions.add(mi.id)

        gone_m = set(missions) - kept_missions
        gone_s = set(stations) - kept_stations
        if gone_m:
            await self.session.execute(delete(Mission).where(Mission.id.in_(gone_m)))
        if gone_s:
            await self.session.execute(delete(Station).where(Station.id.in_(gone_s)))
        for gone in [*(missions[i] for i in gone_m), *(stations[i] for i in gone_s)]:
            if gone in self.session:
                self.session.expunge(gone)
        roadmap.structure_version += 1
        await self.session.flush()
        return await self.get(roadmap)


def _check_ids(
    drafts: list[StationDraft],
    stations: dict[uuid.UUID, Station],
    missions: dict[uuid.UUID, Mission],
) -> None:
    errors: list[str] = []
    seen: set[str] = set()

    def known(
        raw: str | None, pool: dict[uuid.UUID, Station] | dict[uuid.UUID, Mission], where: str
    ) -> None:
        if raw is None:
            return
        try:
            ok = uuid.UUID(raw) in pool
        except ValueError:
            ok = False
        if not ok:
            errors.append(f"{where}: unknown id")
        elif raw in seen:
            errors.append(f"{where}: appears twice")
        seen.add(raw)

    for s_no, sd in enumerate(drafts, 1):
        known(sd.id, stations, f"station {s_no}")
        for m_no, md in enumerate(sd.missions, 1):
            known(md.id, missions, f"station {s_no}, mission {m_no}")
    if errors:
        raise StructureInvalid(errors)


def drafts_from_dicts(stations: list[dict[str, object]]) -> list[StationDraft]:
    """Plain dicts (validated request bodies or AI output) → domain drafts."""
    return [
        StationDraft(
            id=_opt_str(s.get("id")),
            title=str(s["title"]),
            project_title=str(s["project_title"]),
            project_description=str(s.get("project_description") or ""),
            missions=[
                MissionDraft(
                    id=_opt_str(m.get("id")),
                    title=str(m["title"]),
                    full_version=str(m["full_version"]),
                    ten_min_version=str(m["ten_min_version"]),
                    finish_criteria=str(m["finish_criteria"]),
                    est_minutes=int(m["est_minutes"]),
                    optional=bool(m.get("optional", False)),
                )
                for m in s["missions"]  # type: ignore[attr-defined]
            ],
        )
        for s in stations
    ]


def _opt_str(v: object) -> str | None:
    return None if v is None else str(v)
