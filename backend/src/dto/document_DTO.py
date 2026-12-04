from models_view.doc_model_view import Doc, Document_User_Relations


def document_owner_DTO(doc: Doc, relations: list[Document_User_Relations]) -> dict:
    perms = doc.document_permission

    return {
        "id": doc.id,
        "title": doc.title,
        "status": doc.status,
        "description": doc.description,
        "error_message": doc.error_message,
        "admin_code": perms.admin_code,
        "view_code": perms.view_code,
        "permission_type": perms.permission_type,
        "admin_permission_users": [relation.user_id for relation in relations if relation.relation_type == "gerente"],
        "view_permission_users": [relation.user_id for relation in relations if relation.relation_type == "visualizador"],
        "is_owner": True,
        "access_type": "owner",
    }


def document_manager_DTO(doc: Doc, access_type: str) -> dict:
    return {
        "id": doc.id,
        "title": doc.title,
        "status": doc.status,
        "description": doc.description,
        "permission_type": doc.document_permission.permission_type,
        "is_owner": False,
        "access_type": access_type,
    }


def document_panel_DTO(doc: Doc) -> dict:
    return {
        "id": doc.id,
        "title": doc.title,
        "status": doc.status,
        "description": doc.description,
    }
