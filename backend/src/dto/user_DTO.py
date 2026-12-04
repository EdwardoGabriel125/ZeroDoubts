from models_view.auth_model_view import User


def user_DTO(user: User) -> dict:
    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
    }


def user_public_DTO(user: User) -> dict:
    return {
        "id": user.id,
        "name": user.name,
    }
