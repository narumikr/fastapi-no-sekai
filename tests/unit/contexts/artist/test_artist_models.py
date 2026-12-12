from datetime import UTC, datetime

import pytest

from app.contexts.artist.artist_error import ArtistValidationError
from app.contexts.artist.artist_models import Artist, ArtistId, ArtistName
from app.contexts.shared.meta_models import MetaModel


def _meta() -> MetaModel:
    now = datetime(2026, 12, 12, tzinfo=UTC)
    return MetaModel(
        created_at=now,
        created_by="system",
        last_updated_at=now,
        last_updated_by="system",
        deleted_at=None,
        deleted_by=None,
        version=1,
    )


class TestCreateNewArtist:
    def test_IDとメタ情報が未設定の状態で生成される(self):
        artist = Artist.create_new_artist(artist_name="Leo/need", unit_name="Leo/need")

        assert artist.id is None
        assert artist.meta_info is None
        assert artist.artist_name.value == "Leo/need"
        assert artist.unit_name == "Leo/need"

    @pytest.mark.parametrize("name", ["", "   "])
    def test_アーティスト名が空のとき例外が発生する(self, name: str):
        with pytest.raises(ArtistValidationError):
            Artist.create_new_artist(artist_name=name)


class TestReconstruct:
    def test_永続化済みの値から復元できる(self):
        meta = _meta()
        artist = Artist.reconstruct(
            id=1, artist_name="Leo/need", unit_name=None, meta_info=meta
        )

        assert artist.id == ArtistId(1)
        assert artist.meta_info == meta


class TestEncapsulation:
    @pytest.mark.parametrize("attr", ["id", "artist_name", "unit_name", "meta_info"])
    def test_プロパティは直接書き換えられない(self, attr: str):
        artist = Artist.create_new_artist(artist_name="Leo/need")

        with pytest.raises(AttributeError):
            setattr(artist, attr, "changed")


class TestChangeArtistName:
    def test_アーティスト名を変更できる(self):
        artist = Artist.create_new_artist(artist_name="Leo/need")

        artist.change_artist_name("MORE MORE JUMP!")

        assert artist.artist_name.value == "MORE MORE JUMP!"

    def test_空のアーティスト名では例外が発生し状態は変わらない(self):
        artist = Artist.create_new_artist(artist_name="Leo/need")

        with pytest.raises(ArtistValidationError):
            artist.change_artist_name(" ")

        assert artist.artist_name.value == "Leo/need"


class TestChangeUnitName:
    def test_ユニット名を変更できる(self):
        artist = Artist.create_new_artist(artist_name="星乃一歌")

        artist.change_unit_name("Leo/need")

        assert artist.unit_name == "Leo/need"

    def test_Noneを渡すとユニット名を未設定に戻せる(self):
        artist = Artist.create_new_artist(artist_name="星乃一歌", unit_name="Leo/need")

        artist.change_unit_name(None)

        assert artist.unit_name is None


class TestArtistName:
    def test_50文字まで生成できる(self):
        assert ArtistName("a" * 50).value == "a" * 50

    def test_50文字を超えると例外が発生する(self):
        with pytest.raises(ArtistValidationError) as exc_info:
            ArtistName("a" * 51)

        assert exc_info.value.code == "NAME_TOO_LONG"

    def test_同じ値なら等価とみなされる(self):
        assert ArtistName("Leo/need") == ArtistName("Leo/need")


class TestArtistId:
    @pytest.mark.parametrize("value", [0, -1])
    def test_正の整数でないとき例外が発生する(self, value: int):
        with pytest.raises(ArtistValidationError) as exc_info:
            ArtistId(value)

        assert exc_info.value.code == "INVALID_ID"
