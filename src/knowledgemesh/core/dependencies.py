from typing import Annotated

from fastapi import Depends, Request

from knowledgemesh.core.config import Settings
from knowledgemesh.core.container import Container


def get_container(request: Request) -> Container:
    return request.app.state.container


def get_app_settings(request: Request) -> Settings:
    return request.app.state.settings


ContainerDep = Annotated[Container, Depends(get_container)]
SettingsDep = Annotated[Settings, Depends(get_app_settings)]
