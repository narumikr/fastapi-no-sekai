from fastapi import APIRouter, Depends

from app.adapter.dependency.artist_dependency import get_register_artist_usecase
from app.adapter.mapper.artist_mapper import ArtistMapper
from app.adapter.schema.artist_schema import ArtistResponse, CreateArtistRequest
from app.application.usecase.register_artist_usecase import RegisterArtistUsecase

router = APIRouter()


@router.post("", response_model=ArtistResponse, status_code=201)
async def create_artist(
    request: CreateArtistRequest,
    usecase: RegisterArtistUsecase = Depends(get_register_artist_usecase),
) -> ArtistResponse:
    """新規アーティストの登録エンドポイント

    Args:
    - request: CreateArtistRequest - アーティスト作成のためのリクエストボディ

    Returns:
    - ArtistResponse: 作成されたアーティストの情報を含むレスポンス
    """
    command = ArtistMapper.to_register_command(request)
    artist_dto = await usecase.execute(command)

    return ArtistMapper.to_artist_response(artist_dto)
