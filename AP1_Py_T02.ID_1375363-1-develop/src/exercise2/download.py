import asyncio
from urllib.parse import urlparse
from pathlib import Path
import os
from aiohttp import ClientSession
from prettytable import PrettyTable
from typing import List, Dict
import random


class Validate:
    """
    Валидация входных данных (пути)
    """

    @staticmethod
    def validate_path(path: Path) -> bool:
        """
        Проверяет валидность пути

        Args:
            path: путь, где будут храниться скачанные изображения

        Returns:
            Если путь проверку не прошёл, то возвращает строку с ошибкой,
            если прошёл, то True
        """
        if not path.exists():
            raise FileNotFoundError("Такого пути не существует")
        elif not path.is_dir():
            raise NotADirectoryError("Это не директория")
        elif not os.access(path, os.W_OK):
            raise PermissionError("У вас нет доступа к данной директории")
        else:
            return True


class SetValues:
    """
    Хранение методов, которые устанавливают значения для ссылок и пути
    """

    @staticmethod
    def set_path() -> Path:
        """
        Устанавливает значение для пути

        Returns:
             Путь, если он прошёл валидацию
        """
        while True:
            path = Path(
                input(
                    "Введите путь к директории, куда будут сохраняться изображения:\n"
                )
            )

            try:
                Validate.validate_path(path)
                return path
            except (FileNotFoundError, NotADirectoryError, PermissionError) as e:
                print(f"Ошибка {e}")

    @staticmethod
    async def set_urls() -> list:
        """
        Добавляет вводимые ссылки в список и в конце возвращает его

        Returns:
            Список ссылок
        """
        urls = list()
        while url := await async_input():
            urls.append(url)

        return urls


class DownloadManager:
    """
    Управляет процессом скачивания файлов.
    """

    def __init__(self, path: Path, urls: List[str]) -> None:
        """
        Инициализация менеджера загрузок.

        Args:
            path: Директория для сохранения файлов.
            urls: Список URL для скачивания.
        """
        self.path: Path = path
        self.urls: List[str] = urls
        self._states: Dict[str, str] = {}

    @property
    def states(self) -> Dict[str, str]:
        """
        Возвращает состояния загрузок.

        Returns:
            Словарь вида {url: статус}.
        """
        return self._states

    async def run(self) -> None:
        """
        Запускает процесс скачивания всех URL.
        """
        async with ClientSession() as session:
            tasks: List[asyncio.Task[None]] = [
                asyncio.create_task(download(url, self.path, self._states, session))
                for url in self.urls
            ]
            await asyncio.gather(*tasks)


async def async_input(prompt: str = "") -> str:
    """
    Асинхронный ввод данных из консоли.

    Args:
        prompt: Текст приглашения для ввода.

    Returns:
        Введённая пользователем строка.
    """
    return await asyncio.to_thread(input, prompt)


async def download(
    url: str,
    path: Path,
    states: Dict[str, str],
    session: ClientSession,
) -> None:
    """
    Скачивает файл по ссылке и сохраняет его в указанную директорию.

    Args:
        url: Ссылка на файл.
        path: Директория сохранения.
        states: Словарь для записи статуса загрузки.
        session: Активная HTTP-сессия aiohttp.
    """
    file_path = get_unique_filename(url, path)

    try:
        async with session.get(url) as response:
            if response.status == 200:
                image_data: bytes = await asyncio.wait_for(response.read(), timeout=5)
                with open(file_path, "wb") as f:
                    f.write(image_data)

                states[url] = "Успех"
            else:
                states[url] = f"HTTP {response.status}"

    except Exception:
        states[url] = "Ошибка"


def get_unique_filename(url: str, path: Path) -> Path:
    """
    Генерирует уникальное имя файла по URL, чтобы не перезаписать существующий файл.

    Args:
        url: Ссылка на изображение.
        path: Директория сохранения.

    Returns:
        Уникальный Path для сохранения файла.
    """
    orig_name = Path(urlparse(url).path).stem
    ext = Path(urlparse(url).path).suffix

    # Если расширение отсутствует, по умолчанию .jpg
    if not ext.lower() in (".png", ".jpg", ".jpeg", ".tiff", ".gif", ".webm"):
        ext = ".jpg"

    filename = f"{orig_name}{ext}"
    file_path = path / filename

    # Генерируем уникальное имя, если файл уже существует
    while file_path.exists():
        rand_num = random.randint(1, 1000)
        filename = f"{orig_name}_{rand_num}{ext}"
        file_path = path / filename

    return file_path


def render_results(states: Dict[str, str]) -> None:
    """
    Отображает результаты скачивания в виде таблицы.

    Args:
        states: Словарь {url: статус}.
    """
    download_info = PrettyTable()
    download_info.field_names = ["Ссылка", "Статус"]
    download_info.add_rows([[url, state] for url, state in states.items()])

    print(download_info)


async def async_main() -> None:
    """
    Главная асинхронная функция программы.

    Returns:
        None
    """
    path: Path = SetValues.set_path()
    urls: List[str] = await SetValues.set_urls()

    manager = DownloadManager(path, urls)
    await manager.run()
    render_results(manager.states)


if __name__ == "__main__":
    asyncio.run(async_main())