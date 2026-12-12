import pytest

from app.application.converter.artist_converter import ArtistConverter
from app.application.exception.application_error import ApplicationError
from app.contexts.artist.artist_model import Artist


class TestToArtistDto:
    def test_未永続化のモデルを変換するとアプリケーション例外が発生する(self):
        artist = Artist.create_new_artist(artist_name="Leo/need")

        with pytest.raises(ApplicationError) as exc_info:
            ArtistConverter.to_artist_dto(artist)

        assert exc_info.value.code == "INCONSISTENT_STATE"
