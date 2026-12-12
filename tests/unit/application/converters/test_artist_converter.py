import pytest

from app.application.converters.artist_converter import ArtistConverter
from app.application.exceptions.application_error import ApplicationError
from app.contexts.artist.artist_models import Artist


class TestToArtistDto:
    def test_未永続化のモデルを変換するとアプリケーション例外が発生する(self):
        artist = Artist.create_new_artist(artist_name="Leo/need")

        with pytest.raises(ApplicationError) as exc_info:
            ArtistConverter.to_artist_dto(artist)

        assert exc_info.value.code == "INCONSISTENT_STATE"
