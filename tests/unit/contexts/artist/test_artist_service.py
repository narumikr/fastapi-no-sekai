import pytest

from app.contexts.artist.artist_exception import ArtistDuplicateNameException
from app.contexts.artist.artist_service import ArtistService


class TestEnsureArtistNameIsUnique:
    def test_同名が存在するとき重複例外が発生する(self):
        with pytest.raises(ArtistDuplicateNameException) as exc_info:
            ArtistService.ensure_artist_name_is_unique(is_name_taken=True)

        assert exc_info.value.code == "DUPLICATE_NAME"

    def test_同名が存在しないとき例外は発生しない(self):
        ArtistService.ensure_artist_name_is_unique(is_name_taken=False)
