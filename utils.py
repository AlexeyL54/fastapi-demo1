import json


def dict_list_to_json(dict_list: list[dict], filename: str) -> str | None:
    """
    Преобразует список словарей в JSON-строку и сохраняет её в файл.

    Args:
        dict_list: Список словарей
        filename: Имя файла для сохранения JSON-строки

    Return:
        str: JSON-строка или None в случае ошибки
    """
    try:
        json_str = json.dumps(dict_list, ensure_ascii=False)
        with open(filename, "w", encoding="utf-8") as file:
            file.write(json_str)
        return json_str
    except (TypeError, ValueError, IOError) as e:
        print(
            f"Ошибка при преобразовании списка словарей в JSON или записи в файл: {e}"
        )
        return None


def json_to_dict_list(filename: str) -> list[dict] | None:
    """
    Преобразует JSON-строку из файла в список словарей.

    Args:
        filename: Имя файла с JSON-строкой

    Return:
        list[dict]: список словарей или None в случае ошибки
    """
    try:
        with open(filename, "r", encoding="utf-8") as file:
            json_str = file.read()
            dict_list = json.loads(json_str)
        return dict_list
    except (TypeError, ValueError, IOError) as e:
        print(
            f"Ошибка при чтении JSON из файла или преобразовании в список словарей: {e}"
        )
        return None
