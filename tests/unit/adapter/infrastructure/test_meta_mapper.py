from datetime import UTC, datetime, timedelta, timezone

from app.adapter.infrastructure.db.artist_entity import ArtistEntity
from app.adapter.infrastructure.db.meta_mapper import MetaMapper

_JST = timezone(timedelta(hours=9))


def _entity(
    created_at: datetime,
    last_updated_at: datetime,
    deleted_at: datetime | None = None,
) -> ArtistEntity:
    return ArtistEntity(
        id=1,
        artist_name="Leo/need",
        created_at=created_at,
        created_by="system",
        last_updated_at=last_updated_at,
        last_updated_by="system",
        deleted_at=deleted_at,
        deleted_by=None,
        version=1,
    )


class TestToMetaModel:
    def test_UTC以外のオフセットを持つ日時はUTCに変換される(self):
        jst = datetime(2026, 12, 12, 9, 0, tzinfo=_JST)
        meta = MetaMapper.to_meta_model(_entity(jst, jst, jst))

        expected = datetime(2026, 12, 12, 0, 0, tzinfo=UTC)
        assert meta.created_at == expected
        assert meta.created_at.tzinfo is UTC
        assert meta.last_updated_at.tzinfo is UTC
        assert meta.deleted_at is not None
        assert meta.deleted_at.tzinfo is UTC

    def test_naiveな日時はUTCとして扱われる(self):
        naive = datetime(2026, 12, 12, 0, 0)
        meta = MetaMapper.to_meta_model(_entity(naive, naive))

        assert meta.created_at == datetime(2026, 12, 12, 0, 0, tzinfo=UTC)

    def test_削除日時がNoneのときはNoneのまま(self):
        now = datetime.now(UTC)
        meta = MetaMapper.to_meta_model(_entity(now, now))

        assert meta.deleted_at is None
