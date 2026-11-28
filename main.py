import os
from typing import Annotated
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Path, status
from pydantic import BaseModel, ConfigDict

from utils import dict_list_to_json, json_to_dict_list


STORAGE_PATH = "./storage.json"


class ProjectNotFound(LookupError):
    """Проект с запрошенным идентификатором отсутствует в хранилище."""


class StorageError(RuntimeError):
    """Не удалось прочитать или записать данные хранилища."""


class SProjectCreate(BaseModel):
    """Входная схема для создания проекта.

    Attributes:
        name: Имя проекта.
    """

    name: str


class SProjectUpdate(BaseModel):
    """Входная схема для частичного обновления проекта.

    Attributes:
        name: Новое имя проекта. Поле может отсутствовать при PATCH-запросе.
    """

    name: str


class SProjectId(BaseModel):
    """Выходная схема: идентификатор созданного проекта.

    Attributes:
        id: Уникальный положительный идентификатор проекта.
    """

    id: int


class SProjectGet(BaseModel):
    """Выходная схема: полное представление проекта.

    Attributes:
        id: Уникальный идентификатор проекта.
        name: Имя проекта.
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str


# ---------------------------------------------------------------------------


class ProjectRepo:
    """Репозиторий проектов.

    Raises:
        StorageError: При невозможности прочитать/записать файл хранилища.
        ProjectNotFound: При попытке обновить/удалить несуществующий проект.
    """

    @classmethod
    def create_one(cls, new_project: SProjectCreate) -> int:
        """Создаёт новый проект и возвращает его идентификатор.

        Args:
            new_project: Валидированные данные создаваемого проекта.

        Returns:
            SProjectId: Схема с присвоенным идентификатором.

        Raises:
            StorageError: Если хранилище недоступно для чтения или записи.
        """
        data = json_to_dict_list(filename=STORAGE_PATH)

        if data is None:
            raise StorageError(f"Filed to read data from {STORAGE_PATH}...")

        new_id = max([item["id"] for item in data], default=0) + 1
        new_item = {
            "id": new_id,
            **new_project.model_dump(),
        }
        data.append(new_item)
        _ = dict_list_to_json(filename=STORAGE_PATH, dict_list=data)
        return new_id

    @classmethod
    def find_all(cls) -> list[SProjectGet]:
        """Возвращает все проекты из хранилища.

        Returns:
            list[SProjectGet]: Список проектов в порядке хранения.

        Raises:
            StorageError: Если хранилище недоступно для чтения.
        """
        data = json_to_dict_list(filename=STORAGE_PATH)

        if data is None:
            raise StorageError(f"Filed to read data from {STORAGE_PATH}...")

        return [SProjectGet.model_validate(item) for item in data]

    @classmethod
    def update_name(
        cls, project_id: int, project_update: SProjectUpdate
    ) -> SProjectUpdate:
        """Обновляет имя проекта по идентификатору.

        Args:
            project_id: Идентификатор обновляемого проекта.
            project_update: Данные для обновления.

        Returns:
            SProjectUpdate: Состояние записи до обновления.

        Raises:
            ProjectNotFound: Если проект с указанным id не найден.
            StorageError: Если хранилище недоступно для чтения или записи.
        """
        data = json_to_dict_list(filename=STORAGE_PATH)

        if data is None:
            raise StorageError(f"Filed to read data from {STORAGE_PATH}...")

        for item in data:
            if item.get("id") == project_id:
                old_item = item
                item.update(project_update.model_dump(exclude_unset=True))
                _ = dict_list_to_json(filename=STORAGE_PATH, dict_list=data)
                return SProjectUpdate.model_validate(old_item)

        raise ProjectNotFound(f"Project with id={project_id} not found...")

    @classmethod
    def delete_project(cls, project_id: int) -> SProjectGet:
        """Удаляет проект по идентификатору.

        Args:
            project_id: Идентификатор удаляемого проекта.

        Returns:
            SProjectGet: удаленный проект.

        Raises:
            ProjectNotFound: Если проект с указанным id не найден.
            StorageError: Если хранилище недоступно для чтения.
        """
        data = json_to_dict_list(filename=STORAGE_PATH)

        if data is None:
            raise StorageError(f"Filed to read data from {STORAGE_PATH}...")

        for item in data:
            if item.get("id") == project_id:
                removed = item
                data.remove(item)
                _ = dict_list_to_json(filename=STORAGE_PATH, dict_list=data)
                return SProjectGet.model_validate(removed)

        raise ProjectNotFound(f"Project with id={project_id} not found...")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Управляет ресурсами приложения на протяжении его жизни.

    Args:
        app: Экземпляр FastAPI-приложения.
    """
    if not os.path.exists(STORAGE_PATH):
        with open(STORAGE_PATH, "w", encoding="utf-8") as file:
            file.write("[]")
    yield
    print("Bye!")


app = FastAPI(lifespan=lifespan)


# ---------------------------------------------------------------------------


@app.post("/projects")
async def create_project(project_name: SProjectCreate) -> int:
    """Создаёт новый проект.

    Args:
        project_name: Тело запроса с именем проекта.

    Returns:
        SProjectId: Идентификатор созданного проекта.

    Raises:
        HTTPException: 500 — при ошибке хранилища.
    """
    try:
        project_id = ProjectRepo.create_one(project_name)
        return project_id
    except StorageError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


@app.get("/projects")
async def get_projects() -> list[SProjectGet]:
    """Возвращает список всех проектов.

    Returns:
        list[SProjectGet]: Проекты в порядке хранения.

    Raises:
        HTTPException: 500 — при ошибке хранилища.
    """
    try:
        projects = ProjectRepo.find_all()
        return projects
    except StorageError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


@app.patch("/projects/{project_id}")
async def change_project_name(
    project_id: Annotated[int, Path(gt=0)], data: SProjectUpdate
) -> SProjectUpdate:
    """Частично обновляет проект.

    Args:
        project_id: Идентификатор проекта.
        data: Поля для обновления.

    Returns:
        SProjectUpdate: Состояние записи до обновления.

    Raises:
        HTTPException: 404 — проект не найден; 500 — ошибка хранилища.
    """
    try:
        old_project = ProjectRepo.update_name(project_id, data)
        return old_project
    except ProjectNotFound as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
    except StorageError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


@app.delete("/projects/{project_id}")
async def delete_project(project_id: Annotated[int, Path(gt=0)]) -> SProjectGet:
    """Удаляет проект по идентификатору.

    Args:
        project_id: Идентификатор проекта.

    Returns:
        SProjectGet: удаленный проект.

    Raises:
        HTTPException: 404 — проект не найден; 500 — ошибка хранилища.
    """
    try:
        deleted = ProjectRepo.delete_project(project_id)
        return deleted
    except ProjectNotFound as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
    except StorageError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


def main():
    pass


if __name__ == "__main__":
    main()
