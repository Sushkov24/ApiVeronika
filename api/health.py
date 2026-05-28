from fastapi import APIRouter, Depends, Request

from api.deps import rate_limit_public

router = APIRouter(tags=['health'])


@router.get('/')
def health(request: Request, _: None = Depends(rate_limit_public)) -> dict:
    return {'status': 'ok'}
