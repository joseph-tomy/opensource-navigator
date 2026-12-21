from services.github_service import clone_repository


if __name__ == "__main__":
    path = clone_repository(
        "https://github.com/pallets/flask.git"
    )
    print(path)